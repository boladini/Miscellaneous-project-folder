#!/usr/bin/env python3
"""Turn a reply to a digest email into feedback-inbox lines.

The digest email numbers its picks 1..N. The reader replies with lines such as
"STAR 2", "more 1, 3" or "skip #3". This script maps those numbers to article ids via
digests/<date>/scores.json and appends "STAR <date>/<id>" lines to feedback/inbox.md,
where scripts/apply_feedback.py picks them up.

Only the reader's own text is parsed: everything from the first quoted line ("> ...")
or "On <date> ... wrote:" header onward is ignored, because the quoted digest itself
contains example commands. Each Gmail message id is processed at most once (recorded in
pipeline/feedback.json under "email_replies_processed").

Usage:
    python scripts/feedback_from_reply.py --date 2026-12-01 --message-id <id> --text-file reply.txt
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import lib

MARKER = "## Pending signals (edit below this line)"
CMD_RE = re.compile(r"\b(STAR|MORE|SKIP)\b[\s:#-]*((?:#?\d+[\s,&and]*)+)", re.I)
QUOTE_START_RE = re.compile(
    r"^\s*(>|On .+wrote:\s*$|-{2,}\s*Original Message|From:\s)", re.I
)


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


def own_text(reply: str) -> str:
    lines = []
    for line in reply.splitlines():
        if QUOTE_START_RE.match(line):
            break
        lines.append(line)
    return "\n".join(lines)


def parse_commands(text: str) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for m in CMD_RE.finditer(own_text(text)):
        signal = m.group(1).upper()
        for num in re.findall(r"\d+", m.group(2)):
            out.append((signal, int(num)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", required=True, help="digest date the reply refers to (YYYY-MM-DD)")
    ap.add_argument("--message-id", required=True, help="Gmail message id of the reply")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="reply body text")
    src.add_argument("--text-file", help="file containing the reply body")
    args = ap.parse_args()

    feedback = lib.load_json(lib.FEEDBACK_JSON, default={"version": 1, "processed": []})
    seen = feedback.setdefault("email_replies_processed", [])
    if args.message_id in seen:
        log(f"Reply {args.message_id} already processed; skipping.")
        return 0

    body = args.text if args.text is not None else Path(args.text_file).read_text(encoding="utf-8")
    commands = parse_commands(body)

    scores = lib.load_json(lib.DIGESTS / args.date / "scores.json", default=None)
    if not scores:
        log(f"No digests/{args.date}/scores.json; cannot map numbers to articles.")
        return 1
    articles = [a for a in scores.get("articles", []) if a.get("selected", True)]

    lines: list[str] = []
    for signal, num in commands:
        if 1 <= num <= len(articles):
            lines.append(f"{signal} {args.date}/{articles[num - 1]['id']}")
        else:
            log(f"Ignoring {signal} {num}: digest {args.date} has {len(articles)} picks.")

    if lines:
        inbox = lib.FEEDBACK_INBOX
        text = inbox.read_text(encoding="utf-8") if inbox.exists() else MARKER + "\n"
        if MARKER not in text:
            text = text.rstrip("\n") + "\n\n" + MARKER + "\n"
        inbox.write_text(text.rstrip("\n") + "\n" + "\n".join(lines) + "\n", encoding="utf-8")

    seen.append(args.message_id)
    lib.save_json(lib.FEEDBACK_JSON, feedback)
    log(f"Queued {len(lines)} signal(s) from reply {args.message_id}.")
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
