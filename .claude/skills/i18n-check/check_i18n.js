#!/usr/bin/env node
// Compares the English and Arabic text tables in the app pages. See SKILL.md.
const fs = require('fs'), path = require('path'), vm = require('vm');

const SAME_OK = new Set([]);            // keys allowed to be identical in both languages
const root = path.resolve(__dirname, '..', '..', '..');
const files = process.argv.slice(2).length ? process.argv.slice(2) : ['index.html', 'guest.html'];
let findings = 0;
const say = (f, m) => { findings++; console.log(`${f}: ${m}`); };

for (const f of files) {
  const src = fs.readFileSync(path.resolve(root, f), 'utf8');
  const start = src.indexOf('const T={');
  const close = start < 0 ? null : /\}\s*\};/.exec(src.slice(start));   // end of last language, end of table
  if (!close) { say(f, 'could not find the text table (const T={ ... };)'); continue; }
  const end = start + close.index + close[0].length - 1;
  let T;
  try { T = vm.runInNewContext('(' + src.slice(start + 'const T='.length, end) + ')'); }
  catch (e) { say(f, 'text table does not parse: ' + e.message); continue; }
  const en = T.en || {}, ar = T.ar || {};
  for (const k of Object.keys(en)) if (!(k in ar)) say(f, `"${k}" has no Arabic`);
  for (const k of Object.keys(ar)) if (!(k in en)) say(f, `"${k}" has no English`);
  for (const k of Object.keys(en)) {
    if (!(k in ar)) continue;
    const fe = typeof en[k] === 'function', fa = typeof ar[k] === 'function';
    if (fe !== fa) say(f, `"${k}" is a template in one language and plain text in the other`);
    else if (fe && en[k].length !== ar[k].length) say(f, `"${k}" takes different arguments in each language`);
    else if (!fe && typeof en[k] === 'string' && en[k] === ar[k] && /[A-Za-z]{3,}/.test(en[k]) && !SAME_OK.has(k))
      say(f, `"${k}" is the same in Arabic and English ("${en[k]}")`);
  }
  const used = new Set([...src.matchAll(/\bt\('([A-Za-z0-9_]+)'\)/g)].map(m => m[1]));
  for (const k of used) if (!(k in en)) say(f, `t('${k}') is used but not in the table`);
  console.log(`${f}: ${Object.keys(en).length} English, ${Object.keys(ar).length} Arabic entries checked`);
}
console.log(findings ? `\n${findings} finding(s)` : '\nAll good');
process.exit(findings ? 1 : 0);
