"""Compare the fixed rules with the LLM agent on every frozen eval set.

    uv run python src/run_agent_evals.py --provider mock   # check the code path: prints only
    uv run python src/run_agent_evals.py                   # real run: writes results/
    uv run python src/run_agent_evals.py --from-saved      # rewrite the report, no API calls

One budget covers the whole run. Without an API key, the rules are still measured and the agent
is reported as not measured. Mock runs never produce a score, and a post that fell back to the
rules is never credited to the agent.
"""

import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from agent import MAX_COST, MAX_REQUESTS, MAX_RETRIES, SETUP_HELP, Budget, Run, run_batch, write_traces
from providers import MODES, make_provider
from run_evals import LABELS, measure, ratio
from triage import PROJECT, Triage

PUBLIC = PROJECT.parents[1] / "evals" / "datasets" / "public-job-posts"
REPORT = PROJECT / "results" / "agent-eval-results.md"
TRACES = PROJECT / "results" / "traces"
SAVED = PROJECT / "results" / "last-run.local.jsonl"  # Has post text in it, so Git ignores it.
WORKERS = 4


@dataclass
class EvalSet:
    key: str
    title: str
    today: date
    rows: list[dict]
    quotes: bool = True  # False if the post text can't be repeated in a public report.


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_sets() -> list[EvalSet]:
    earlier = [row for row in read(PROJECT / "data" / "eval_posts.jsonl") if row["split"] == "test"]
    sets = [EvalSet("invented", "Easier invented posts", date(2027, 1, 4), earlier),
            EvalSet("adversarial", "Harder adversarial posts", date(2027, 1, 4),
                    read(PROJECT / "data" / "agent_eval_posts.jsonl"))]
    texts = PUBLIC / "posts.local.jsonl"
    if texts.exists():
        sets.append(EvalSet("public", "Real public posts", date(2026, 12, 25),
                            join_public(read(PUBLIC / "manifest.jsonl"), read(texts)), quotes=False))
    else:
        print("The public posts aren't on this computer, so that set is skipped.", file=sys.stderr)
    return sets


def join_public(manifest: list[dict], texts: list[dict]) -> list[dict]:
    """Add each text to its label, and stop if any text isn't the one that was frozen."""
    found = {row["id"]: row["input"] for row in texts}
    for row in manifest:
        if hashlib.sha256(found.get(row["id"], "").encode()).hexdigest() != row["sha256"]:
            raise SystemExit(f"{row['id']} doesn't match its frozen SHA-256. Nothing was run.")
    return [{**row, "input": found[row["id"]], "tags": [row["group"]]} for row in manifest]


def quality(pairs: list[tuple[str, str]]) -> dict[str, str]:
    """pairs holds (label, decision)."""
    hits = pairs.count(("shortlist", "shortlist"))
    right = sum(a == b for a, b in pairs)
    low, high = wilson(right, len(pairs))
    return {
        "Decision accuracy": ratio(right, len(pairs)),
        "95% interval for accuracy": f"{low:.0%} to {high:.0%}",
        "Shortlist precision": ratio(hits, sum(b == "shortlist" for _, b in pairs)),
        "Shortlist recall": ratio(hits, sum(a == "shortlist" for a, _ in pairs)),
        "Critical errors: good fits rejected": str(pairs.count(("shortlist", "reject"))),
        "Critical errors: poor fits shortlisted": str(pairs.count(("reject", "shortlist"))),
    }


def wilson(right: int, total: int) -> tuple[float, float]:
    """The 95% Wilson score interval, which suits small samples."""
    z, p = 1.96, right / total
    middle, scale = p + z * z / (2 * total), 1 + z * z / total
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return max(0.0, (middle - half) / scale), min(1.0, (middle + half) / scale)


def p95(values: list[float]) -> float:
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]


