---
name: AddInstructions
description: "Pin the user's prompt, or the constraints inside it, as hard rules in the AI rules file (CLAUDE.md, AGENTS.md, .cursorrules, copilot-instructions.md and similar) so they survive long sessions and context compaction, and tidy that file: merge duplicates, split compound rules, resolve conflicts and clear finished task rules. Use whenever the user says add this as a hard rule, pin this instruction, don't forget this constraint, write this into CLAUDE.md, the AI keeps forgetting what I said at the start, or clean up / organize the rules file, in any language (e.g. 加入規則、設為硬條件、整理規則檔), even if they never name a rules file."
---

# AddInstructions

In Claude Code read the request after `/AddInstructions`. In Codex read it after `$AddInstructions`. Treat the first word as a command if it is listed below; otherwise treat the whole request as input to `add`. An empty request means `add` on the current prompt, as described in step 1 of `add`.

Reply in the user's language. Write each rule in the language of the prompt it came from, so the user's own wording survives.

## Why this exists

Constraints given early in a long session lose weight as the context grows, and compaction can drop them entirely. The rules file is reloaded every session and kept through compaction, so a constraint stored there outlasts one repeated in chat. The optional hook goes further and re-injects the rules on every user message.

## Commands

| Command | Input | Deliverable |
|---|---|---|
| `help` | None | The command table and options below, with one example each. |
| `add` | Prompt text, or nothing to use the current prompt | New rules written into the hard-rules block, with a report of what was added, skipped or needs a decision. |
| `tidy` | None, or a file path | A cleaned block: duplicates merged, compound rules split, conflicts and finished task rules resolved with the user. |
| `show` | None | The current hard rules from every rules file that has a block. |
| `hook` | None | A `UserPromptSubmit` hook that re-injects the rules on each message (Claude Code only). |

| Option | Effect |
|---|---|
| `--file <path>` | Use this rules file instead of choosing one. |
| `--global` | Use the user-level file (`~/.claude/CLAUDE.md` in Claude Code, `~/.codex/AGENTS.md` in Codex). |
| `--permanent` / `--task` | Force every new rule into that section instead of classifying each one. |
| `--dry-run` | Show the planned changes and write nothing. |

The helper `scripts/hard_rules.py` (Python 3.9+, standard library only; resolve the path relative to this skill) offers:
- `find`: list the rules files in the project and which have a block.
- `print`: print every hard-rules block (the hook runs this).
- `lint [file]`: check markers, duplicate or missing IDs, near-duplicate rules and file length.

If Python is unavailable, do the same checks by reading the file directly and say the helper was not used.

## The hard-rules block

All hard rules live in one marked block at the top of the rules file, directly below the file's `# Title` line if it has one. The top position gets the most attention from the model; the markers let the helper and later tidies find the block without touching anything else.

```markdown
<!-- HARD-RULES:START -->
## Hard Rules

> These rules are non-negotiable. Check each one before acting and again before delivering.
> If a new request conflicts with a rule, stop and ask the user. Do not choose on your own.

### Permanent
- **R1** Reply in Traditional Chinese.
- **R2** Never modify files under `legacy/`.

### Current task
<!-- task: refactor payment module | added: 2026-12-14 -->
- **T1** Do not add third-party dependencies.
- **T2** Keep the signatures of public API functions unchanged.
<!-- HARD-RULES:END -->
```

- **Permanent (R)**: preferences and prohibitions that hold across tasks.
- **Current task (T)**: limits for the current task only, tagged with the task name and date so `tidy` can clear them later.
- IDs are unique within the block. A new rule takes the next number after the highest one.

## `add`

### 1. Identify the source prompt
1. Text after the command → use it.
2. No text → use the message in this session that set up the task and its constraints. That is usually the one that invoked this skill, or the opening task message.
3. If several messages could qualify, ask which one. Pinning the wrong prompt is worse than asking.

### 2. Extract and rewrite the rules
A prompt mixes the task ("build X") with constraints ("while building X, never use Y"). Only constraints become rules; the task itself does not.

Rewrite each constraint as one independent, checkable rule:
- One rule, one requirement. "Use TypeScript and add no packages" becomes two rules.
- Prefer concrete, positive wording: "Functions stay under 50 lines" beats "Keep functions short".
- Keep the original meaning and strength. Do not loosen or tighten. Copy file names, commands and numbers verbatim.
- If a constraint is too vague to make checkable, keep the user's words and flag it in the report.
- Classify each rule as permanent or current task. When unsure, use current task and say so; the user can promote it later.

