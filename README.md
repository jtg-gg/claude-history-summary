# claude-history-summary

A Claude Code slash command that summarizes your session history for a given date, grouped by topic.

## What it does

`/history-summary 2026-07-07` reads all Claude Code session files for that date, extracts user and assistant turns, and produces a thematic point-form summary with an Open Items section.

## Installation

```bash
git clone https://github.com/<you>/claude-history-summary
cd claude-history-summary
bash install.sh
```

Then restart Claude Code or run `/reload-skills`.

## Usage

```
/history-summary YYYY-MM-DD
/history-summary YYYY-MM-DD +9    # specify timezone offset (default: +7)
```

## How it works

The script reads session `.jsonl` files from `~/.claude/projects/<workspace-slug>/`.
It filters turns to the requested date (in your local timezone), skips system messages and interrupts, then prints a structured transcript that Claude summarizes.

## Files

```
commands/history-summary.md   Slash command definition (copied to ~/.claude/commands/)
scripts/history_summary.py    Python script that reads session files (copied to ~/.claude/scripts/)
install.sh                    Copies both files to the right locations
```

## Requirements

- Claude Code CLI
- Python 3.9+
