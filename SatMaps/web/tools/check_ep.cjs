// EP count check: node web/tools/check_ep.cjs (exit 0 = consistent)
const fs = require('fs'), path = require('path'); const D = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'public', 'data', 'ep.json'), 'utf8'));
const R = D.recent, C = D.counts, bad = [];
const cnt = (k) => R.reduce((o, e) => ((o[e[k]] = (o[e[k]] || 0) + 1), o), {});
if (R.length !== C.recent) bad.push('recent count');
for (const [k, key] of [['recentStates', 'state'], ['recentTypes', 'type']]) { const a = cnt(key); for (const s in a) if (a[s] !== C[k][s]) bad.push(k + ' ' + s); }
if (R.filter((e) => e.actionable).length !== C.actionable) bad.push('actionable');
for (const e of R) { if (e.state === 'Broken' && e.actionable) bad.push('broken but actionable ' + e.s); if (e.cl < 0.55 && e.shape === 'Gap') bad.push('weak close ' + e.s); if (e.rvol < 2.5) bad.push('low volume ' + e.s);
  if (!fs.existsSync(path.join(__dirname, '..', 'public', 'data', 'ep_series', e.s + '.json'))) bad.push('no series ' + e.s); }
const mat = C.matured20; if (!(C.brokenShare20 >= 0 && C.brokenShare20 <= 100 && mat > 0)) bad.push('broken share');
console.log(JSON.stringify({ session: D.session, events: C.events, recent: C.recent, types: C.recentTypes, states: C.recentStates, brokenShare20: C.brokenShare20, matured20: mat, actionable: C.actionable, delayed: C.delayed, bad }, null, 1));
process.exit(bad.length ? 1 : 0);
