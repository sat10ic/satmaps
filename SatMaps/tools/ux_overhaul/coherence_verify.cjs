const {coherenceChecks} = require('./coherence_checks.cjs');
async function verifyCoherence(page, route, assert) {
  const result = await page.evaluate(coherenceChecks, route);
  for(const key of ['rankBasis','explainers','glyphMeanings','minN','weakReasons']) assert(result[key].count === 0, `${route}: ${key} coherence gate`, result[key]);
  // The top-five rule is evaluated on the actual visible rows, not inferred from a header.
  const top = await page.locator('[data-rank]').evaluateAll(els=>els.filter(e=>+e.dataset.rank<=5 && e.getClientRects().length).map(e=>({rank:+e.dataset.rank,weak:e.dataset.weak==='true',reason:e.dataset.weakReason,text:e.textContent})));
  assert(top.every(r=>!r.weak || r.reason && r.text.includes(r.reason)), `${route}: top-five weak sub-scores carry visible reasons`, top);
}
module.exports = {verifyCoherence};
