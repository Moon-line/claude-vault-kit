---
type: system
status: active
updated: {{DATE}}
tags: [system, schema]
---

# Schema

Rules for note shape in this vault. Every new note follows this.

## Frontmatter
Required on every note:

```yaml
---
type: <see table>
status: <see table>
updated: YYYY-MM-DD
tags: [lowercase, hyphenated]
---
```

`updated` changes on every edit. No `created` field — Obsidian tracks it.

Exempt: `.base` files. Pure YAML, no `---` block possible. They carry no frontmatter and are not notes.

## type
| type | Meaning | Folder |
|---|---|---|
| `system` | How Claude operates here | 00-System, root |
| `inbox` | Unsorted capture, not yet filed | 01-Inbox |
| `area` | Ongoing domain, no end date | 02-Areas |
| `project` | Active work with an end state | 03-Projects |
| `resource` | Reference, no action needed | 04-Resources |
| `archive` | Closed, dead, or superseded | 05-Archive |
| — | Files in `06-Templates` carry the frontmatter of the note they create | 06-Templates |

## status
| status | Use |
|---|---|
| `active` | Current and trusted |
| `stale` | Real but out of date — flag the date inside the note |
| `paused` | Project on hold, will resume |
| `superseded` | Replaced by a newer note — name the replacement |
| `closed` | Finished, kept as record |

## Filing Logic
Ask in order:
1. Does it tell Claude how to behave? → `00-System`
2. Does it have an end state? → `03-Projects`. No end state, ongoing? → `02-Areas`
3. Is it reference you consult but never act on? → `04-Resources`
4. Is it finished, dead, or replaced? → `05-Archive` — move the file, never delete
5. Unsure? → `01-Inbox`, file properly later

Archive keeps its original filename plus a qualifier when needed: `Learning-Plan-2025`.

## Note Body
- `# Title` matching the filename
- One orientation line under the title — what this note is and is not
- `## Related` last, wikilinks only

## Naming
Title Case, hyphens between words, no spaces. `Work-Example-Corp.md`, not `work example corp.md`. Year suffix when versioned.

## Tags
Lowercase, hyphenated, no nesting. Reuse before inventing. Starter set: `system` `protocol` `schema` `log` `import` `provenance` `work` `career` `family` `personal` `private` `health` `interests` `learning` `ai` `skills` `data` `archive`. Add new tags here when first used.

## Skill Files
`04-Resources/Skills/` is linked to `~/.claude/skills` — every `SKILL.md` there is a live skill. Exempt from this schema: no frontmatter changes, no links added. They join the graph through [[Skills-Map]], which links each by full path (`[[04-Resources/Skills/<name>/SKILL|<name>]]`) because all share the filename `SKILL`. Kit skills (`cCareerSync`, `cJobScan`, `cInterview`, `cCalendarUpdate`) live in the plugin, not this folder.

## Privacy Marker
Notes holding health, children, relationship, money or immigration detail carry `private` in tags and a line stating they are excluded from professional output. Claude never quotes a `private` note in a CV, site, LinkedIn text or email to someone else.

## Links
Wikilinks always, `[[Note-Name]]`. Move a note, fix the inbound links same session. No orphans — every note reachable from [[Main]] or from a note that is.

## Related
- [[Main]]
- [[Instructions]]
