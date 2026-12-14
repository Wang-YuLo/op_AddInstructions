#!/usr/bin/env python3
"""AddInstructions helper. Python 3.9+, standard library only.

Commands:
  find          List the rules files found for the current project.
  print         Print every hard-rules block (used by the UserPromptSubmit hook).
  lint [FILE]   Check a hard-rules block (default: the project's CLAUDE.md).

The project directory is $CLAUDE_PROJECT_DIR if set, otherwise the current directory.
"""
from __future__ import annotations

import difflib
import os
import re
import sys
from pathlib import Path

START = "<!-- HARD-RULES:START -->"
END = "<!-- HARD-RULES:END -->"

# Files whose hard-rules blocks `print` outputs, in load order.
PROJECT_RULE_FILES = ["CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md"]
# Other tools' rules files that `find` reports.
OTHER_RULE_FILES = [
    "GEMINI.md",
    ".cursorrules",
    ".cursor/rules",
    ".github/copilot-instructions.md",
    ".windsurfrules",
    ".clinerules",
]

RULE_LINE = re.compile(r"^\s*[-*]\s+\*\*([RT]\d+)\*\*\s*(.*)$")
BULLET = re.compile(r"^\s*[-*]\s+(.*)$")
MAX_FILE_LINES = 200
MAX_RULE_CHARS = 160
SIMILARITY = 0.85


def _utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def project_dir() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def extract_blocks(text: str) -> list[str]:
    blocks, pos = [], 0
    while True:
        s = text.find(START, pos)
        if s == -1:
            return blocks
        e = text.find(END, s)
        if e == -1:
            blocks.append(text[s:].strip())
            return blocks
        blocks.append(text[s : e + len(END)].strip())
        pos = e + len(END)


def user_rule_files() -> list[Path]:
    home = Path.home()
    return [home / ".claude" / "CLAUDE.md", home / ".codex" / "AGENTS.md"]


def unique_files(paths: list[Path]) -> list[Path]:
    seen, out = set(), []
    for p in paths:
        try:
            key = os.path.normcase(str(p.resolve()))
        except OSError:
            key = os.path.normcase(str(p))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def cmd_find() -> int:
    proj = project_dir()
    print(f"Project: {proj}")
    paths = unique_files(
        user_rule_files()
        + [proj / f for f in PROJECT_RULE_FILES]
        + [proj / f for f in OTHER_RULE_FILES]
    )
    found = False
    for p in paths:
        if not p.exists():
            continue
        found = True
        if p.is_dir():
            print(f"  {p}  (directory)")
            continue
        text = read_text(p)
        block = ", has hard-rules block" if START in text else ""
        print(f"  {p}  ({len(text.splitlines())} lines{block})")
    if not found:
        print("  (no rules files found)")
    return 0


def cmd_print() -> int:
    # Only the Claude Code user file: the hook runs in Claude Code.
    paths = unique_files(
        [Path.home() / ".claude" / "CLAUDE.md"] + [project_dir() / f for f in PROJECT_RULE_FILES]
    )
    out = []
    for p in paths:
        if p.is_file():
            for block in extract_blocks(read_text(p)):
                out.append(f"[source: {p}]\n{block}")
    if out:
        print("HARD RULES REMINDER: these rules stay in force for the whole session. "
              "Check each one before acting and before delivering.\n")
        print("\n\n".join(out))
    return 0


def _normalize(s: str) -> str:
    s = re.sub(r"<!--.*?-->", "", s)
    s = re.sub(r"[\s`*_，。、；：,.;:!！?？「」\"'()（）]", "", s)
    return s.lower()


def cmd_lint(target: str | None) -> int:
    path = Path(target) if target else project_dir() / "CLAUDE.md"
    if not path.is_file():
        print(f"File not found: {path}")
        return 1
    text = read_text(path)
    lines = text.splitlines()
    errors: list[str] = []
    warnings: list[str] = []

    n_start, n_end = text.count(START), text.count(END)
    if n_start == 0 and n_end == 0:
        print(f"{path}: no hard-rules block.")
        return 0
    if n_start != 1 or n_end != 1:
        errors.append(f"expected one START and one END marker, found {n_start} and {n_end}")
    elif text.find(START) > text.find(END):
        errors.append("END marker appears before START marker")

    rules: list[tuple[str, str, int]] = []  # (id, text, line number)
    unnumbered: list[int] = []
    inside = False
    for i, line in enumerate(lines, 1):
        if START in line:
            inside = True
            continue
        if END in line:
            inside = False
            continue
        if not inside:
            continue
        m = RULE_LINE.match(line)
        if m:
            rules.append((m.group(1), m.group(2).strip(), i))
        elif BULLET.match(line):
            unnumbered.append(i)

    ids = [r[0] for r in rules]
    for rid in sorted({x for x in ids if ids.count(x) > 1}):
        errors.append(f"duplicate ID {rid}")
    for prefix in ("R", "T"):
        nums = sorted(int(x[1:]) for x in ids if x[0] == prefix)
        if nums and nums != list(range(1, len(nums) + 1)):
            warnings.append(f"{prefix} IDs are not consecutive: {', '.join(prefix + str(n) for n in nums)}")
    for ln in unnumbered:
        errors.append(f"line {ln} is a rule without an ID: {lines[ln - 1].strip()[:60]}")

    norm = [(_normalize(t), rid) for rid, t, _ in rules]
    for a in range(len(norm)):
        for b in range(a + 1, len(norm)):
            if norm[a][0] and norm[b][0]:
                ratio = difflib.SequenceMatcher(None, norm[a][0], norm[b][0]).ratio()
                if ratio >= SIMILARITY:
                    warnings.append(f"possible duplicates: {norm[a][1]} and {norm[b][1]} ({ratio:.0%} similar)")

    for rid, t, ln in rules:
        if len(t) > MAX_RULE_CHARS:
            warnings.append(f"{rid} (line {ln}) is long; consider splitting it")

    if len(lines) > MAX_FILE_LINES:
        warnings.append(f"file has {len(lines)} lines, above the suggested {MAX_FILE_LINES}")

    n_r = sum(1 for x in ids if x[0] == "R")
    n_t = sum(1 for x in ids if x[0] == "T")
    print(f"{path}: {n_r} permanent rules, {n_t} task rules, {len(lines)} lines in file.")
    for e in errors:
        print(f"  [error] {e}")
    for w in warnings:
        print(f"  [warning] {w}")
    if not errors and not warnings:
        print("  No problems found.")
    return 1 if errors else 0


def main(argv: list[str]) -> int:
    _utf8_output()
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "find":
        return cmd_find()
    if cmd == "print":
        return cmd_print()
    if cmd == "lint":
        return cmd_lint(argv[1] if len(argv) > 1 else None)
    print(f"Unknown command: {cmd}\n{__doc__}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