def operations(runs: list[Run]) -> dict[str, str]:
    """Cost and reliability over every post, including those that fell back."""
    n, cost = len(runs), sum(run.cost for run in runs)
    submitted = sum(run.submitted for run in runs)
    return {
        "Latency per post, median": f"{statistics.median(run.seconds for run in runs):.2f} s",
        "Latency per post, 95th percentile": f"{p95([run.seconds for run in runs]):.2f} s",
        "Input tokens, total": f"{sum(run.input_tokens for run in runs):,}",
        "Output tokens, total": f"{sum(run.output_tokens for run in runs):,}",
        "Estimated cost, total": f"${cost:.4f}",
        "Estimated cost per post": f"${cost / n:.5f}",
        "Estimated cost per 100 posts": f"${cost / n * 100:.3f}",
        "Requests per post, average": f"{sum(run.requests for run in runs) / n:.2f}",
        "Retries per post, average": f"{sum(run.retries for run in runs) / n:.2f}",
        "Decisions sent back for a bad quote": ratio(sum(run.quote_rejections for run in runs), submitted),
        "Posts that fell back to the rules": ratio(sum(run.fallback is not None for run in runs), n),
    }


def cell(text: str) -> str:
    return text.replace("\\|", "|").replace("|", "\\|")


def section(eval_set: EvalSet, rules: list[tuple], runs: list[Run] | None) -> list[str]:
    rows = eval_set.rows
    labels = Counter(row["expected"] for row in rows)
    common, count = labels.most_common(1)[0]
    by_rules = [(row["expected"], result.decision) for row, result, _ in rules]
    answered = [(row, run) for row, run in zip(rows, runs or [], strict=bool(runs)) if run.by_model]
    scores = [quality(by_rules), quality([(row["expected"], run.result.decision) for row, run in answered])
              if answered else {}]
    ms = [value for *_, value in rules]
    rule_operations = {"Latency per post, median": f"{statistics.median(ms):.2f} ms",
                       "Latency per post, 95th percentile": f"{p95(ms):.2f} ms"}
    agent_operations = operations(runs) if answered else {}

    out = ["", f"## {eval_set.title} ({len(rows)})", "",
           f"Labels: {', '.join(f'{labels[x]} {x}' for x in LABELS)}. "
           f"Always answering `{common}` would score {ratio(count, len(rows))}.", "",
           "| Metric | Fixed rules | Agent |", "|---|---|---|"]
    for left, right in ((scores[0], scores[1]), (rule_operations, agent_operations)):
        out += [f"| {name} | {left.get(name, 'Not applicable')} | {right.get(name, 'Not measured')} |"
                for name in right or left]
    if runs and len(answered) < len(rows):
        whole = quality([(row["expected"], run.result.decision)
                         for row, run in zip(rows, runs, strict=True)])
        out += [f"| Accuracy of the whole system, with fallbacks | Not applicable | "
                f"{whole['Decision accuracy']} |"]
    if any(row.get("judgement_call") for row in rows):
        clear = [i for i, row in enumerate(rows) if not row["judgement_call"]]
        rule_right = sum(by_rules[i][0] == by_rules[i][1] for i in clear)
        agent_clear = [(row, run) for row, run in answered if not row["judgement_call"]]
        agent_right = sum(row["expected"] == run.result.decision for row, run in agent_clear)
        out += [f"| Accuracy without the {len(rows) - len(clear)} judgement calls | "
                f"{ratio(rule_right, len(clear))} | "
                f"{ratio(agent_right, len(agent_clear)) if answered else 'Not measured'} |"]

    named = [("Fixed rules", [(row, result) for row, result, _ in rules]),
             ("Agent", [(row, run.result) for row, run in answered])]
    for name, scored in named:
        if not scored:
            continue
        pairs = [(row["expected"], result.decision) for row, result in scored]
        out += ["", f"### {name}: decisions", "",
                "| Label | " + " | ".join(f"Decided {x}" for x in LABELS) + " |", "|---|---|---|---|"]
        out += [f"| {a} | " + " | ".join(str(pairs.count((a, b))) for b in LABELS) + " |" for a in LABELS]
        wrong = [(row, result) for row, result in scored if row["expected"] != result.decision]
        if wrong:
            out += ["", "| Wrong decision | Tags | Label | Decided | Reasons given |", "|---|---|---|---|---|"]
        for row, result in wrong:
            reasons = result.reasons if eval_set.quotes or name == "Fixed rules" else result.reasons[:1]
            out.append(f"| {row['id']} | {', '.join(row['tags'])} | {row['expected']} | "
                       f"{result.decision} | {cell('. '.join(reasons))} |")
    if fallbacks := [run for run in runs or [] if run.fallback]:
        out += ["", "### Posts that fell back to the rules", "",
                *(f"- `{run.id}`: {run.fallback}" for run in fallbacks)]
    return out


