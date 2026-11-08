// IPO counts check: ipo.json is internally consistent and every listing has a price series.
const fs = require('fs'), path = require('path'); const P = path.join(__dirname, '..', 'public', 'data');
const D = JSON.parse(fs.readFileSync(path.join(P, 'ipo.json'), 'utf8')); const I = D.items; const bad = [];
const tally = (k, L) => L.reduce((a, x) => { a[x[k]] = (a[x[k]] || 0) + 1; return a; }, {});
const eq = (a, b, what) => { if (JSON.stringify(a) !== JSON.stringify(b)) bad.push(`${what}: ${JSON.stringify(a)} != ${JSON.stringify(b)}`); };
eq(I.length, D.counts.listings, 'listings');
const K = tally('kind', I); for (const k in D.counts.kinds) eq(K[k], D.counts.kinds[k], 'kind ' + k);
const real = I.filter((x) => x.kind === 'ipo'); const S = tally('shape', real); for (const k in D.counts.shapes) eq(S[k], D.counts.shapes[k], 'shape ' + k);
const V = tally('v', I); for (const k in D.counts.verdicts) eq(V[k], D.counts.verdicts[k], 'verdict ' + k);
for (const x of I) { if (!fs.existsSync(path.join(P, 'ipo_series', x.s + '.json'))) bad.push('no series ' + x.s);
  if (x.kind !== 'ipo' && x.v !== '—') bad.push('non-IPO with verdict ' + x.s);
  if (x.shape === 'Bottom carving' && x.v === 'EDGE') bad.push('bottom carving EDGE ' + x.s);
  if (x.v === 'EDGE' && !(x.liq && (x.bo || (x.dist >= 0 && x.dist <= D.rules.nearPct)))) bad.push('EDGE rule broken ' + x.s);
  if (x.checks.length !== 5) bad.push('checks ' + x.s); }
const cb = JSON.parse(fs.readFileSync(path.join(P, 'ipo_casebook.json'), 'utf8')); eq(cb.cases.length, 33, 'casebook cases');
console.log(JSON.stringify({ session: D.session, listings: I.length, kinds: K, real: real.length, sme: real.filter((x) => x.sme).length, shapes: S, verdicts: tally('v', real), tooFast: real.filter((x) => x.fast).length, bad }, null, 1));
process.exit(bad.length ? 1 : 0);