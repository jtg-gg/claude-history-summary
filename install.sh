#!/usr/bin/env bash
# Installs the /history-summary slash command into your user-level Claude Code config.
set -euo pipefail

CLAUDE_DIR="${HOME}/.claude"

mkdir -p "${CLAUDE_DIR}/commands" "${CLAUDE_DIR}/scripts"

cp commands/history-summary.md "${CLAUDE_DIR}/commands/history-summary.md"
cp scripts/history_summary.py  "${CLAUDE_DIR}/scripts/history_summary.py"
chmod +x "${CLAUDE_DIR}/scripts/history_summary.py"

echo "Installed /history-summary to ${CLAUDE_DIR}"
echo "Restart Claude Code (or run /reload-skills) to activate it."
