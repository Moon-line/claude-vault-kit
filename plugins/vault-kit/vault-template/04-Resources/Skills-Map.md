---
type: resource
status: active
updated: {{DATE}}
tags: [ai, skills]
---

# Skills Map

Every skill and plugin the kit installed, grouped by job. A map only — skills live in `04-Resources/Skills/` (linked to `~/.claude/skills`) or in a plugin, and Claude Code loads them live. Never edit a `SKILL.md` to add links.

Links use full paths because every skill file is named `SKILL.md`. Versions and pinned commits: the kit's `manifests/skills.json`.

## Writing Register
One prose owner per session; [[Assistant-Preferences]] says which is on.

| Skill | Does | Trigger |
|---|---|---|
| [[04-Resources/Skills/stop-slop/SKILL\|stop-slop]] | Strips AI writing patterns | On by default |
| [[04-Resources/Skills/caveman/SKILL\|caveman]] | Compressed, clipped replies | On if reply style is "short and clipped" |
| [[04-Resources/Skills/humanizer/SKILL\|humanizer]] | Audit pass for public text (CV, LinkedIn, site) | Manual, `/humanizer` |
| [[04-Resources/Skills/i-have-adhd/SKILL\|i-have-adhd]] | Next-action-first shaping | Manual, `/i-have-adhd` |

## Career & CV
| Skill | Does | Trigger |
|---|---|---|
| cCareerSync (kit) | CV, site and LinkedIn as one record: review, survey, build, preview gate, publish, vault log | `/cCareerSync` |
| cInterview (kit) | Numbered question rounds on a private page; answers routed to vault notes | `/cInterview [topic]` |
| cJobScan (kit) | Weekly job scan per person: email + private results page with feedback | `/cJobScan [setup\|person\|all]` |
| [[04-Resources/Skills/resume-ats-optimizer/SKILL\|resume-ats-optimizer]] | ATS keyword match and format check | Auto on CV/ATS asks |
| [[04-Resources/Skills/resume-bullet-writer/SKILL\|resume-bullet-writer]] | Weak bullets to achievement bullets | Auto on bullet rewrites |
| [[04-Resources/Skills/linkedin-profile-optimizer/SKILL\|linkedin-profile-optimizer]] | Headline, About, recruiter search | Auto on LinkedIn asks |
| [[04-Resources/Skills/career-changer-translator/SKILL\|career-changer-translator]] | Transferable skills across industries | Auto on career-change asks |

## Org & HR
| Skill | Does | Trigger |
|---|---|---|
| [[04-Resources/Skills/hr-organization-effectiveness/SKILL\|hr-organization-effectiveness]] | Org health, operating model fitness, capability gaps | Auto on OE asks |
| [[04-Resources/Skills/hr-organizational-design/SKILL\|hr-organizational-design]] | Structure, spans and layers, reorg design | Auto on org design asks |

## Research & Web
| Skill | Does | Trigger |
|---|---|---|
| last30days (kit) | What people said about a topic in the last 30 days, web search only, no API keys | `/last30days` |
| [[04-Resources/Skills/agent-browser/SKILL\|agent-browser]] | Browser automation CLI | On demand |

## Web & UI Design
Several fire on page builds. Name the one you want when it matters.

| Skill | Does | Trigger |
|---|---|---|
| [[04-Resources/Skills/design-taste-frontend/SKILL\|design-taste-frontend]] | Anti-slop art direction for sites and app screens | Auto on page build |
| [[04-Resources/Skills/web-design-engineer/SKILL\|web-design-engineer]] | HTML/CSS/React pages, dashboards, decks, prototypes | Auto on visual front-end work |
| motionsites-web-builder (plugin, optional) | Video-led heroes and landing pages; fetched from its own repo, vendor media not redistributed | `/motionsites-web-builder` |
| ui-ux-pro-max (plugin) | Styles, palettes, fonts, UX rules | `ui-ux-pro-max:*` |

## Productivity
| Skill | Does | Trigger |
|---|---|---|
| cCalendarUpdate (kit) | Event text to Google Calendar in your timezone | `/cCalendarUpdate` |
| [[04-Resources/Skills/prompt-master/SKILL\|prompt-master]] | Rough idea to paste-ready prompt for a named AI tool | Manual, `/prompt-master` |

## Meta
| Skill | Does | Trigger |
|---|---|---|
| [[04-Resources/Skills/find-skills/SKILL\|find-skills]] | Finds and installs new skills | On demand |

## Plugins
| Plugin | Gives |
|---|---|
| vault-kit | kit skills (cCareerSync, cInterview, cJobScan, cCalendarUpdate, last30days), setup command, hooks, status line |
| superpowers | brainstorming, planning, TDD, debugging, code review |
| ui-ux-pro-max | design data and sub-skills |
| diagram-design | editorial diagrams |
| animate | short code-made animations |
| desktop-commander | file tools for Desktop chat and Cowork |
| pdf-viewer · data · productivity | from Anthropic's knowledge-work-plugins |
| obsidian | Obsidian markdown, bases, canvas and CLI skills |
| motionsites-web-builder | optional, offered at the site sitting |
| microsoft-learn (MCP) | official Microsoft docs search |

## Related
- [[Main]]
- [[Instructions]]
- [[Assistant-Preferences]]
- [[Chat-Log]]
