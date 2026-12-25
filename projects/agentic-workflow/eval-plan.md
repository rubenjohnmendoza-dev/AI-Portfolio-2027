# Eval plan

## Question

Does the workflow do [TBD task] accurately enough, and faster than doing it by hand?

## Baseline

Time and check the manual process before building anything.

- Number of tasks timed: [TBD]
- Median time per task: [TBD]
- Error rate: [TBD]

## Dataset

- File: `data/sample_dataset.jsonl`, one JSON object per line
- Fields: `id`, `input`, `expected`, `tags`
- Current content: one made-up placeholder row. Replace it before running any eval.
- Use invented or fully anonymized data. Never use employer or client data without permission.
- Include normal cases, edge cases, and cases the workflow should hand to a person.

## Metrics

| Metric | How measured | Pass threshold | Result |
|---|---|---|---|
| Task success rate | Matches `expected` | [TBD] | [TBD] |
| Correct hand-off to a person | Tagged cases handed off | [TBD] | [TBD] |
| Median time per task | Run logs | [TBD] | [TBD] |
| Cost per task | API usage | [TBD] | [TBD] |

## Process

1. Set the pass thresholds before the first run.
2. Run every case and save the raw output in the workspace's `evals/` folder.
3. Record the model, prompt version, dataset version and date.
4. Review every failure and group them by cause.
5. Change one thing at a time, then rerun the full set.

## Results

[TBD]
