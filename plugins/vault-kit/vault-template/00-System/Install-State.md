---
type: system
status: active
updated: {{DATE}}
tags: [system, log]
setup_step: 1
setup_total: 8
setup_status: running
setup_label: Preflight
plan_tier: pending
last_checkpoint:
---

# Install State

Where `/kit-setup` stands. Steps are idempotent: a step marked `done` is skipped on resume, a `failed` or `running` step is re-run from its first unchecked item. Claude updates this note after every finished item, so a dead session loses at most one item. The kit's hooks read the frontmatter for the status line and progress band.

`setup_status`: `running` · `paused` (waiting on a human step or a usage window) · `failed` · `done`.

## Steps
| # | Sitting | Step | Status | Updated | Note |
|---|---|---|---|---|---|
| 1 | S1 | Preflight: OS, accounts, plan tier, human checklist | running | {{DATE}} | |
| 2 | S1 | Installs: tools, skills, plugins | pending | | |
| 3 | S1 | Vault: folders, system notes, Obsidian | pending | | |
| 4 | S1 | Pointers: CLAUDE.md, vault-kit.json, app memory text | pending | | |
| 5 | S2 | LinkedIn read + interview rounds | pending | | |
| 6 | S3 | CV rebuild + LinkedIn edits | pending | | |
| 7 | S4 | Website + headshot prompts | pending | | |
| 8 | S5 | Job scan setup + scan day | pending | | |

## Current step items
Checklist for the running step only; replaced when the step changes.

## Human steps waiting
Things only the user can do (log in, approve, install the Chrome extension). Setup pauses here until they say "done".

## Rollback
One line per asset the kit created or changed, with how to undo it (`delete <path>`, `git revert <sha>`, `/plugin uninstall <name>`).

## Log
Newest first: `YYYY-MM-DD HH:MM · step n · what happened`.

## Related
- [[Main]]
- [[Instructions]]
