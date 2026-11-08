#!/usr/bin/env python3
# Rewrite the two stale checks in tools/pa_probe.cjs (S-receipts task, 2026-09-23).
# @S@ marker = the two-backslash-s token the probe's in-page template literals need.
import io, sys

P = r"C:\Users\satta\Downloads\koreanguy\SatMaps\tools\pa_probe.cjs"
src = io.open(P, encoding="utf8").read()
lines = src.split("\n")

# ── anchors ──────────────────────────────────────────────────────────────────
a2, b2 = 200 - 1, 239 - 1   # section 2 (1-based 200..239)
a10, b10 = 459 - 1, 488 - 1 # section 10 (1-based 459..488)
assert lines[a2].strip().startswith("// ---- 2"), repr(lines[a2])
assert "five_numbers_exact_3_rows" in lines[b2], repr(lines[b2])
assert lines[a10].strip().startswith("// ---- 10"), repr(lines[a10])
assert "passed_target_consistent_drawer_card_copy" in lines[b10], repr(lines[b10])

S = chr(92) + chr(92) + "s"   # the file's `\\s`

new2 = r'''  // ---- 2 · the A4 sentences vs computeLevels (five numbers, 3 rows) -------
  // POST-LADDER CONTRACT (2026-09-23): the sentence publishes the un-crossed re-arm
  // level once the close has crossed the trigger (P3-85), the ladder's target source
  // word and the passed / thin-overhead tails (P3-61/P3-84). The probe no longer
  // re-implements that format — that is exactly how 422 rows "mismatched" a stale
  // hardcoded string. Every number is built from computeLevels (the ONE reader) with
  // the product's own formatters and asserted PRESENT in the rendered sentence:
  // numbers exact, wording free. The state words (buy / re-arm / crossed / passed /
  // thin overhead) are asserted for what the row's own plan state is, and the
  // published buy level is cross-checked against the close (never at or below it).
  const sent = await page.evaluate(`(() => {
    const out = { ready: 0, withSentence: 0, mismatches: [], samples: [], numbers_checked: 0, states: {}, buy_le_violations: [] };
    const api = window.SatMapsPartA;
    const px = api.px, ru = api.rupees;
    const settings = { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
    const rows = [].slice.call(document.querySelectorAll('.pa-bucket-ready .cand-row'));
    out.ready = rows.length;
    rows.forEach((el) => {
      const sym = el.dataset.sym;
      const row = allActiveRows().find((r) => r.s === sym);
      const lv = computeLevels(row, settings);
      const sentEl = el.querySelector('.cr-sentence');
      if (!sentEl) return;
      out.withSentence += 1;
      const txt = sentEl.innerText.replace(/@S@+/g,' ').trim();
      // the five numbers, each from computeLevels — never from the rendered text
      const buy = (typeof planBuyLevel === 'function') ? planBuyLevel(row, lv) : null;
      const crossed = !!(buy && buy.crossed);
      const tState = (typeof planTargetState === 'function') ? planTargetState(lv) : { state: 'live', rr: lv.rr };
      const src = (typeof planTargetSourceWord === 'function') ? planTargetSourceWord(lv) : null;
      const target = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target) : null;
      const rrTxt = (tState.state === 'live' && tState.rr !== null && isFinite(tState.rr)) ? Number(tState.rr).toFixed(1) : '—';
      const frag = {
        entry: crossed ? (buy.kind === 're-arm' ? '₹' + px(buy.level) : null) : '₹' + px(lv.pivot),
        stop: '₹' + px(lv.stop),
        shares: lv.shares + ' sh',
        risk: '₹' + ru(lv.riskRupees),
        target: tState.state === 'passed' ? 'target already passed; R:R unavailable'
          : target === null ? (lv.targetFlag === 'no-overhead' ? 'no overhead level found above the entry' : 'no target (no prior high or base range)')
          : (lv.rrShortfall === true ? 'target ₹' + px(target) + (src ? ' (' + src + ')' : '') + ' (thin overhead: best target only ' + rrTxt + 'R)'
            : 'target ₹' + px(target) + (src ? ' (' + src + ')' : '') + ' (' + rrTxt + 'R)'),
      };
      const missing = [];
      if (frag.entry !== null) { if (txt.indexOf(frag.entry) === -1) missing.push('entry ' + frag.entry); }
      else if (!/crossed/.test(txt) || /Buy above|Re-arms above/.test(txt)) missing.push('the crossed state (no un-crossed level above the close)');
      if (txt.indexOf(frag.stop) === -1) missing.push('stop ' + frag.stop);
      if (txt.indexOf(frag.shares) === -1) missing.push('shares ' + frag.shares);
      if (txt.indexOf(frag.risk) === -1) missing.push('risk ' + frag.risk);
      if (txt.indexOf(frag.target) === -1) missing.push('target ' + frag.target);
      // P3-85 cross-check: a published buy level at or below the close is a defect
      if (frag.entry !== null && typeof lv.px === 'number' && isFinite(lv.px)
        && parseFloat(String(frag.entry).replace(/[^0-9.]/g, '')) <= lv.px) {
        out.buy_le_violations.push({ sym: sym, level: frag.entry, close: lv.px });
      }
      const kind = crossed ? (buy.kind === 're-arm' ? 'crossed-rearm' : 'crossed-none') : (tState.state === 'passed' ? 'passed' : (tState.state || 'live'));
      out.states[kind] = (out.states[kind] || 0) + 1;
      out.numbers_checked += 5;
      if (missing.length) out.mismatches.push({ sym: sym, missing: missing, text: txt });
      if (out.samples.length < 3) out.samples.push({ sym: sym, kind: kind, text: txt,
        want: { entry: frag.entry, stop: frag.stop, shares: frag.shares, risk: frag.risk, target: frag.target },
        lv: { px: lv.px, pivot: lv.pivot, stop: lv.stop, shares: lv.shares, riskRupees: lv.riskRupees, target: lv.target, rr: lv.rr, entryBasis: (lv.entryBasis === undefined ? null : lv.entryBasis) } });
    });
    return out;
  })()`);
  report.sentences = sent;
  check("ready_rows_with_sentence_100pct", sent.ready > 0 && sent.withSentence === sent.ready, { ready: sent.ready, withSentence: sent.withSentence });
  check("five_numbers_exact_3_rows", sent.mismatches.length === 0 && sent.samples.length === 3 && sent.buy_le_violations.length === 0,
    { mismatches: sent.mismatches.length, samples: sent.samples.length, numbers_checked: sent.numbers_checked, states: sent.states,
      buy_le_violations: sent.buy_le_violations.slice(0, 3), first_mismatch: sent.mismatches[0] || null });'''

