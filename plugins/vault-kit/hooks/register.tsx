// claude-vault-kit hooks: setup progress (status line + band), resume and checkpoint prompts, job-scan reminders,
// and a checkpoint stamp before compaction. Reads ~/.claude/vault-kit.json and the vault's state notes; writes only
// `last_checkpoint` in Install-State.md.
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { VaultKitBand } from '../types'
import {
  bandText, isoDate, isSetupOpen, jobscanNudge, joinPath, parseInterview, parseSetup, resumeSection,
  stampCheckpoint, statusText,
} from './state'
import type { Interview, KitConfig, Setup } from './state'

const band = atom({ plugin: 'vault-kit', key: 'band' } as const, null as VaultKitBand | null)
const CHECKPOINT_AT = 70

type Kit = {
  cfg?: KitConfig
  setup?: Setup
  iv?: Interview
  checkpointDue: boolean
  checkpointShown: boolean
  lastStatus?: string
}
// Module state: starts over on each reload, which re-reads the files anyway.
const kit: Kit = { checkpointDue: false, checkpointShown: false }

async function readText($: EngineInterface, path: string): Promise<string | undefined> {
  try {
    return (await $.fs.exists(path)) ? await $.fs.read(path) : undefined
  } catch {
    return undefined
  }
}

async function refresh($: EngineInterface): Promise<void> {
  const h = (await $.env.get('HOME')) ?? (await $.env.get('USERPROFILE'))
  const raw = h ? await readText($, joinPath(h, '.claude', 'vault-kit.json')) : undefined
  try {
    kit.cfg = raw ? (JSON.parse(raw) as KitConfig) : undefined
  } catch {
    kit.cfg = undefined
  }
  const vault = kit.cfg?.vault_root
  kit.setup = vault ? parseSetup(await readText($, joinPath(vault, '00-System', 'Install-State.md'))) : undefined
  kit.iv = vault ? parseInterview(await readText($, joinPath(vault, '00-System', 'Interview-State.md'))) : undefined

  let ctx: number | undefined
  let usd: number | undefined
  try {
    const u = await $.session.usage()
    ctx = u.context.percent
    usd = u.cost?.usd
  } catch {
    // usage unavailable on this host: show the rest
  }
  if (isSetupOpen(kit.setup) && (ctx ?? 0) >= CHECKPOINT_AT && !kit.checkpointShown) {
    kit.checkpointShown = true
    kit.checkpointDue = true
    $.ui.toast(`Context ${Math.round(ctx ?? 0)}% full: setup will checkpoint, then you can /compact and say "continue"`)
  }

  const text = statusText(kit.setup, kit.iv, ctx, usd)
  if (text !== kit.lastStatus) {
    kit.lastStatus = text
    $.ui.status(text)
  }
  const b = bandText(kit.setup, kit.iv)
  await update($, band, () => (b ? { text: b } : null))
}

async function nudge($: EngineInterface): Promise<void> {
  const cfg = kit.cfg
  if (!cfg?.jobscan_day) return
  const now = new Date(await $.clock.now())
  const runFile = cfg.work_root ? joinPath(cfg.work_root, 'jobscan', 'runs', isoDate(now), 'candidates.json') : ''
  let scanned = false
  try {
    scanned = runFile ? await $.fs.exists(runFile) : false
  } catch {
    scanned = false
  }
  const n = jobscanNudge(cfg.jobscan_day, now, scanned)
  if (n && !(await $.store.get(n.key))) {
    await $.store.set(n.key, true)
    $.ui.toast(n.text)
  }
}

async function stamp($: EngineInterface): Promise<void> {
  const vault = kit.cfg?.vault_root
  if (!vault || !isSetupOpen(kit.setup)) return
  const path = joinPath(vault, '00-System', 'Install-State.md')
  const text = await readText($, path)
  if (!text) return
  try {
    await $.fs.write(path, stampCheckpoint(text, new Date(await $.clock.now()).toISOString()))
  } catch {
    // vault offline: compaction goes on
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    // Tells the classic fallback hooks (classic.mjs) to stay silent: this module covers them.
    await $.env.set('VAULT_KIT_MODULE', '1')
    const result = await next(e)
    await refresh($)
    await nudge($)
    return result
  })

  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    await refresh($)
    return result
  })

  on('prompt.compose', async ($, e, next) => {
    const res = await next(e)
    const text = resumeSection(kit.setup, kit.iv, kit.checkpointDue)
    kit.checkpointDue = false
    return text ? { ...res, sections: [...res.sections, { id: 'vault-kit-state', text, scope: 'session' as const }] } : res
  })

  // Never blocks compaction: a failed stamp still lets it run.
  on('classic.PreCompact', async ($, e, next) => {
    await stamp($)
    return next(e)
  }).catch(($, e, next) => next(e))

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const b = await read($, band)
    if (!b || e.props.hasSurvey) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    return (
      <Box>
        <Text dimColor>{b.text}</Text>
      </Box>
    )
  })
}
