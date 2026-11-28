// Fallback for Claude Code builds without function-hook modules: the same resume context, job-scan reminder
// and checkpoint stamp as register.tsx, as classic command hooks. Silent when the module already runs
// (it sets VAULT_KIT_MODULE=1 before these hooks start). Node 20+, no dependencies.
// Usage: node classic.mjs session-start | pre-compact
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

const DAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat']

function read(path) {
  try { return existsSync(path) ? readFileSync(path, 'utf8') : undefined } catch { return undefined }
}

export function frontmatter(text) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text || '')
  const out = {}
  if (!m) return out
  for (const line of m[1].split(/\r?\n/)) {
    const kv = /^([A-Za-z_][\w-]*):\s*(.*?)\s*(#.*)?$/.exec(line)
    if (kv) out[kv[1]] = kv[2].replace(/^["']|["']$/g, '')
  }
  return out
}

export function isoDate(d) {
  const p = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export function context(cfg, install, interview, now, scannedToday) {
  const lines = []
  const s = frontmatter(install)
  if (s.setup_step && s.setup_status && s.setup_status !== 'done') {
    lines.push(`claude-vault-kit setup is unfinished: step ${s.setup_step} of ${s.setup_total || 8}` +
      `${s.setup_label ? ` (${s.setup_label})` : ''}, status ${s.setup_status}. Mention it in your first reply in one ` +
      'line. When the user says "continue", run /kit-setup resume. After every finished setup step, update ' +
      '00-System/Install-State.md before doing anything else.')
  }
  const iv = frontmatter(interview)
  if (iv.interview_status === 'waiting') {
    lines.push(`A /cInterview round is out (topic ${iv.topic || 'profile'}, round ${iv.round || '?'}). On "round done", ` +
      'or before other interview work, read its answers as the cinterview skill says.')
  }
  let reminder
  const idx = DAYS.indexOf(String(cfg.jobscan_day || '').slice(0, 3).toLowerCase())
  if (idx >= 0 && now.getDay() === idx && !scannedToday) reminder = 'Job scan due today: /cJobScan'
  else if (idx >= 0 && now.getDay() === (idx + 1) % 7) reminder = 'Job scan feedback round: /cJobScan feedback'
  if (reminder) lines.push(`Tell the user once, in one line: ${reminder}.`)
  return { text: lines.join('\n'), reminder }
}

export function stamp(text, iso) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text)
  if (!m) return text
  const body = /^last_checkpoint:.*$/m.test(m[1])
    ? m[1].replace(/^last_checkpoint:.*$/m, `last_checkpoint: ${iso}`)
    : `${m[1]}\nlast_checkpoint: ${iso}`
  return text.replace(m[0], `---\n${body}\n---`)
}

function main(mode) {
  if (process.env.VAULT_KIT_MODULE === '1') return
  let cfg
  try { cfg = JSON.parse(read(join(homedir(), '.claude', 'vault-kit.json')) || 'null') } catch { cfg = null }
  if (!cfg || !cfg.vault_root) return
  const installPath = join(cfg.vault_root, '00-System', 'Install-State.md')
  const install = read(installPath)

  if (mode === 'pre-compact') {
    const s = frontmatter(install)
    if (install && s.setup_status && s.setup_status !== 'done') {
      try { writeFileSync(installPath, stamp(install, new Date().toISOString())) } catch { /* vault offline */ }
    }
    return
  }
  const now = new Date()
  const run = cfg.work_root ? join(cfg.work_root, 'jobscan', 'runs', isoDate(now), 'candidates.json') : ''
  const { text, reminder } = context(cfg, install, read(join(cfg.vault_root, '00-System', 'Interview-State.md')),
    now, run ? existsSync(run) : false)
  if (!text) return
  process.stdout.write(JSON.stringify({
    ...(reminder ? { systemMessage: reminder } : {}),
    hookSpecificOutput: { hookEventName: 'SessionStart', additionalContext: text },
  }))
}

if (process.argv[1] && process.argv[1].endsWith('classic.mjs')) main(process.argv[2])
