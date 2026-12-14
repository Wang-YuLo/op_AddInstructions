# AddInstructions

Pin the constraints from your prompt into the AI rules file as hard rules, so the AI still follows them deep into a long session. It can also tidy the rules file. Claude Code and Codex share one skill with five commands.

## Why

In a long session, the constraints you set at the start get diluted, and context compaction can drop them. The rules file (`CLAUDE.md` in Claude Code, `AGENTS.md` in Codex) is reloaded every session and survives compaction. AddInstructions takes the constraints out of your prompt and writes them there as short, numbered, checkable rules. In Claude Code an optional hook goes one step further and restates the rules on every message.

## Try it now

These help commands need no edits. Use the one for your tool.

**Claude Code**

```text
/AddInstructions help
```

**Codex**

```text
$AddInstructions help
```

## How to fill in a command

**⟦Replace this field⟧** marks information you supply. Replace the entire box, including both brackets. Keep the fixed text exactly as shown. Separate the prefix, command, options and your input with spaces. Quote file paths that contain spaces.

| Tool | Fixed text | Replace this part |
|---|---|---|
| Claude Code | `/AddInstructions add` | **⟦the prompt or constraints to pin⟧** |
| Codex | `$AddInstructions add` | **⟦the prompt or constraints to pin⟧** |

**Completed example · ready to run in Claude Code**

```text
/AddInstructions add Refactor the payment module. Do not add any new dependencies, keep every public function signature unchanged, and always reply in English.
```

**Completed example · ready to run in Codex**

```text
$AddInstructions add Refactor the payment module. Do not add any new dependencies, keep every public function signature unchanged, and always reply in English.
```

Expect three rules at the top of your rules file. "Refactor the payment module" is the task, not a rule, so it is not pinned. "Always reply in English" becomes a permanent rule. The other two become rules for the current task, tagged with the task name and today's date:

```markdown
<!-- HARD-RULES:START -->
## Hard Rules

> These rules are non-negotiable. Check each one before acting and again before delivering.
> If a new request conflicts with a rule, stop and ask the user. Do not choose on your own.

### Permanent
- **R1** Always reply in English.

### Current task
<!-- task: refactor payment module | added: 2026-12-14 -->
- **T1** Do not add any new dependencies.
- **T2** Keep every public function signature unchanged.
<!-- HARD-RULES:END -->
```

Nothing outside the marked block is changed. Rules keep the language you wrote them in.

## Command reference

Start each row with `/AddInstructions` in Claude Code or `$AddInstructions` in Codex. Add the fixed command, then your input. Typing the prefix with no command pins the constraints from the message that set up your current task.

| Fixed command | Your input | Result |
|---|---|---|
| `help` | None | Commands, options and examples |
| `add` | **⟦prompt or constraints⟧**, or none to use the current task's prompt | New rules in the block, plus a report of what was added, skipped as already present, or needs your decision |
| `tidy` | None, or **⟦path to a rules file⟧** | Duplicates merged, compound rules split, vague rules sharpened, renumbered. Asks you about conflicts and finished task rules |
| `show` | None | The current hard rules from every rules file that has a block |
| `hook` | None | Claude Code only. Installs a hook that restates the rules on every message |

When a new rule contradicts an existing one, the skill asks which to keep instead of storing both. `tidy` backs up the file first when it is not under version control, and only proposes changes outside the block.

## Options

Insert options after the command and before your input. Omit options you do not need.

| Fixed option | Value to supply | Effect |
|---|---|---|
| `--file` | **⟦path to the rules file⟧** | Write to this file instead of choosing one |
| `--global` | None | Use your user-level file (`~/.claude/CLAUDE.md` or `~/.codex/AGENTS.md`), which applies to every project |
| `--permanent` | None | File every new rule as permanent |
| `--task` | None | File every new rule under the current task |
| `--dry-run` | None | Show the planned changes without writing |

**Completed example · a global rule in Claude Code**

```text
/AddInstructions add --global --permanent Never run git push without asking me first.
```

## Which file is used

Without `--file` or `--global`, the skill writes to the project root: `CLAUDE.md` in Claude Code, `AGENTS.md` in Codex. If the project only has another tool's rules file, such as `.cursorrules` or `.github/copilot-instructions.md`, it writes there and tells you whether your tool reads it. If there is no rules file, it creates one.

## Keep rules in view on every message (Claude Code)

```text
/AddInstructions hook
```

The skill asks whether to install the hook for this project or for all projects, then adds a `UserPromptSubmit` entry to the matching `settings.json` without touching your other settings. Each time you send a message, the hook prints the hard-rules blocks and Claude Code adds them to that turn. It takes effect in a new session. To uninstall, delete that entry. Codex has no equivalent, so there the rules file is the only mechanism.

## Installation

Copy `SKILL.md`, `README.md`, `LICENSE` and the `scripts/` directory into the personal skill directory for each tool. Keep `SKILL.md` directly inside `AddInstructions`. The paths below use `~` for your home directory.

| Tool | Personal skill directory |
|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/AddInstructions/` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/AddInstructions/` |

**Option A · download a release.** Download `AddInstructions-vX.Y.Z.zip` from the [latest release](https://github.com/Wang-YuLo/op_AddInstructions/releases/latest) and extract it into the skill directory's parent (`~/.claude/skills/` or `~/.agents/skills/`). The zip already contains the `AddInstructions` folder.

**Option B · clone with git.**

```bash
git clone https://github.com/Wang-YuLo/op_AddInstructions.git ~/.claude/skills/AddInstructions
```

To update, download the newer release, or run `git pull` inside the cloned folder.

If Codex already lists a copy under `~/.codex/skills/AddInstructions/`, update that copy in place. Use one installation per tool. Start a fresh session and try the help command above. A local installation does not upload the skill to Claude.ai.

The optional [Python helper](scripts/hard_rules.py) needs Python 3.9+ and the standard library. It finds rules files, prints the hard-rules blocks for the hook, and checks a block for missing or duplicate IDs, near-duplicate rules and excessive length. You can run it yourself:

```bash
python ~/.claude/skills/AddInstructions/scripts/hard_rules.py lint CLAUDE.md
```

Without Python the skill still works; it checks the file by reading it, and the hook is unavailable. AddInstructions runs only during the active session and edits only the rules files and settings it reports.

## Version and license

Current version: 0.1.0. See [CHANGELOG.md](CHANGELOG.md) for changes. Released under the [MIT License](LICENSE).
