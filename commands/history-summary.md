---
description: Summarize Claude Code conversation history from multiple sessions on a particular date
argument-hint: '<YYYY-MM-DD>'
allowed-tools: Bash(python3:*)
---

Summarize Claude Code session history for the date given in the arguments.

Arguments: `YYYY-MM-DD [+N]` — date is required; timezone offset defaults to `+7`.

Steps:

1. Run the history script to get the full raw conversation output:
   ```
   python3 ~/.claude/scripts/history_summary.py <YYYY-MM-DD> --workspace <current_project_root>
   ```

2. Read the full output — it contains all user messages and Claude responses across all sessions for that day, with per-message timestamps.

3. Produce a grouped, thematic summary in point form:
   - Group related work into named sections by topic (e.g. "Feature X", "Bug Fix", "Plugin Setup", "CI Changes")
   - Within each section, use concise bullet points — synthesize what was done, decided, and why; do not repeat messages verbatim
   - Do NOT include timestamps in the summary
   - Do NOT group by session number — group by theme/topic instead
   - At the end, add a short "Open Items" section listing anything unresolved, deferred, or requiring follow-up

Keep the tone factual and brief — this is a reference log, not a narrative.
