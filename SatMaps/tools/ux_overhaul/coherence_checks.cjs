// Browser-serializable checks shared by the checker and screen verifiers.
function coherenceChecks(route) {
  const visible = el => {
    if (el.closest('.hover-card,[role=tooltip],script,style,svg title')) return false;
    const closed = el.closest('details:not([open])');
    if (closed && !closed.querySelector(':scope > summary')?.contains(el)) return false;
    const cs = getComputedStyle(el);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && el.getClientRects().length > 0;
  };
  const elements = [...document.querySelectorAll('body *')].filter(visible);
  const textNodes = elements.flatMap(el => [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => ({el, text:n.textContent.trim()})));
  const windows = /today|tonight|session|day|month|year|week|since|history|historical|ago|usual|normal|per trade|risk|zone|buy point|below|above|threshold|score|percentile/i;
  const windowless = textNodes.filter(({el,text}) => /\d+(?:\.\d+)?\s*(?:up\b|rose\b|of\s+(?:every\s+)?100\b|%)/i.test(text) && !windows.test(text) && !(el.closest('svg') && /^[-+−]?\d+(?:\.\d+)?%$/.test(text)) && !el.closest('nav,.sm-masthead'));
  const headers = elements.filter(el => el.matches('[data-rank-header],.rank-header,.list-header,[role=listheader]'));
  const rankBasis = headers.filter(el => !/ranked by|sorted/i.test(el.textContent));
  const vocab = {
    tonight:['unusual buying','half size','lane','flags','ADR','R','moved big','catalyst','results due this week','watch, don’t chase','trades today','evidence','being tested','F&O ban'],
    market:['trend','nerves','breadth','foreign index bets','above 50-day','uptrend','thrust','washout','trend persistence','stocks moving together','stock spread today','unusually bearish','usual range','block','classified blocks','4% up','4% down','distribution day','follow-through day','percentile since 2016'],
    command:['unusual buying','big buyers','beats','support','one risk up','support floors','late lift','delivery','room','first supply','day-3 close','time stop','buy window','lit','quiet','other setups','clusters'],
    flow:['coiling','tight','strong','tightest zone','ultra tight','prime','edge case','RMV','tightness score','coiled together','rank','shape','pivot','distance to pivot'],
  };
  const face = textNodes.map(n=>n.text).join(' ').toLowerCase();
  const explanation = elements.filter(el=>el.matches('.coherence-explainer,[data-explains],[data-rank-header]')).map(el=>(el.innerText ?? el.textContent).toLowerCase()).join(' ');
  const has = (text,term) => new RegExp('\\b'+term.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'s?\\b','i').test(text);
  const explainers = (vocab[route] ?? []).filter(term => has(face,term) && !has(explanation,term));
  const glyphMeanings = textNodes.filter(({el,text}) => text.includes('◆') && !el.closest('.coil-edge'));
  const minN = elements.filter(el=>el.hasAttribute('data-share') && Number(el.dataset.n)<5 && (!el.textContent.includes('n too small') || el.dataset.unranked !== 'true'));
  const weakReasons = elements.filter(el => Number(el.dataset.rank)>0 && Number(el.dataset.rank)<=5 && el.dataset.weak==='true' && !el.dataset.weakReason && !/ranked by.+weak/i.test(el.textContent));
  const pack = values => ({count:values.length,items:values.map(v=>typeof v==='string'?v:{text:(v.text??v.textContent??'').slice(0,200),class:(v.el??v).getAttribute('class')})});
  return {windowless:pack(windowless),rankBasis:pack(rankBasis),explainers:pack(explainers),glyphMeanings:pack(glyphMeanings),minN:pack(minN),weakReasons:pack(weakReasons)};
}
module.exports = {coherenceChecks};
