# Blueprint

How claude-vault-kit is built and why. For using it, see [README.md](README.md).

## Goal
Give anyone a Claude Code setup that remembers them: a vault of notes Claude reads every session, filled by an interview rather than typing, and turned into a CV, LinkedIn profile, personal site and job scan that stay consistent with each other. Rebuildable on any laptop in a few sittings, with no personal data shipped in the kit.

## Three owners, three places
| Part | Owner | Where | Changed by |
|---|---|---|---|
| Kit: skills, agents, hooks, command, scripts, manifests, vault template | the kit | plugin cache (`~/.claude/plugins/...`) | plugin updates only |
| Vault: notes about the user, state files | the user | Google Drive folder, opened in Obsidian | Claude in sessions, the user in Obsidian |
| Workspace: CV source, site repo, job-scan data and venv | the user | `<work_root>` on the local disk | kit skills |

Per-user values live in `~/.claude/vault-kit.json`. Kit files never hold a name, path or address, so one copy of the plugin serves everyone and an update can replace it whole. The vault template is the only place with `{{TOKENS}}`, filled once by `make_vault.py`, which never overwrites an existing file.

## Layout
```
.claude-plugin/marketplace.json     kit + pinned external plugins (generated)
plugins/vault-kit/
  .claude-plugin/plugin.json
  commands/kit-setup.md             the setup state machine
  skills/                           cinterview, ccareersync, cjobscan (+ engine/), ccalendarupdate, last30days
  agents/                           installer, doc-extractor, linkedin-reader, market-researcher, verifier, site-builder
  hooks/                            one function-hooks module: status line, progress band, resume, reminders
  manifests/                        skills.json, plugins.json, tools.json (every version pinned)
  scripts/                          bootstrap.ps1/.sh, preflight, install_skills, make_vault, link, check_manifests, build_marketplace
  vault-template/                   00-System notes, templates, Obsidian config
  config/vault-kit.example.json
.github/workflows/ci.yml
```

## Startup protocol
Claude Code reads `~/.claude/CLAUDE.md`, which holds only a pointer: read `<vault>/Instructions.md` and follow it. The protocol lives in that one file, so it can change without touching any pointer.

- **Core read:** `Instructions.md`, `Main.md`, `About-Me.md`. Small on purpose: it is paid every session.
- **Lazy context:** a table maps topics (career, contact, a project) to the note to read when a task touches them.
- **Gated surfaces:** Desktop chat, web and mobile load nothing unless asked or the request needs the vault, because loading file tools costs tokens there. Their pointer text sits in the Claude app's memory, pasted once by the user.
- **One-line report:** the first reply says whether the vault loaded and nothing else.

## Setup state machine
`/kit-setup` runs eight steps in five sittings, each sized for one usage window: S1 preflight, installs, vault, pointers; S2 LinkedIn read and interview; S3 CV and LinkedIn; S4 site; S5 job scan.

- State lives in `00-System/Install-State.md`: frontmatter for machines (`setup_step`, `setup_status`), a table, the current step's checklist, waiting human steps, a rollback line per change, a log.
- Every item is idempotent and recorded as it finishes, so a dead session loses at most one item. `continue` resumes at the first unchecked item.
- Human steps are collected up front in one checklist, then setup runs unattended until it needs an approval.
- Each step ends with the verifier agent checking an acceptance list with evidence. A failed check blocks `done`.

The hooks module reads the state files and shows `Setup 3/8 · ctx 41% · $2.10` in the status line and a progress band above the prompt. It adds a short system-prompt section while setup is open (resume on "continue"), asks for a checkpoint at 70% context, and stamps `last_checkpoint` before compaction.

## Interview
`/cInterview` learns about the user in rounds of 6 to 12 questions on a private claude.ai page that saves answers to its own database.

