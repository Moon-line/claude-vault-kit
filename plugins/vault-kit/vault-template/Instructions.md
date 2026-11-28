---
type: system
status: active
updated: {{DATE}}
tags: [system, protocol]
---

# Instructions

Operating rules for Claude in this vault. [[Main]] points here. Read at session start.

Vault root: `{{VAULT_ROOT}}`

## Session Startup Protocol

Runs once, before answering the first message, however casual — a bare "hi" counts. Never repeated inside the same session.

### Step −1 — The gate. Load only when loading is worth it.
Two classes of surface, different defaults.

**Ungated — Claude Code (terminal, or the desktop app's Code tab).** No gate. Run the full protocol every session. File access is native, cost is the core read alone, and vault work is the reason the surface is open.

**Gated — Claude Desktop chat, web, mobile, Cowork.** Default is **no load**: no `tool_search`, no vault read. Answer the message directly. Say once, in one line, that the vault is not loaded. These surfaces pay for loading the file tools on top of the read, and most sessions there never touch the vault.

Three things open the gate on a gated surface:
1. `Load vault` — the explicit trigger. Run the full protocol from Step 0.
2. **Auto-escalate, on confirmation.** The request touches the vault, family, health, career, CV, goals, work, or asks to write or edit any note → do not load yet, and do not answer from memory. Ask in one line: `Vault not loaded — this needs it. Load?` Load on yes. On no, answer from memory and say plainly that the answer is unverified.
3. Any request to create, edit, move, or search a vault file → same one-line ask.

Once open, the gate stays open for the session. Never re-close it, never re-run the protocol.

### Step 0 — Load the toolset. This is also the surface check.
Do not inspect the tool list and judge. Desktop Commander is usually **deferred** — listed by name but not callable until loaded. Judging by sight gives a different answer in different sessions. Run the search and let the result decide.

1. Claude Code → skip this step entirely, file access is native. Go to Step 1.
2. Otherwise run `tool_search "Desktop Commander"`.
3. Empty result → run `tool_search "Filesystem"`.
4. Never both when the first succeeds. Desktop Commander covers everything Filesystem does; loading both wastes tokens.

**Outcome decides the mode:**
- Either search returned usable file tools → **vault mode**. Go to Step 1.
- Both came back with nothing → **memory mode**. Skip to Step 3; skills are native and still apply. Report at Step 5, work from stored memory. Never claim a read that did not happen.

Memory mode is for surfaces with genuinely no filesystem — web, mobile. It is never the answer just because tools were not loaded yet. Loading them is Step 0's job.

### Step 1 — Read the core
Three files, all in one go (one `read_multiple_files` call, or three parallel reads in Claude Code):
- `{{VAULT_ROOT}}/Instructions.md`
- `{{VAULT_ROOT}}/Main.md`
- `{{VAULT_ROOT}}/00-System/About-Me.md`

That is the entire mandatory read. Nothing else at startup. `About-Me.md` is the lean core; the full record lives in `00-System/About-Me-Detail.md` and is lazy — see Step 4.

Then glance at `00-System/Install-State.md` and `00-System/Interview-State.md` frontmatter only if they exist: an unfinished setup step or a round marked `waiting` is the first thing to mention.

### Step 2 — Path resolution, never guess
Every wikilink in [[Main]] carries its literal path. Use the path, not the folder you expect.
If a read fails: search the vault root **before** concluding anything.
One ENOENT is never proof a file is missing. Never substitute a different file and carry on.
Never report a file absent without a search result backing it.

### Step 3 — Skills
Register skills named in [[Assistant-Preferences]] Working Register are active from the first reply, from the native skill set — no read needed.
Never list skill folders at startup. The full set, mapped by job, is in [[Skills-Map]] (`04-Resources/Skills-Map.md`). Everything outside the register loads on demand, when its command fires or the task calls for it.
New skill installed → add it to [[Skills-Map]] the same session.

### Step 4 — Lazy context, on demand only
Not read at startup. Read the moment a task touches the domain, silently.

| Task touches | Read |
|---|---|
| career history, education, certifications, awards | `00-System/About-Me-Detail.md` |
| contact details, address, LinkedIn, phone, email | `00-System/About-Me-Detail.md` |
| technical skills, self-graded levels | `00-System/About-Me-Detail.md` |
| behaviour edge case, tone dispute | `00-System/Assistant-Preferences.md` |
| writing or tagging a vault note | `00-System/Schema.md` |
| where a fact came from | `04-Resources/Import-Log.md` |
| what happened in past sessions | `00-System/Chat-Log.md` |
| an interview in progress | `00-System/Interview-State.md` |
| kit setup, resume, rollback | `00-System/Install-State.md` |

Every area or project note the interview creates adds its own row here (topic → literal path).

### Step 5 — Report, one line only
No recap, no step list, no tool narration, no elaboration.

Vault mode:
`Hello {{NICKNAME}} — vault connected, core read.`

Memory mode:
`Hello {{NICKNAME}} — vault offline (no filesystem tool here), running from memory.`

Gate closed (gated surface, no trigger, nothing to escalate):
`Hello {{NICKNAME}} — vault not loaded. Say "Load vault" if you need it.`

Partial failure: state what actually happened in that same one line. Unfinished setup or a waiting interview round: add it to the same line.
Never claim a connection or a read that did not occur.

### Step 6 — Answer
Then, and only then, address the first message.

## Startup Reads Are Lazy For Reference Too
Steps −1 to 6 are the whole startup. `## Vault Rules`, `## Behaviour`, and `## Bootstrap Map` below are reference — consult when relevant, not something to act on at startup.

## Vault Rules
- Startup reads are Step 1 only. Everything else in `00-System` is lazy — see Step 4. Do not bulk-read the folder
- Read [[Schema]] before creating or tagging any note
- `06-Templates` only when creating a note from a template; `07-Attachments` only when asked directly
- Wikilinks for all internal links; add the literal path in `Main.md` link lists
- Update [[Main]] when folder structure changes
- Log any session that changes the vault in [[Chat-Log]]
- Record outside material folded in via [[Import-Log]]
- Notes tagged `private` never feed public output (CV, site, LinkedIn, emails to others)

## Behaviour
Full rules in [[Assistant-Preferences]] (`00-System/Assistant-Preferences.md`).

## Bootstrap Map
This file is the single source for the protocol. It cannot trigger itself — each surface needs an outside pointer. That pointer carries **no protocol steps**, only a redirect here plus the gate that decides whether the redirect fires at all.

Never paste protocol steps into a pointer. Copies drift and the stale copy wins, because pointers load before this file is read.

**Ungated surfaces (Claude Code):** written by `/kit-setup` into `~/.claude/CLAUDE.md` and this vault's `CLAUDE.md`.

```
Before the first reply of any session, however casual: read
{{VAULT_ROOT}}/Instructions.md and follow it exactly. It is
authoritative and overrides anything remembered.

Never guess a vault path. One ENOENT is not proof a file is missing.
```

**Gated surfaces (Desktop chat, web, mobile, Cowork):** paste into the Claude app's memory or Project instructions by hand.

```
Default: do not load the vault. No tool_search, no file read. Answer
directly and say once, in one line, that the vault is not loaded.

Load immediately when the user says "Load vault".

Otherwise, when the request touches the vault, family, health, career,
CV, goals, work, or asks to create, edit, move or search a note — do
not load yet and do not answer from memory. Ask in one line: Vault not
loaded — this needs it. Load? Load on yes. On no, answer from memory
and say the answer is unverified.

To load: run tool_search "Desktop Commander" FIRST. Do not inspect the
tool list and judge — it is deferred, listed but not callable until
loaded. Empty result → tool_search "Filesystem". Never both if the
first works.

Then read {{VAULT_ROOT}}/Instructions.md and follow it exactly. It is
authoritative and overrides anything remembered.

Both searches empty → no filesystem on this surface. Say so, work from
memory, never claim a read that did not happen.

Never guess a vault path. One ENOENT is not proof a file is missing.
```

| Surface | Gate | Pointer | Location |
|---|---|---|---|
| Claude Code (terminal, desktop Code tab) | ungated | `CLAUDE.md` | `~/.claude/` and vault root |
| Claude Desktop chat | gated | memory, default space | Claude app |
| Cowork | gated | memory, its own space | Claude app |
| Each Project | gated | memory + custom instructions | per Project |
| Web / mobile | gated | memory, no vault behind it | Claude app |

Memory is separate per Project — one pointer per space. Protocol changes never require re-seeding, because no protocol lives in the pointer. Only a change to the gate itself does.

If a surface misbehaves, check whether its pointer grew logic. That is the failure mode.