new10 = r'''  // ---- 10 · the target state across the drawer / the FZ card / the copied plan
  // POST-LADDER CONTRACT (2026-09-23): the ladder replaced BLUESTONE's stale passed
  // target with a REAL one (₹1090.06, ADR projection, R:R 1.2), so this check no
  // longer asserts a passed target on tonight's row. It asserts the SAME target
  // state across the drawer, the FZ card's TARGET row and the copied plan for
  // whatever state the row actually has — live: the source word + R:R read
  // identically everywhere; passed: the label identically everywhere — and keeps a
  // SYNTHETIC passed-row fixture (target = 0.97 × the close) through the same three
  // renderers, so the passed branch stays covered on a night with no passed rows.
  // Per-surface values are reported in the check detail.
  const tgt = await page.evaluate(`(() => {
    const api = window.SatMapsFZ;
    const partA = window.SatMapsPartA;
    const sym = 'BLUESTONE';
    const LABEL = 'target already passed; R:R unavailable';
    const settings = { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
    const cardTargetOf = (host, s) => {
      const card = host.querySelector('#fz-zone .fz-card[data-sym="' + s + '"]') || host.querySelector('.fz-card[data-sym="' + s + '"]');
      if (!card) return null;
      const rowsEls = [].slice.call(card.querySelectorAll('.fz-plan .fz-row'));
      for (let i = 0; i < rowsEls.length; i++) {
        const lab = rowsEls[i].querySelector('.fz-lab');
        if (lab && String(lab.textContent || '').trim() === 'TARGET') {
          const v = rowsEls[i].querySelector('.fz-val');
          return v ? String(v.textContent || '').replace(/@S@+/g, ' ').trim() : null;
        }
      }
      return null;
    };
    const copyTargetOf = (entry) => {
      const txt = api.fzCopyPlanText(entry, { regime: STATE.regime });
      const m = /^TARGET@S@+(.+)$/m.exec(txt);
      return m ? m[1].trim() : null;
    };
    const row = allActiveRows().find((r) => r.s === sym);
    if (!row) return { found: false };
    const lv = computeLevels(row, settings);
    const st = planTargetState(lv);
    const src = (typeof planTargetSourceWord === 'function') ? planTargetSourceWord(lv) : null;
    const cohort = row.fz ? row.fz.cohort : 'Delayed EP';
    const rrTxt = (st.rr !== null && st.rr !== undefined && isFinite(st.rr)) ? Number(st.rr).toFixed(1) : null;
    const tgtTxt = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target).toFixed(2) : null;
    // tonight's row: the SAME state reading on all three surfaces
    let drawerTxt = null, drawerGated = null;
    try {
      if (typeof openDrawer === 'function') openDrawer(sym);
      const t = document.getElementById('tp-target');
      drawerTxt = t ? String(t.textContent || '').replace(/@S@+/g, ' ').trim() : null;
      try { const g = evaluateStockGates(row); drawerGated = !!(g && g.enabled && !g.passed); } catch (e) { drawerGated = null; }
    } catch (e) { drawerTxt = 'ERR ' + (e && e.message); }
    const cardTxt = cardTargetOf(document, sym);
    const copyTxt = copyTargetOf({ row: row, cohort: cohort, lv: lv, rank: 2 });
    const okOf = (t) => {
      if (t === null || t === undefined) return false;
      if (st.state === 'passed') return t.indexOf(LABEL) >= 0 && !/R:R [0-9]/.test(t);
      if (st.state === 'live') {
        const rrOk = rrTxt === null ? true : (t.indexOf('R:R ' + rrTxt) >= 0 || t.indexOf('(' + rrTxt + 'R)') >= 0);
        const valOk = tgtTxt === null ? true : t.indexOf('₹' + tgtTxt) >= 0;
        return rrOk && valOk;
      }
      if (st.state === 'none') return /no structural target|no target — none published/.test(t);
      if (st.state === 'unknown') return tgtTxt === null || t.indexOf('₹' + tgtTxt) >= 0;
      return false;
    };
    const drawerOk = drawerGated ? /target waits for the gate/.test(String(drawerTxt)) : okOf(drawerTxt);
    const cardOk = okOf(cardTxt);
    const copyOk = okOf(copyTxt);
    // the source word, where the product prints it (the row's own A4 sentence)
    const sentEl = document.querySelector('.cand-row[data-sym="' + sym + '"] .cr-sentence');
    const sentTxt = sentEl ? (sentEl.innerText || '').replace(/@S@+/g, ' ').trim() : null;
    const srcOk = (st.state !== 'live' || !src || sentTxt === null) ? true
      : (sentTxt.indexOf(src) >= 0 && sentTxt.indexOf('target ₹' + partA.px(lv.target)) >= 0);
    // the SYNTHETIC passed-row fixture (target = 0.97 × the close) through the same
    // three renderers; the row is swapped in and restored
    const fixture = (function () {
      const out = { ok: false, target: null, close: null, state: null, drawer: null, card: null, copy: null };
      try {
        const arr = allActiveRows();
        const base = arr.find((r) => r.s === sym);
        if (!base) { out.why = 'no row'; return out; }
        if (typeof base.px !== 'number' || !isFinite(base.px)) { out.why = 'no close to scale'; return out; }
        const hostArr = (typeof DATA !== 'undefined' && DATA.rows && DATA.rows.indexOf(base) >= 0) ? DATA.rows : arr;
        const idx = hostArr.indexOf(base);
        const orig = hostArr[idx];
        const fx = JSON.parse(JSON.stringify(orig));
        fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
        hostArr[idx] = fx;
        try {
          const lvFx = computeLevels(fx, settings);
          const stFx = planTargetState(lvFx);
          out.state = stFx.state; out.target = fx.planTarget; out.close = fx.px;
          if (typeof openDrawer === 'function') openDrawer(sym);
          const t = document.getElementById('tp-target');
          out.drawer = t ? String(t.textContent || '').replace(/@S@+/g, ' ').trim() : null;
          const holder = document.createElement('div');
          holder.innerHTML = api.fzCardHtml({ row: fx, cohort: cohort, lv: lvFx, rank: 2 }, { regime: STATE.regime });
          out.card = cardTargetOf(holder, sym);
          out.copy = copyTargetOf({ row: fx, cohort: cohort, lv: lvFx, rank: 2 });
          out.ok = stFx.state === 'passed'
            && out.drawer !== null && out.drawer.indexOf(LABEL) >= 0
            && out.card !== null && out.card.indexOf(LABEL) >= 0
            && out.copy !== null && out.copy.indexOf(LABEL) >= 0;
        } finally {
          hostArr[idx] = orig;
        }
      } catch (e) { out.why = String(e && e.message || e); }
      return out;
    })();
    // restore the drawer to the real row (the capture section closes it anyway)
    try { if (typeof openDrawer === 'function') openDrawer(sym); } catch (e) {}
    return { found: true, state: st.state, target: lv.target, close: lv.px, rr: st.rr, source_word: src, entry: lv.entryPrice,
      riskPerShare: lv.riskPerShare, targetLine: planTargetLine(lv),
      drawer: drawerTxt, card: cardTxt, copy: copyTxt, drawer_gated: drawerGated, sentence: sentTxt,
      drawer_ok: drawerOk, card_ok: cardOk, copy_ok: copyOk, src_ok: srcOk, fixture: fixture };
  })()`);
  report.target_surfaces = tgt;
  check("passed_target_consistent_drawer_card_copy",
    !!tgt.found && tgt.drawer_ok && tgt.card_ok && tgt.copy_ok && tgt.src_ok && !!(tgt.fixture && tgt.fixture.ok),
    { state: tgt.state, target: tgt.target, close: tgt.close, rr: tgt.rr, source_word: tgt.source_word,
      drawer: tgt.drawer, card: tgt.card, copy: tgt.copy, gated: tgt.drawer_gated, sentence: tgt.sentence,
      surfaces_ok: { drawer: tgt.drawer_ok, card: tgt.card_ok, copy: tgt.copy_ok, source_word: tgt.src_ok },
      fixture: tgt.fixture });'''