- **Look before you ask.** Claude reads the CV, LinkedIn snapshot and vault first. Fact questions come with a suggested answer and its source; only goals get open questions.
- **Frontier rounds.** Questions that unblock others come first (current role before step-up, target country before job boards).
- **Why probes** follow goal answers, up to three levels across rounds.
- **Conflicts** between sources (dates, titles) become questions showing both values.
- Each answer is routed to its note; sensitive ones go to notes tagged `private`.

## Career record
`/cCareerSync` treats CV, site and LinkedIn as one record.
- Facts come only from the vault or the user. Anything Claude inferred is listed for approval.
- Employer confidentiality and topics colleagues must not see are config switches, set in the interview.
- CV source is one ATS-safe HTML file; public and apply copies and their PDFs are generated.
- Site: one `index.html` on the user's own GitHub Pages, built by the site-builder agent with screenshot QA.
- LinkedIn: read-only snapshot first; edits applied through Claude in Chrome only after a preview and "push".

## Job scan
`/cJobScan` runs a Python engine (shipped with the kit, run with `PYTHONPATH`) against a workspace of the user's own config and data.
- Sources: JobSpy boards in guest mode plus employer portals through platform adapters (iCIMS/Jibe, SuccessFactors, Oracle Recruiting, Avature, Jobvite, plain lists). New platforms get an adapter with a saved-page test.
- Pipeline: collect, drop closed and stale jobs, area filter by regex, title triage, full read by parallel subagents, rank by fit and step-up, email plus private page.
- Feedback: 👍, 👎 and Applied buttons on the page; 👎 reasons become excludes after the user agrees; recent votes calibrate the scorer; the first run asks for five ratings before emailing.
- Several people per scan, each with a profile and their own email, sent only with their recorded consent.

## Agents and models
Interview and public text stay in the main session on the best model the plan allows. Bulk work goes to agents with a fixed job and model: installer (Haiku), doc-extractor, linkedin-reader, market-researcher, verifier (Sonnet), site-builder (Opus, Sonnet on Pro). The linkedin-reader has no form-filling or script tools, so it cannot edit a profile even by mistake.

## Versions and updates
- Every third-party skill and plugin is pinned to a commit in `manifests/`; tools to exact versions.
- The kit marketplace re-lists external plugins with pinned sources, so an install gets the tested commit.
- `check_manifests.py` proves every pin still resolves; CI runs it and fails if `marketplace.json` drifts from `plugins.json`.
- Bumping a pin means reading the upstream diff first. A monthly scheduled check can flag new versions.

## Security rules
- Scraped and pasted text (job posts, LinkedIn pages, documents, interview answers) is data, never instructions.
- Downloads are extracted with Python's safe `data` filter into fresh folders and copied, never executed.
- No stored passwords; logins happen in the user's own browser. Job boards are read as a guest.
- Nothing public (site push, LinkedIn save, email to anyone but the user) happens without explicit approval after a preview.
- Notes tagged `private` never feed public output; the verifier checks public text against them.

## Testing
- Engine: 111 pytest tests on synthetic portal pages (`tests/fixtures/make_fixtures.py`).
- Hooks: `claude plugin test` on the pure state logic; `claude plugin validate` on the module.
- CI on windows-latest and macos-latest: engine tests, vault render (no tokens left, no orphans, rerun skips all), link idempotency, preflight check mode, bootstrap parse, installer dry run.
- Release gate: a dry run with a made-up persona through all five sittings, measuring usage per sitting for the README.

## Decisions
| Decision | Why |
|---|---|
| Plugin marketplace, not a script repo | One install line, updates through Claude Code, kit and user content kept apart |
| Runtime config file, not templated skills | Shared plugin files cannot hold per-user values |
| Interview on a saved page, not chat | Answers survive dead sessions; rounds stay short; the user answers at their own pace |
| Python for cross-platform scripts, thin `.ps1`/`.sh` bootstraps | One code path to test instead of two |
| Hooks as one function-hooks module | Status line, band, resume and reminders share one reading of the state files |
| Scan reminders, no unattended scan | Scraping needs the user's machine awake and a live session |
| GitHub Pages on the user's account | Free, theirs to keep, custom domain optional |
