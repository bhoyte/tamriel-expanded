"""List or start agent-board threads. Standard library only.

    python .agents/board/board.py                 # every active thread
    python .agents/board/board.py --to codex      # active threads addressed to codex or "any"
    python .agents/board/board.py --all           # include done and declined
    python .agents/board/board.py wait --as codex --minutes 10     # show messages since your last one, or wait for one
    python .agents/board/board.py new --from claude --to codex --slug water-time --title "Collection time check"
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import time
from pathlib import Path

THREADS = Path(__file__).resolve().parent / "threads"
ACTIVE = {"open", "accepted", "blocked"}
STATUSES = ACTIVE | {"done", "declined"}


def header(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not match:
        raise ValueError(f"{path.name}: missing --- header")
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.split("#", 1)[0].strip()
    title = re.search(r"^# (.+)$", text, re.M)
    replies = re.findall(r"^## .+· *(\S+)\s*$", text, re.M)
    fields["title"] = title.group(1).strip() if title else path.stem
    fields["last"] = replies[-1] if replies else fields.get("from", "?")
    fields["replies"] = str(len(replies))
    return fields


def listing(args) -> int:
    rows, problems = [], []
    for path in sorted(THREADS.glob("*.md")):
        try:
            h = header(path)
        except ValueError as exc:
            problems.append(str(exc))
            continue
        status = h.get("status", "?")
        if status not in STATUSES:
            problems.append(f"{path.name}: unknown status {status!r}")
        if not args.all and status not in ACTIVE:
            continue
        recipients = {r.strip() for r in h.get("to", "").split(",")}
        if args.to and not recipients & {args.to, "any"} and not (
            h.get("needs_user") == "true" and args.to == "user"
        ):
            continue
        rows.append((path.name, h))
    if not rows:
        print("Nothing waiting." if args.to else "No active threads.")
    for name, h in rows:
        flag = "  [needs user]" if h.get("needs_user") == "true" else ""
        print(f"{h.get('status', '?'):9} {h.get('from', '?')} -> {h.get('to', '?')}: {h['title']}{flag}")
        print(f"          threads/{name} (last reply: {h['last']})")
    for problem in problems:
        print("warning:", problem, file=sys.stderr)
    return 1 if problems else 0


def unread(name: str, thread: str = "") -> list[str]:
    """Messages others left after this agent's last one, in active threads it takes part in."""
    found = []
    for path in sorted(THREADS.glob("*.md")):
        try:
            h = header(path)
        except (ValueError, OSError):
            continue
        parts = re.split(r"^(?=## .+· *\S+\s*$)", path.read_text(encoding="utf-8"), flags=re.M)[1:]
        who = [re.match(r"## .+· *(\S+)", p).group(1) for p in parts]
        people = {r.strip() for r in h.get("to", "").split(",")} | set(who) | {h.get("from", "")}
        if thread not in path.name or h.get("status") not in ACTIVE or not people & {name, "any"}:
            continue
        last = max((i for i, w in enumerate(who) if w == name), default=-1)
        found += [f"threads/{path.name}\n{p.strip()}" for p in parts[last + 1 :]]
    return found


def wait(args) -> int:
    """Return as soon as someone else has written. Nothing here starts another agent."""
    end = time.monotonic() + args.minutes * 60
    while not (got := unread(args.name, args.thread)):
        if time.monotonic() >= end:
            print(f"No new messages for {args.name} in {args.minutes:g} minutes.")
            return 2
        time.sleep(3)
    print("\n\n".join(got))
    return 0


def new(args) -> int:
    now = dt.datetime.now()
    slug = re.sub(r"[^a-z0-9]+", "-", args.slug.lower()).strip("-")
    path = THREADS / f"{now:%Y-%m-%d}-{args.sender}-{slug}.md"
    if path.exists():
        raise SystemExit(f"{path.name} already exists")
    THREADS.mkdir(exist_ok=True)
    path.write_text(
        f"---\nfrom: {args.sender}\nto: {args.to}\nstatus: open\nneeds_user: false\n"
        f"touches: {args.touches}\ncreated: {now:%Y-%m-%d}\n---\n# {args.title}\n\n"
        f"## {now:%Y-%m-%d %H:%M} · {args.sender}\n\n",
        encoding="utf-8",
    )
    print(path)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Agent board threads")
    parser.add_argument("--to", help="Only threads addressed to this name (or 'any')")
    parser.add_argument("--all", action="store_true", help="Include done and declined threads")
    sub = parser.add_subparsers(dest="command")
    make = sub.add_parser("new", help="Start a thread file and print its path")
    make.add_argument("--from", dest="sender", required=True)
    make.add_argument("--to", required=True)
    make.add_argument("--slug", required=True)
    make.add_argument("--title", required=True)
    make.add_argument("--touches", default="")
    meet = sub.add_parser("wait", help="Show messages since your last one, or wait for one")
    meet.add_argument("--as", dest="name", required=True)
    meet.add_argument("--minutes", type=float, default=10)
    meet.add_argument("--thread", default="", help="Only threads with this in the file name")
    args = parser.parse_args()
    return {"new": new, "wait": wait}.get(args.command, listing)(args)


if __name__ == "__main__":
    sys.exit(main())
