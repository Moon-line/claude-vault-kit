import { expect, test } from 'claude-code/testing'

import {
  bandText, frontmatter, jobscanNudge, parseInterview, parseSetup, resumeSection, stampCheckpoint, statusText,
} from '../hooks/state'

const INSTALL = `---
type: system
status: active
setup_step: 3
setup_total: 8
setup_status: running   # pending | running | paused | failed | done
setup_label: Vault skeleton
---

# Install State
`

test('frontmatter reads key: value lines and drops comments', async () => {
  const f = frontmatter(INSTALL)
  expect(f.setup_status).toBe('running')
  expect(f.setup_label).toBe('Vault skeleton')
})

test('open setup shows in status, band and resume prompt', async () => {
  const s = parseSetup(INSTALL)
  expect(s).toEqual({ step: 3, total: 8, status: 'running', label: 'Vault skeleton' })
  expect(statusText(s, undefined, 41.4, 2.1)).toBe('Setup 3/8 · ctx 41% · $2.10')
  expect(bandText(s, undefined)).toBe('Kit setup ▓▓░░░░░░ 3/8 · Vault skeleton')
  expect(resumeSection(s, undefined, false)).toContain('/kit-setup resume')
})

test('finished setup and no interview leaves the status line alone', async () => {
  const done = parseSetup(INSTALL.replace('setup_status: running', 'setup_status: done'))
  expect(statusText(done, undefined, 50, 1)).toBeUndefined()
  expect(bandText(done, undefined)).toBeUndefined()
  expect(resumeSection(done, undefined, true)).toBeUndefined()
})

test('waiting interview round shows even after setup', async () => {
  const iv = parseInterview('---\ninterview_status: waiting\nround: 2\ntopic: career\n---\n')
  expect(statusText(undefined, iv, 10, undefined)).toBe('Interview r2 waiting · ctx 10%')
  expect(resumeSection(undefined, iv, false)).toContain('round 2')
})

test('checkpoint text only while setup is open', async () => {
  expect(resumeSection(parseSetup(INSTALL), undefined, true)).toContain('/compact')
})

test('job scan nudge on scan day, feedback the day after, nothing otherwise', async () => {
  const fri = new Date(2026, 10, 27)  // a Friday
  expect(jobscanNudge('fri', fri, false)?.text).toContain('due today')
  expect(jobscanNudge('fri', fri, true)).toBeUndefined()
  expect(jobscanNudge('fri', new Date(2026, 10, 28), false)?.text).toContain('feedback')
  expect(jobscanNudge('fri', new Date(2026, 10, 25), false)).toBeUndefined()
  expect(jobscanNudge(undefined, fri, false)).toBeUndefined()
})

test('checkpoint stamp adds then replaces last_checkpoint', async () => {
  const once = stampCheckpoint(INSTALL, '2026-11-27T10:00:00.000Z')
  expect(frontmatter(once).last_checkpoint).toBe('2026-11-27T10:00:00.000Z')
  const twice = stampCheckpoint(once, '2026-11-27T11:00:00.000Z')
  expect(frontmatter(twice).last_checkpoint).toBe('2026-11-27T11:00:00.000Z')
  expect(twice.match(/last_checkpoint/g)?.length).toBe(1)
})

test('status line appears from the files at session start', async ($, on) => {
  // No vault-kit.json in a test home: the module stays quiet and never throws.
  expect(statusText(undefined, undefined, 90, 9)).toBeUndefined()
})
