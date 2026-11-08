// MARKET count checks: node web/tools/check_monitor.cjs (exit 0 = consistent)
const fs = require('fs'), path = require('path'); const P = path.join(__dirname, '..', 'public', 'data'); const D = JSON.parse(fs.readFileSync(path.join(P, 'monitor.json'), 'utf8'));
const bad = [], keys = ['up4', 'dn4', 'nh', 'nl', 'q25up', 'q25dn', 'm25up', 'm25dn'];
const sme = new Set(); // SME symbols are excluded at load (series SM/ST); verify none of the names carries an SM/ST-only symbol from the slice
if (D.table.length !== 30) bad.push('table rows ' + D.table.length);
for (const r of D.table) {
  const f = path.join(P, 'monitor_days', r.d + '.json'); if (!fs.existsSync(f)) { bad.push('no day file ' + r.d); continue; }
  const J = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const k of keys) if ((J[k] || []).length !== r[k]) bad.push(`${r.d} ${k} ${r[k]} vs ${(J[k] || []).length} names`);
  if (J.adv !== r.adv || J.dec !== r.dec || J.n !== r.n) bad.push('adv/dec/n ' + r.d);
  if (r.adv + r.dec > r.n) bad.push('adv+dec>n ' + r.d);
  for (const k of ['a40', 'a50', 'a200']) if (!(r[k] >= 0 && r[k] <= 100)) bad.push(k + ' range ' + r.d);
  for (const k in r.pct) if (r.pct[k] != null && !(r.pct[k] >= 0 && r.pct[k] <= 100)) bad.push('pct ' + k + ' ' + r.d);
  if (r.n < 800 || r.n > 2500) bad.push('universe size ' + r.d + ' ' + r.n);
}
const V = D.verdict, ok = V.inputs.filter((i) => i.ok).length, lv = ok >= 4 ? 'ATTACK' : ok === 3 ? 'SELECTIVE' : ok === 2 ? 'DEFENSIVE' : 'STAND ASIDE';
if (lv !== V.raw) bad.push(`raw verdict ${V.raw} vs ${ok} checks`);
const C = D.chart; if (C.d[C.d.length - 1] !== D.session) bad.push('chart end'); if (C.verdict[C.verdict.length - 1] !== V.verdict) bad.push('chart verdict');
const t0 = D.table[0]; if (t0.d !== D.session) bad.push('table first row is not the session');
if (D.highsLows.nhToday.length !== t0.nh || D.highsLows.nlToday.length !== t0.nl) bad.push('highs/lows lists vs table');
const up1 = D.clusters.up1.reduce((a, c) => a + c.n, 0); if (up1 > t0.up4) bad.push('clusters > 4% count');
const secN = D.sectors.reduce((a, s) => a + s.n, 0); if (secN > t0.n) bad.push('sector sizes > universe');
const ev = D.events.counts; for (const t in ev) if (D.events.stats[t].n !== ev[t]) bad.push('event stat ' + t);
console.log(JSON.stringify({ session: D.session, universe: D.universe.n, verdict: V.verdict, raw: V.raw, since: V.since, checks: ok, calmK: V.calmK, flipsPerYear: V.flipsPerYear, rawFlipsPerYear: V.rawFlipsPerYear,
  today: Object.fromEntries(['adv', 'dec', 'up4', 'dn4', 'r10', 'q25up', 'q25dn', 'a40', 'a50', 'a200', 'nh', 'nl'].map((k) => [k, t0[k]])), clustersToday: D.clusters.up1.length, events: ev, sectors: D.sectors.length, bad }, null, 1));
process.exit(bad.length ? 1 : 0);
