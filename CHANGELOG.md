# Changelog

## [0.1.0] - 2026-12-14

First release.

- `add`: extract the constraints from a prompt and pin them as numbered hard rules (permanent `R` and current-task `T`) in a marked block at the top of the rules file.
- `tidy`: merge duplicates, split compound rules, sharpen vague ones, resolve conflicts and finished task rules with the user, renumber. Backs up files that are not under version control.
- `show`: print the current hard rules.
- `hook`: install a Claude Code `UserPromptSubmit` hook that restates the rules on every message.
- Options `--file`, `--global`, `--permanent`, `--task`, `--dry-run`.
- Works in Claude Code (`CLAUDE.md`) and Codex (`AGENTS.md`).
- Python helper `scripts/hard_rules.py` with `find`, `print` and `lint`.
