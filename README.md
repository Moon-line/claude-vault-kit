# claude-vault-kit

Sets up Claude Code on a new laptop so it knows you. It builds an Obsidian vault on Google Drive that Claude reads every session, interviews you to fill it, then rebuilds your CV, LinkedIn profile and personal site from what it learned, and runs a weekly job scan. Windows and macOS.

Claude does the work in your terminal. You answer questions and approve anything public before it goes live.

## You need
- Claude Pro or Max
- A Google account (Drive, Gmail, Calendar), a GitHub account, a LinkedIn profile
- Google Chrome
- Five sittings, each sized to fit one usage window. Time per sitting is measured in the v1.0 dry run.

## Install
1. Install Claude Code.
   - Windows (PowerShell): `irm https://claude.ai/install.ps1 | iex`
   - macOS (Terminal): `curl -fsSL https://claude.ai/install.sh | bash`
2. Run `claude` and log in.
3. In Claude Code, type:
   ```
   /plugin marketplace add Moon-line/claude-vault-kit
   /plugin install vault-kit@claude-vault-kit
   /kit-setup
   ```
4. Claude shows one checklist of things only you can do (logins, the Chrome extension, Drive set to Mirror files). Do them when asked; the rest runs on its own until it needs your approval.

If a session ends or you hit a usage limit, open `claude` again and type `continue`. Setup picks up at the step it stopped.

## The five sittings
| Sitting | What happens | Usage (Pro) |
|---|---|---|
| S1 | Checks your machine, installs tools, skills and plugins, creates the vault, points Claude at it | measured at v1.0 |
| S2 | Reads your LinkedIn profile (read only) and old CV, then interviews you in short rounds on a private page | measured at v1.0 |
| S3 | Rebuilds your CV and proposes LinkedIn edits | measured at v1.0 |
| S4 | Builds your personal site on GitHub Pages, writes headshot prompts | measured at v1.0 |
| S5 | Sets up the weekly job scan and runs it once | measured at v1.0 |

## After setup
| Command | Does |
|---|---|
| `/cInterview [topic]` | More question rounds whenever you want Claude to learn something |
| `/cCareerSync` | Updates CV, site and LinkedIn together after a new role, cert or project |
| `/cJobScan` | Weekly scan: email with your top 10 and a private results page with feedback buttons |
| `/cCalendarUpdate` | Pastes an invite or a loose note into Google Calendar |
| `/last30days <topic>` | What people said about a topic in the last month |

## What it changes on your computer
- Installs Git, GitHub CLI, Node, Python, Obsidian, Google Drive, agent-browser and Playwright if missing (winget or Homebrew; nothing with admin rights without asking you)
- Adds skills to `~/.claude/skills` and plugins from this marketplace, each pinned to a tested version
- Writes `~/.claude/vault-kit.json` (your settings) and a short block in `~/.claude/CLAUDE.md` between `vault-kit` markers; your own text there is kept
- Creates the vault folder you choose and a work folder for the CV, site and job scan

Every change is listed with its undo in `00-System/Install-State.md` in your vault.

## Privacy
- Your vault, CV and settings stay on your computer and your Google Drive.
- LinkedIn is read in your own Chrome. Nothing on LinkedIn, GitHub or your site changes until you say "push".
- Interview answers are saved on a private claude.ai page only you can open.
- Notes about health, family or money are marked private and never reach your CV, site or LinkedIn.
- No passwords are stored. Job sites are read as a guest.

## Update and remove
- Update (in a terminal): `claude plugin marketplace update claude-vault-kit`, then `claude plugin update vault-kit@claude-vault-kit`. Your vault is never touched by an update.
- Remove: `claude plugin uninstall vault-kit@claude-vault-kit`, delete `~/.claude/vault-kit.json` and the `vault-kit` block in `~/.claude/CLAUDE.md`. Your vault stays yours.

## More
- How it is built and why: [BLUEPRINT.md](BLUEPRINT.md)
- Problems or ideas: open an issue, or fill in `Kit-Feedback.md` in your vault at the end of setup.

Third-party skills and plugins keep their own licenses; see `plugins/vault-kit/manifests/`. The kit itself is MIT licensed.