### 3. Choose the rules file
Run `find`, then pick the first that applies:
1. `--file`, `--global`, or a scope the user named (e.g. "only for me" → `CLAUDE.local.md`).
2. The file your host reads: `CLAUDE.md` in Claude Code, `AGENTS.md` in Codex, at the project root.
3. Only another tool's file exists (`AGENTS.md`, `.cursorrules`, `.github/copilot-instructions.md`, `GEMINI.md`) → write there, and tell the user the host may not read it. In Claude Code, suggest adding a line `@AGENTS.md` to `CLAUDE.md` so it is imported.
4. Nothing exists → create the host's file at the project root.

### 4. Compare with existing rules
For each new rule:
- **Same meaning** → do not add. Report "already present: R3".
- **Stricter or more specific version** → update the existing rule and report the change.
- **Conflict** (existing "use npm", new "use pnpm") → ask which to keep before writing. Two contradictory hard rules make the model obey either one at random, which defeats both.

### 5. Write and report
- No block yet → insert the full block at the top as described above.
- Block exists → edit only inside it. Leave everything outside the block byte-for-byte unchanged.
- Run `lint` afterwards and fix any errors it reports.
- With `--dry-run`, show the block as it would look and stop.

Report in this shape:
```
Updated CLAUDE.md hard rules:
Added: R4 ..., T1 ..., T2 ...
Skipped (already present): ... → R2
Needs your decision: ...
```
If no hook is installed and the host is Claude Code, end with one line offering `/AddInstructions hook`.

## `tidy`

Fewer, sharper rules are followed more reliably than many vague ones. The goal is a short block where every line earns its place.

### 1. Back up and diagnose
- If the file is not under version control, copy it to a temporary directory first and give the user the backup's full path.
- Run `lint` to collect duplicates, numbering gaps and length warnings.

### 2. Clean the block
- **Merge duplicates**, keeping the most precise wording.
- **Split** rules that state more than one requirement.
- **Sharpen** vague rules into checkable ones. If the intent is unclear, ask rather than guess.
- **Conflicts**: list contradicting rules and ask which to keep. Never pick one silently.
- **Finished task rules**: list current-task rules with their task name and date and ask which tasks are done. Offer to promote any that are really standing preferences.
- **Group**: when there are more than about 10 permanent rules, add sub-headings (e.g. Communication, Code style, Prohibited, Workflow).
- **Renumber** from R1 and T1 once everything is settled.

### 3. Outside the block: propose, do not edit
Content outside the block is usually project documentation whose purpose you may not see. Only propose:
- Moving rule-like lines ("must", "never", "always") into the block.
- Deleting clear duplicates and empty headings.
- If the file exceeds about 200 lines, splitting details into separate files imported with `@path`, since a long file dilutes every rule in it.

Apply these only after the user agrees.

### 4. Report
Give a before-and-after summary: rule counts, what was merged, removed or renumbered, and what still awaits a decision. Do not paste the whole file.

## `show`

Run `print` and present the result. If there is no block anywhere, say so and suggest `add`.

## `hook`

Claude Code runs a `UserPromptSubmit` hook each time the user sends a message, and adds what the hook prints to that turn's context. Running `print` there restates the hard rules every turn. Codex has no equivalent here; in Codex, explain that the rules file is the only mechanism.

1. Ask whether to install for this project (`.claude/settings.json`) or for all projects (`~/.claude/settings.json`).
2. Read that settings file, creating it if missing. Append this entry to `hooks.UserPromptSubmit`, keeping all existing hooks and settings:
   ```json
   {
     "hooks": {
       "UserPromptSubmit": [
         {
           "hooks": [
             {
               "type": "command",
               "command": "python \"<absolute path to this skill, forward slashes>/scripts/hard_rules.py\" print"
             }
           ]
         }
       ]
     }
   }
   ```
   Use the skill's real absolute path. If the system's Python command is `python3` or `py`, use that instead; check with `--version` first.
3. Run the command once yourself and confirm it prints the block.
4. Tell the user the hook takes effect in a new session, and that removing the entry uninstalls it.

`print` reads `~/.claude/CLAUDE.md`, then the project's `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md`, and prints only the marked blocks. With no blocks it prints nothing, so the hook stays silent.
