#!/usr/bin/env python3
"""Extract conversation turns from Claude Code session files for a given date."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path


def parse_tz_offset(offset_str: str) -> dt.timezone:
    match = re.fullmatch(r"([+-])(\d{1,2})(?::(\d{2}))?", offset_str.strip())
    if not match:
        raise SystemExit(f"Invalid timezone offset: {offset_str!r} — use e.g. +9 or -5")
    sign = 1 if match.group(1) == "+" else -1
    hours = int(match.group(2))
    minutes = int(match.group(3) or 0)
    return dt.timezone(dt.timedelta(hours=sign * hours, minutes=sign * minutes))


def sessions_dir_for_workspace(workspace: Path) -> Path:
    slug = str(workspace.resolve()).replace("/", "-")
    return Path.home() / ".claude" / "projects" / slug


def first_message_on_date(path: Path, date: dt.date, tz: dt.timezone) -> dt.datetime | None:
    """Return the timestamp of the first message on the given date, or None if no messages fall on that date."""
    start = dt.datetime(date.year, date.month, date.day, 0, 0, 0, tzinfo=tz)
    end = dt.datetime(date.year, date.month, date.day, 23, 59, 59, tzinfo=tz)
    with open(path) as f:
        for line in f:
            try:
                d = json.loads(line)
                raw_ts = d.get("timestamp", "")
                if raw_ts:
                    ts = dt.datetime.fromisoformat(raw_ts.replace("Z", "+00:00")).astimezone(tz)
                    if start <= ts <= end:
                        return ts
            except (json.JSONDecodeError, ValueError):
                continue
    return None


def sessions_for_date(sessions_dir: Path, date: dt.date, tz: dt.timezone) -> list[tuple[Path, dt.datetime]]:
    results = []
    for path in sessions_dir.glob("*.jsonl"):
        ts = first_message_on_date(path, date, tz)
        if ts:
            results.append((path, ts))
    return sorted(results, key=lambda x: x[1])


_USER_SKIP_PREFIXES = (
    "<system-reminder",
    "<command",
    "<local-command",
    "Base directory for this skill",
    "Use the bundled or installed skill",
)
_USER_SKIP_EXACT = {
    "[Request interrupted by user]",
    "[Request interrupted by user for tool use]",
}


def extract_text(content: object) -> str:
    """Extract plain text from a content field (str or list of blocks)."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                return block.get("text", "").strip()
    return ""


def extract_tool_uses(content: object) -> list[str]:
    """Extract tool use labels from an assistant content block list."""
    if not isinstance(content, list):
        return []
    labels = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            name = block.get("name", "unknown_tool")
            inp = block.get("input", {})
            # Show a brief description based on tool name
            if name in ("Read", "Write", "Edit"):
                path = inp.get("file_path", inp.get("path", ""))
                labels.append(f"{name}({path})" if path else name)
            elif name == "Bash":
                cmd = inp.get("command", "")
                labels.append(f"Bash: {cmd[:80]}…" if len(cmd) > 80 else f"Bash: {cmd}")
            elif name == "Agent":
                desc = inp.get("description", inp.get("prompt", "")[:60])
                labels.append(f"Agent: {desc}")
            else:
                labels.append(name)
    return labels


def extract_turns(path: Path, tz: dt.timezone, date: dt.date | None = None) -> list[tuple[str, str, str]]:
    """Return (role, timestamp, text) triples for each meaningful turn in the session.
    If date is given, only include turns whose timestamp falls on that date."""
    if date:
        day_start = dt.datetime(date.year, date.month, date.day, 0, 0, 0, tzinfo=tz)
        day_end = dt.datetime(date.year, date.month, date.day, 23, 59, 59, tzinfo=tz)
    else:
        day_start = day_end = None

    turns = []
    with open(path) as f:
        for line in f:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue

            msg_type = d.get("type")
            message = d.get("message", {})
            content = message.get("content", "")
            raw_ts = d.get("timestamp", "")

            ts_label = ""
            ts_local = None
            if raw_ts:
                try:
                    ts_local = dt.datetime.fromisoformat(raw_ts.replace("Z", "+00:00")).astimezone(tz)
                    ts_label = ts_local.strftime("%H:%M")
                except ValueError:
                    pass

            # Skip turns outside the requested date
            if day_start and ts_local and not (day_start <= ts_local <= day_end):
                continue

            if msg_type == "user":
                text = extract_text(content)
                if not text:
                    continue
                if text in _USER_SKIP_EXACT:
                    continue
                if any(text.startswith(p) for p in _USER_SKIP_PREFIXES):
                    continue
                turns.append(("user", ts_label, text))

            elif msg_type == "assistant":
                text = extract_text(content)
                if text:
                    turns.append(("assistant", ts_label, text))

    return turns


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize Claude session history for a date")
    parser.add_argument("date", help="Date to summarize (YYYY-MM-DD)")
    parser.add_argument("--tz", default="+7", help="Your local timezone offset (default: +7). Used for both date filtering and message timestamps — both are UTC-based.")
    parser.add_argument("--workspace", default=".", help="Workspace path (default: current dir)")
    parser.add_argument("--sessions-dir", help="Override sessions directory")
    parser.add_argument("--max-response", type=int, default=0, help="Max chars per assistant response (0 = no limit)")
    args = parser.parse_args()

    try:
        date = dt.date.fromisoformat(args.date)
    except ValueError:
        raise SystemExit(f"Invalid date: {args.date!r} — use YYYY-MM-DD")

    tz = parse_tz_offset(args.tz)
    tz_label = f"UTC{args.tz}"

    if args.sessions_dir:
        sessions_dir = Path(args.sessions_dir)
    else:
        sessions_dir = sessions_dir_for_workspace(Path(args.workspace))

    if not sessions_dir.exists():
        raise SystemExit(f"Sessions directory not found: {sessions_dir}")

    sessions = sessions_for_date(sessions_dir, date, tz)

    print(f"date: {date}  timezone: {tz_label}  sessions_dir: {sessions_dir}")
    print(f"sessions found: {len(sessions)}")
    print()

    if not sessions:
        print("No sessions found.")
        return

    for i, (path, mtime) in enumerate(sessions, 1):
        turns = extract_turns(path, tz, date)
        print(f"--- session {i}  start: {mtime.strftime('%Y-%m-%d %H:%M')} {tz_label}  id: {path.name[:8]} ---")
        if not turns:
            print("  (no turns found)")
        for role, ts_label, text in turns:
            prefix = f"[{ts_label}]" if ts_label else ""
            if role == "user":
                display = text[:400] + ("…" if len(text) > 400 else "")
                print(f"  {prefix}[user] {display}")
            else:
                display = text[:args.max_response] + ("…" if args.max_response and len(text) > args.max_response else "") if args.max_response else text
                print(f"  {prefix}[claude] {display}")
        print()


if __name__ == "__main__":
    main()
