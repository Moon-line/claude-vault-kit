// node --test plugins/vault-kit/tests/classic.node-test.mjs
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'

import { context, frontmatter, stamp } from '../hooks/classic.mjs'

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), '..', 'hooks', 'classic.mjs')
const INSTALL = '---\nsetup_step: 3\nsetup_total: 8\nsetup_status: running\nsetup_label: Vault\n---\n# Install State\n'

function fakeHome() {
  const home = mkdtempSync(join(tmpdir(), 'vk-home-'))
  const vault = join(home, 'Vault')
  mkdirSync(join(vault, '00-System'), { recursive: true })
  mkdirSync(join(home, '.claude'))
  writeFileSync(join(vault, '00-System', 'Install-State.md'), INSTALL)
  writeFileSync(join(home, '.claude', 'vault-kit.json'), JSON.stringify({ vault_root: vault }))
  return { home, vault }
}

function run(home, mode, extra = {}) {
  return spawnSync(process.execPath, [SCRIPT, mode], {
    env: { ...process.env, HOME: home, USERPROFILE: home, VAULT_KIT_MODULE: '', ...extra }, encoding: 'utf8',
  })
}

test('context names the open step and the resume command', () => {
  const { text } = context({}, INSTALL, '', new Date(2026, 10, 25), false)
  assert.match(text, /step 3 of 8 \(Vault\)/)
  assert.match(text, /\/kit-setup resume/)
})

test('job scan reminder on its day, feedback the day after', () => {
  assert.equal(context({ jobscan_day: 'fri' }, '', '', new Date(2026, 10, 27), false).reminder, 'Job scan due today: /cJobScan')
  assert.equal(context({ jobscan_day: 'fri' }, '', '', new Date(2026, 10, 27), true).reminder, undefined)
  assert.match(context({ jobscan_day: 'fri' }, '', '', new Date(2026, 10, 28), false).reminder, /feedback/)
})

test('stamp adds then replaces last_checkpoint', () => {
  const twice = stamp(stamp(INSTALL, 'a'), 'b')
  assert.equal(frontmatter(twice).last_checkpoint, 'b')
  assert.equal(twice.match(/last_checkpoint/g).length, 1)
})

test('session-start prints SessionStart additionalContext', () => {
  const { home } = fakeHome()
  const out = JSON.parse(run(home, 'session-start').stdout)
  assert.equal(out.hookSpecificOutput.hookEventName, 'SessionStart')
  assert.match(out.hookSpecificOutput.additionalContext, /unfinished/)
})

test('silent when the module runs', () => {
  const { home } = fakeHome()
  assert.equal(run(home, 'session-start', { VAULT_KIT_MODULE: '1' }).stdout, '')
})

test('silent with no kit config', () => {
  const home = mkdtempSync(join(tmpdir(), 'vk-empty-'))
  const r = run(home, 'session-start')
  assert.equal(r.status, 0)
  assert.equal(r.stdout, '')
})

test('pre-compact stamps the open setup', () => {
  const { home, vault } = fakeHome()
  run(home, 'pre-compact')
  assert.ok(frontmatter(readFileSync(join(vault, '00-System', 'Install-State.md'), 'utf8')).last_checkpoint)
})