new2 = new2.replace("@S@", S)
new10 = new10.replace("@S@", S)

# section 10 first (higher indices), then section 2
out_lines = lines[:a10] + new10.split("\n") + lines[b10 + 1:]
out_lines = out_lines[:a2] + new2.split("\n") + out_lines[b2 + 1:]
new_src = "\n".join(out_lines)

# ── the stdout summary line: report.passed_target -> report.target_surfaces ──
old_tail = 'passed_target: report.passed_target && { entry: report.passed_target.entry, riskPerShare: report.passed_target.riskPerShare, state: report.passed_target.targetState },'
new_tail = ('target_surfaces: report.target_surfaces && { state: report.target_surfaces.state, target: report.target_surfaces.target, '
            'rr: report.target_surfaces.rr, drawer: report.target_surfaces.drawer, card: report.target_surfaces.card, '
            'copy: report.target_surfaces.copy, fixture_ok: !!(report.target_surfaces.fixture && report.target_surfaces.fixture.ok) },')
assert old_tail in new_src, "stdout tail anchor not found"
new_src = new_src.replace(old_tail, new_tail)

io.open(P, "w", encoding="utf8", newline="\n").write(new_src)
print("written", P, len(new_src), "bytes")
print("checks present:", new_src.count("five_numbers_exact_3_rows"), new_src.count("passed_target_consistent_drawer_card_copy"))
print("S token occurrences (file text):", new_src.count(S))