def report(results: list[tuple[EvalSet, list[tuple], list[Run] | None]], measured: str,
           limit: float) -> str:
    everything = [run for *_, runs in results for run in runs or []]
    models = Counter((run.provider, run.model) for run in everything if run.model)
    out = ["# Eval results: rules against the LLM agent", "",
           f"Generated by `src/run_agent_evals.py`. Measured on {measured} ({platform.system()} "
           f"{platform.release()}, Python {platform.python_version()}). Don't edit by hand.", ""]
    if models:
        used = ", ".join(f"`{model}` from {name}" for name, model in models)
        out += [f"- **Model:** {used}, as reported by the API.",
                f"- **Limits:** {MAX_REQUESTS} requests and {MAX_RETRIES} retries per post, and "
                f"${limit:.2f} for the whole run. The run cost an estimated "
                f"${sum(run.cost for run in everything):.4f}.",
                f"- **Latency** was measured with up to {WORKERS} posts running at once.",
                "- **Cost** is token counts from the API times published prices.",
                "- **Quality scores** count only posts the model decided. Fallbacks aren't credited to it."]
    else:
        out += ["**The agent has not been measured**, because no API key was available. Only the "
                "fixed rules were run."]
    for eval_set, rules, runs in results:
        out += section(eval_set, rules, runs)
    return "\n".join(out) + "\n"


def save(results: list, measured: str, limit: float) -> None:
    lines = [{"measured": measured, "limit": limit}]
    lines += [{"set": eval_set.key, **asdict(run), "result": run.result.model_dump()}
              for eval_set, _, runs in results for run in runs]
    SAVED.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines),
                     encoding="utf-8", newline="\n")


def load_saved(sets: list[EvalSet]) -> tuple[list[list[Run]], str, float]:
    head, *lines = read(SAVED)
    runs = {}
    for line in lines:
        line["result"] = Triage.model_validate(line["result"])
        runs.setdefault(line.pop("set"), []).append(Run(**line))
    return [runs[eval_set.key] for eval_set in sets], head["measured"], head["limit"]


def main():
    parser = argparse.ArgumentParser(description="Compare the rules with the LLM agent.")
    parser.add_argument("--provider", choices=[m for m in MODES if m != "rules"], default="auto")
    parser.add_argument("--model", help="use another model that has a recorded price")
    parser.add_argument("--max-cost", type=float, default=MAX_COST, help="US dollars for the whole run")
    parser.add_argument("--from-saved", action="store_true", help="rewrite the report without a new run")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sets = load_sets()
    measured, limit = date.today().isoformat(), args.max_cost
    provider, unavailable = make_provider(args.provider, args.model)

    if args.from_saved:
        all_runs, measured, limit = load_saved(sets)
    elif provider:
        budget = Budget(args.max_cost)
        all_runs = [run_batch(provider, [{"id": row["id"], "input": row["input"]} for row in s.rows],
                              s.today, budget, workers=WORKERS) for s in sets]  # Labels stay here.
    else:
        print(SETUP_HELP, file=sys.stderr)
        all_runs = [None] * len(sets)

    results = [(s, measure(s.rows, s.today), runs) for s, runs in zip(sets, all_runs, strict=True)]
    if args.provider == "mock":
        for eval_set, rules, runs in results:
            same = sum(run.result.decision == result.decision
                       for run, (_, result, _) in zip(runs, rules, strict=True))
            print(f"MOCK, {eval_set.title}: {sum(run.by_model for run in runs)} of {len(runs)} posts "
                  f"completed the agent loop, and {same} match the rules, as the mock is meant to.")
        print("No model was called, so there is no score.")
        return
    if provider and not args.from_saved:
        save(results, measured, limit)
        if not any(run.by_model for runs in all_runs for run in runs):
            sys.exit(f"The model decided no posts, so the report wasn't changed: {all_runs[0][0].fallback}")
    if all_runs[0]:
        for eval_set, _, runs in results:
            write_traces(TRACES / f"{eval_set.key}.jsonl", runs, dataset=eval_set.key)
    REPORT.write_text(text := report(results, measured, limit), encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
