// Count Obsidian graph orphans: .md files with no resolved link in or out.
// Usage: node orphans.mjs <vaultRoot> [extraIgnorePrefix ...]
import fs from 'fs'; import path from 'path';
const root = process.argv[2];
const extra = process.argv.slice(3);
let userIgnore = [];
try { userIgnore = JSON.parse(fs.readFileSync(path.join(root, '.obsidian/app.json'))).userIgnoreFilters || []; }
catch { /* no Obsidian config yet: ignore nothing extra */ }
const ignore = userIgnore.concat(extra);
const files = [];
(function walk(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) {
  const p = path.join(d, e.name); const rel = path.relative(root, p).split(path.sep).join('/');
  if (e.name.startsWith('.')) continue;
  if (ignore.some(f => rel.startsWith(f.replace(/\/$/, '')))) continue;
  if (e.isDirectory()) walk(p); else if (e.name.endsWith('.md')) files.push(rel);
}})(root);
const byBase = {}; for (const f of files) (byBase[path.posix.basename(f, '.md').toLowerCase()] ||= []).push(f);
const set = new Set(files); const linked = new Set();
for (const f of files) {
  const t = fs.readFileSync(path.join(root, f), 'utf8');
  const targets = [];
  for (const m of t.matchAll(/\[\[([^\]|#]+)/g)) targets.push(m[1].trim());
  for (const m of t.matchAll(/\]\(([^)#\s]+\.md)\)/g)) targets.push(decodeURIComponent(m[1]));
  for (let x of targets) {
    let hit = null; x = x.replace(/\\+$/, '').split(String.fromCharCode(92)).join('/');
    const withExt = x.endsWith('.md') ? x : x + '.md';
    const rel = path.posix.normalize(path.posix.join(path.posix.dirname(f), withExt));
    if (set.has(withExt)) hit = withExt; else if (set.has(rel)) hit = rel;
    else { const b = byBase[path.posix.basename(x, '.md').toLowerCase()]; if (b) hit = b[0]; }
    if (hit && hit !== f) { linked.add(hit); linked.add(f); }
  }
}
const orphans = files.filter(f => !linked.has(f));
console.log('md files:', files.length, 'orphans:', orphans.length);
const groups = {}; for (const o of orphans) { const g = o.split('/').slice(0, 3).join('/'); groups[g] = (groups[g] || 0) + 1; }
console.log(groups);
if (process.env.LIST) console.log(orphans.join('\n'));
