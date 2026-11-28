// Pure helpers: parse the kit's state files and decide what to show. No engine calls, so tests run them directly.

export type KitConfig = {
  vault_root?: string
  work_root?: string
  nickname?: string
  jobscan_day?: string
}

export type Setup = { step: number; total: number; status: string; label: string }
export type Interview = { status: string; round: number; topic: string }

const DAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat']

/** YAML frontmatter as flat strings (the kit's state files only use `key: value` lines). */
export function frontmatter(text: string): Record<string, string> {
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text)
  const out: Record<string, string> = {}
  if (!m) return out
  for (const line of m[1]!.split(/\r?\n/)) {
    const kv = /^([A-Za-z_][\w-]*):\s*(.*?)\s*(#.*)?$/.exec(line)
    if (kv) out[kv[1]!] = kv[2]!.replace(/^["']|["']$/g, '')
  }
  return out
}

export function parseSetup(text: string | undefined): Setup | undefined {
  if (!text) return undefined
  const f = frontmatter(text)
  const step = Number(f.setup_step)
  const total = Number(f.setup_total)
  if (!Number.isFinite(step) || !Number.isFinite(total) || total <= 0) return undefined
  return { step, total, status: f.setup_status || 'running', label: f.setup_label || '' }
}

export function parseInterview(text: string | undefined): Interview | undefined {
  if (!text) return undefined
  const f = frontmatter(text)
  if (!f.interview_status) return undefined
  return { status: f.interview_status, round: Number(f.round) || 0, topic: f.topic || 'profile' }
}

export const isSetupOpen = (s: Setup | undefined): s is Setup => !!s && s.status !== 'done'

export function bar(done: number, total: number, width = 8): string {
  const full = Math.max(0, Math.min(width, Math.round((done / total) * width)))
  return '▓'.repeat(full) + '░'.repeat(width - full)
}

/** Status line text, or undefined when the kit has nothing to say (leaves the line to others). */
export function statusText(setup: Setup | undefined, iv: Interview | undefined,
                           ctxPercent: number | undefined, usd: number | undefined): string | undefined {
  const parts: string[] = []
  if (isSetupOpen(setup)) parts.push(`Setup ${setup.step}/${setup.total}${setup.status === 'failed' ? ' ⚠' : ''}`)
  if (iv?.status === 'waiting') parts.push(`Interview r${iv.round} waiting`)
  if (!parts.length) return undefined
  if (ctxPercent !== undefined) parts.push(`ctx ${Math.round(ctxPercent)}%`)
  if (usd !== undefined) parts.push(`$${usd.toFixed(2)}`)
  return parts.join(' · ')
}

/** One line above the prompt while setup is open. */
export function bandText(setup: Setup | undefined, iv: Interview | undefined): string | undefined {
  if (!isSetupOpen(setup)) return undefined
  const head = `Kit setup ${bar(setup.step - (setup.status === 'done' ? 0 : 1), setup.total)} ${setup.step}/${setup.total}`
  const label = setup.label ? ` · ${setup.label}` : ''
  const state = setup.status === 'failed' ? ' · failed, say "continue" to retry' :
    setup.status === 'paused' ? ' · paused, say "continue"' : ''
  const ivs = iv?.status === 'waiting' ? ` · interview round ${iv.round} waiting` : ''
  return head + label + state + ivs
}

export type Nudge = { key: string; text: string }

/** Job-scan reminder for this date: scan day, or the day after (feedback round). */
export function jobscanNudge(day: string | undefined, now: Date, scannedToday: boolean): Nudge | undefined {
  const d = (day || '').slice(0, 3).toLowerCase()
  const idx = DAYS.indexOf(d)
  if (idx < 0) return undefined
  const date = isoDate(now)
  if (now.getDay() === idx && !scannedToday) return { key: `jobscan:${date}`, text: 'Job scan due today: /cJobScan' }
  if (now.getDay() === (idx + 1) % 7) return { key: `jobfeedback:${date}`, text: 'Job scan feedback round: /cJobScan feedback' }
  return undefined
}

export function isoDate(d: Date): string {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

/** System-prompt section for the model: what is unfinished and what to do about it. */
export function resumeSection(setup: Setup | undefined, iv: Interview | undefined, checkpoint: boolean): string | undefined {
  const lines: string[] = []
  if (isSetupOpen(setup)) {
    lines.push(`claude-vault-kit setup is unfinished: step ${setup.step} of ${setup.total}` +
      `${setup.label ? ` (${setup.label})` : ''}, status ${setup.status}. ` +
      'Mention it in your first reply in one line. When the user says "continue", run /kit-setup resume. ' +
      'After every finished setup step, update 00-System/Install-State.md before doing anything else.')
  }
  if (iv?.status === 'waiting') {
    lines.push(`A /cInterview round is out (topic ${iv.topic}, round ${iv.round}). ` +
      'On "round done", or before other interview work, read its answers as the cinterview skill says.')
  }
  if (checkpoint && isSetupOpen(setup)) {
    lines.push('Context is over 70% full. Finish the current action, write Install-State.md now (current step, ' +
      'what is done inside it, what comes next), then tell the user in one line they can run /compact and say "continue".')
  }
  return lines.length ? lines.join('\n') : undefined
}

/** Install-State text with `last_checkpoint` set in its frontmatter (added when missing). */
export function stampCheckpoint(text: string, iso: string): string {
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text)
  if (!m) return text
  const body = /^last_checkpoint:.*$/m.test(m[1]!)
    ? m[1]!.replace(/^last_checkpoint:.*$/m, `last_checkpoint: ${iso}`)
    : `${m[1]}\nlast_checkpoint: ${iso}`
  return text.replace(m[0], `---\n${body}\n---`)
}

export function joinPath(...parts: string[]): string {
  return parts.map((p, i) => (i === 0 ? p.replace(/[\\/]+$/, '') : p.replace(/^[\\/]+|[\\/]+$/g, ''))).join('/')
}
