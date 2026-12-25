// Prints the Authorization header for GitHub's MCP server, using the GitHub CLI login.
// Claude Code runs this through "headersHelper" in .mcp.json each time it connects.
// Nothing is saved to disk. Don't run it by hand in a shared screen: it prints a live token.
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";

const installed = "C:\\Program Files\\GitHub CLI\\gh.exe";
const gh = existsSync(installed) ? installed : "gh";

try {
  const token = execFileSync(gh, ["auth", "token", "--hostname", "github.com"], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "ignore"],
  }).trim();
  if (!token) throw new Error("empty token");
  process.stdout.write(JSON.stringify({ Authorization: `Bearer ${token}` }));
} catch {
  console.error("Could not get a GitHub login. Run: gh auth login");
  process.exit(1);
}
