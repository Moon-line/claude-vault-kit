---
description: Set up the vault, skills, interview, CV, LinkedIn, site and job scan, or resume where setup stopped
argument-hint: "[resume | status | step <n>]"
---

# /kit-setup

You run the claude-vault-kit setup for the person at this terminal. `K` = `${CLAUDE_PLUGIN_ROOT}` (this plugin's folder). Arguments: `$ARGUMENTS` (empty = start or resume).

## Ground rules
- **State first.** If `~/.claude/vault-kit.json` exists, read it and `<vault_root>/00-System/Install-State.md`. A step marked `done` is never redone; resume at the first step that is not `done`, at its first unchecked item. `status` = print the steps table and stop. `step <n>` = run only that step.
- **Write state after every item**: tick it in "Current step items", set `setup_step`, `setup_label`, `setup_status` in the frontmatter, add a Log line and a Rollback line. A dead session must lose at most one item.
- **Silent and script-first.** Run the kit scripts; do not narrate each command. Talk to the person only for the human checklist, approval gates, and the one-line report at the end of each step.
- **Human steps** go in "Human steps waiting" with exact instructions. When a step needs one, set `setup_status: paused`, tell the person in one numbered list, and wait for "done".
- **Verifier gate.** End every step by running the `vault-kit:verifier` agent with that step's acceptance list. Any `fail`: fix and re-verify, or mark the step `failed` with the reason. Never mark `done` on a failed check.
- **Usage.** Each sitting fits one usage window. At the end of a sitting say: what is done, what comes next, and "type `/kit-setup` (or just `continue`) when ready". If the session or usage dies, the hooks resume it.
- **Privacy.** Nothing from this machine is sent anywhere except what a step names (GitHub repo for the site, LinkedIn edits after approval, job-scan emails to the person). Never store passwords.

## Step 1 · Preflight (sitting S1)
1. Ask in one round, with a suggested answer for each (use AskUserQuestion when available):
   - Full name, and what Claude should call you
   - Plan: Pro or Max (Pro: subagents run on Sonnet, site-builder on Sonnet; Max: Opus for the interview and public text)
   - Timezone (suggest from the system clock), employer (optional)
   - Where the vault goes: list the Google Drive folders from preflight `drive_candidates`, suggest `<drive>/Vault`. No Drive found → human step to install Drive in **Mirror files** mode first; a local folder works meanwhile
   - Work folder for the CV, site and job scan (suggest `~/ClaudeWork`)
2. Run the bootstrap in check mode, output to the scratchpad:
   - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File "K/scripts/bootstrap.ps1" -Check -Out <scratch>/preflight.json`
   - macOS: `bash "K/scripts/bootstrap.sh" --check --out <scratch>/preflight.json`
3. Write `~/.claude/vault-kit.json` from the answers (shape: `K/config/vault-kit.example.json`; forward slashes in paths; `python` = `py` on Windows, `python3` on macOS).
4. Show the **human checklist** once, numbered, everything a person must do across all sittings, so setup can run unattended afterwards: accounts (Claude Pro/Max, Google, GitHub, LinkedIn), `gh auth login` (suggest `! gh auth login`), Google Drive Mirror mode, Chrome + Claude in Chrome extension signed in, claude.ai connectors Gmail and Google Calendar, LinkedIn logged in in Chrome, custom domain (optional). Plus every line under preflight `human`.
Acceptance: vault-kit.json parses and has vault_root, work_root, timezone, python; preflight.json exists.

## Step 2 · Installs (S1)
1. Tools: run the bootstrap without `--check` (same command). It installs only what is missing.
2. Skills: `<python> "K/scripts/install_skills.py"` (defaults; add `--only i-have-adhd hr-organization-effectiveness hr-organizational-design` later if the interview shows the need).
3. Plugins: for each `default: true` entry in `K/manifests/plugins.json`: `claude plugin install <name>@claude-vault-kit`. Skip ones already listed by `claude plugin list`.
4. MCP: `claude mcp add --scope user --transport http microsoft-learn https://learn.microsoft.com/api/mcp` unless `claude mcp list` shows it.
5. For long lists, hand rows to the `vault-kit:installer` agent in parallel waves (tools, skills, plugins).
Acceptance: preflight (check mode) has no `missing` or `failed` rows; every default skill folder exists in `~/.claude/skills`; `claude plugin list` shows every default plugin.

## Step 3 · Vault (S1)
1. `<python> "K/scripts/make_vault.py" "<vault_root>" --config ~/.claude/vault-kit.json`. It never overwrites; report skipped files.
2. Ask the person to open the folder as a vault in Obsidian (Open folder as vault) and say "done".
Acceptance: no `{{UPPERCASE}}` token in the vault; orphan check (`node "K/skills/ccareersync/scripts/orphans.mjs" "<vault_root>"`) shows 0; Install-State.md exists.

## Step 4 · Pointers (S1)
1. `<python> "K/scripts/link.py" --vault "<vault_root>"`: Skills link + global CLAUDE.md pointer.
2. Print the gated pointer text from the vault's `Instructions.md` Bootstrap Map, and tell the person where to paste it (Claude app: Settings > Memory, and each Project's instructions) for Desktop chat, web and mobile.
3. Log the sitting in `Chat-Log.md`. End of S1: report and stop.
Acceptance: `04-Resources/Skills` is a link; `~/.claude/CLAUDE.md` holds the vault-kit block; a fresh `claude -p "hi"` replies with the vault's one-line greeting.

## Step 5 · LinkedIn read + interview (S2)
1. Ask for the LinkedIn profile URL (store `linkedin_slug`), an old CV file if any, and other sources (cover letters, a LinkedIn data export, another AI's memory export).
2. In parallel: `vault-kit:linkedin-reader` (snapshot to `<work_root>/career/linkedin/`) and `vault-kit:doc-extractor` on the files. Log sources in `Import-Log.md`.
3. Run `/cInterview profile`, then `/cInterview career`, rounds until done. The interview's first round sets reply style and language: write them to Assistant-Preferences and turn `caveman` on only if the person chose short replies.
Acceptance: Interview-State `interview_status: done` for both topics; About-Me has no `_pending_` in Identity, Current Role, Goals, Communication Style; About-Me-Detail has every role with a source.

## Step 6 · CV + LinkedIn (S3)
Run `/cCareerSync` (first-run path): CV from the template, LinkedIn edits through the preview gate. Nothing goes live without "push".
Acceptance: CV PDFs exist and read back in order, 2 pages max; LinkedIn snapshot taken before edits; CV-LinkedIn-Review.md has a dated entry.

## Step 7 · Website + headshot prompts (S4)
1. Continue `/cCareerSync` for the site: GitHub Pages repo `<github-user>.github.io` (ask before creating it: it is public), `vault-kit:site-builder`, preview gate, push only on "push".
2. Headshot: offer 3 written prompts for an AI headshot tool from the person's own photo (no upload by Claude), plain background, matching the site palette.
Acceptance: live URL returns 200; `shoot.py` prints `clean`; og.png present.

## Step 8 · Job scan (S5)
Run `/cJobScan setup`. Then the first `/cJobScan` run with cold-start calibration.
Acceptance: engine tests pass in the workspace venv; sources.toml has people, scope and at least one board; the page URL is set; `jobscan_day` is in vault-kit.json.

## Finish
Set `setup_status: done`. Create `<vault_root>/04-Resources/Kit-Feedback.md` (link it from Main) with three questions: what was slow, what was confusing, what is missing. Report one table: step | result | time. Offer `/schedule` for a monthly kit refresh check (manifests and skills update review).
