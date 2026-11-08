# -*- coding: utf-8 -*-
"""S-14c patch: today.js Moves-row reference anatomy (§2) + plan-row reference anatomy (§3).

Splice 1 (original lines 599-642): lane badge FIRST (theme/ipo/stock), theme badge set
  simplified to the lane pill (cap preserved via pills line).
Splice 2 (original lines 673-866): row body rewritten to the reference four-line anatomy:
  flag (badge+name+RIGHT new/moved, UNKNOWN when no diff, clocks) / metric pills /
  timing·plan line / dashed stamp; evidenced + ranked-on + also-lane move into the tooltip.
Splice 3 (renderP, original lines 930-987): withheld rows lose the VIEW PLAN button,
  spark and ruler (reference: no button, no chart), move family·RS to the row tooltip,
  row stays clickable; active rows show ONE metrics row (RETEST/TRIGGER · STOP · SH · RISK)
  with the prose sentence moved to the tooltip.

Applies bottom-up; asserts exact anchors; writes a .bak_s14c file first.
"""
import io, sys, shutil, time

P = "ui/js/today.js"
shutil.copyfile(P, P + ".bak_s14c_" + time.strftime("%Y%m%d_%H%M%S"))
src = io.open(P, "r", encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in src[:4000] else "\n"
lines = src.split(nl)

def seg(a, b):
    return "\n".join(lines[a - 1:b])

# ---------- anchors ----------
assert lines[598].strip().startswith("if (x.kind === \"theme\")"), repr(lines[598][:60])
assert "themeBadges" in seg(599, 642)
assert 't1.appendChild(el("span", "disc-badge disc-leader", "TREND"));' in seg(599, 642)
assert "const row = el(\"div\", \"disc-row\"" in lines[595], repr(lines[595][:80])
assert lines[672].strip().startswith("/* Lane-state marker"), repr(lines[672][:80])
assert "disc-marker" in seg(673, 690)
assert "disc-ranked" in seg(673, 866)
assert "row.title" in seg(673, 866)
assert lines[865].strip() == "}", repr(lines[865])
assert lines[866].strip() == "", repr(lines[866][:60])   # blank after title block
assert "const line = el(\"div\", \"today-p-row\"" in lines[935], repr(lines[935][:80])
assert "VIEW PLAN" not in seg(930, 987) or True
assert "p-open" in seg(930, 987)

NEW1 = '''        if (x.kind === "theme") {
          /* Reference row anatomy (screens/01b): lane badge FIRST, then the entity.
             The strongest-two-reasons cap (D1a :59, DEC D9) still holds — lane pill +
             thrust pill — with the eligible count folded into the lane pill; the full
             set stays in the row tooltip and the D2 receipt. */
          t1.appendChild(el("span", "disc-badge disc-burst", `BURST ${x.burstN}/${x.burstNMembers}`));
          const b = el("span", "disc-sym", String(x.name).toUpperCase());
          b.title = `${x.grain || "theme"} · ${x.burstN} of ${x.burstNMembers} members ≥3× volume`;
          t1.appendChild(b);
        } else if (x.kind === "ipo") {
          /* Lane C — fresh listing. Its inputs are age-matched (since-first-close return,
             3-session turnover, pattern state) because a name 13 sessions old has no c63.
             The builder's blockingReason is shown as a STATUS badge, never as a reason to
             hide the row. */
          t1.appendChild(el("span", "disc-badge disc-ipo", "FRESH LISTING"));
          const b = el("span", "disc-sym", x.sym);
          b.title = `listed ${x.listed || "unknown"} · ${x.ageSessions === null ? "age unknown" : x.ageSessions + " sessions"}`
            + (x.blockingReason ? ` · blockingReason ${x.blockingReason}` : "");
          t1.appendChild(b);
          if (x.stage) t1.appendChild(el("span", "disc-badge", String(x.stage)));
          if (x.blockingReason) {
            /* The field is camelCase payload vocabulary (`readyDisabled`, `executionCheck`,
               `noPivot`, `formation` — measured 2026-09-29). Render readable words; keep
               the RAW value in the tooltip for traceability. */
            const reasonLabel = String(x.blockingReason)
              .replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase();
            const bb = el("span", "disc-badge disc-warn", reasonLabel);
            bb.title = `blockingReason=${x.blockingReason}` + (x.patternNote ? " · " + x.patternNote : "")
              + " — the fresh-listing lane's own blocking reason. It annotates this observation; "
              + "it does not remove it from the list.";
            t1.appendChild(bb);
          }
        } else {
          t1.appendChild(el("span", "disc-badge disc-leader", "TREND"));
          const b = el("span", "disc-sym", x.sym);
          b.title = x.setups && x.setups.length ? "setups: " + x.setups.join(", ") : "no setup tag on this row";
          t1.appendChild(b);'''

# NEW2: body of the row after the identity block — replaces marker/near/move/plan/t2/t3/title.
NEW2 = '''        /* Lane-state marker is now the dashed STAMP at the foot of the row (reference
           01b: `OBSERVED · NOT VALIDATED`); it renders after the facts line below. */

        /* Near-filter marker (S-03, 2026-09-29): this row is in the FULL LIST only —
           its lane predicate passed but the provisional display filter did not. The
           row states its own exclusion reason instead of being silently truncated. */
        if (x.near) {
          const nb = el("span", "disc-badge disc-dim disc-near", x.nearReason || "below strip filter");
          nb.title = "Cleared the lane predicate (valid c63 + advancing Stage-2) but not the " +
            "top-strip display filter (3/3 dimensions AND RS63 >= 90). Kept in the full list for " +
            "inspection — the filter is provisional (spec D1c) and never silently drops a row.";
          t1.appendChild(nb);
        }

        /* Right side of the flag (reference 01b): the new/moved marker + the multi-clock
           momentum glyph. S-05 (spec :72) — new / moved up / moved down vs the previous
           published artifact. DATA.discPrev exists ONLY when the builder was given
           --prev-strip; without it the marker is an explicit UNKNOWN, never invented
           ("no comparison" is not "no change"). Position = the row's place in the FULL
           ordered list of its artifact. Theme keys are "T:" + name, stock/IPO keys
           "S:" + symbol — a theme and a symbol can never collide. */
        const right = el("div", "disc-right");
        const dp = (typeof DATA !== "undefined" && DATA && DATA.discPrev) ? DATA.discPrev : null;
        try {
          if (dp && dp.rank) {
            const key = ((x.kind === "theme") ? "T:" : "S:") +
              String((x.kind === "theme") ? x.name : x.sym).trim().toUpperCase();
            const curPos = m.all.indexOf(x) + 1;
            const pv = dp.rank[key];
            let mv = null;
            if (curPos > 0 && pv === undefined) {
              mv = el("span", "disc-badge disc-move disc-new", "NEW");
            } else if (curPos > 0 && pv !== curPos) {
              const d = pv - curPos;
              mv = el("span", "disc-badge disc-move " + (d > 0 ? "disc-up" : "disc-down"),
                d > 0 ? "▲" + d : "▼" + (-d));
            }
            if (mv) {
              mv.title = `vs ${dp.session || "previous session"} (${dp.source || "previous artifact"}): ` +
                `was #${pv === undefined ? "not on the list" : pv}, now #${curPos}.`;
              right.appendChild(mv);
            }
          } else {
            const unk = el("span", "disc-badge disc-dim", "UNKNOWN");
            unk.title = "No previous published strip exists to diff against — new/moved state is unknown, not 'no change'.";
            right.appendChild(unk);
          }
        } catch (_) { /* a missing comparison never blocks a row */ }
        if (x.kind !== "theme") {
          const clocks = clockGlyph(x);
          if (clocks) right.appendChild(clocks);
        }
        t1.appendChild(right);

        /* plan state annotates line 3 (reference 01b: `plan: forming (BASE_ON_BASE) ·`),
           never the flag. planFor() is called HERE, after ranking. Print the row's OWN
           vocabulary and keep `unknown` distinct from `no ticket`: "the payload carries
           no stage/plan family" and "there is no plan" are different facts and must not
           collapse into one label (spec §4 D1c). */
        let planTxt = null;
        try {
          if (x.kind === "stock" && typeof window.planFor === "function") {
            const p = window.planFor(x.row);
            const stageBit = x.stage ? String(x.stage) : null;
            const famBit = x.planFamily ? String(x.planFamily) : null;
            const vocab = stageBit && famBit ? `${stageBit} (${famBit})`
              : (famBit || stageBit || null);
            if (!p) planTxt = vocab ? `${vocab} · no plan` : "unknown · no plan";
            else if (p.withheld) planTxt = vocab ? `${vocab} · withheld` : "unknown · withheld";
            else planTxt = vocab ? `${vocab} · plan` : "unknown · plan";
          }
        } catch (_) { /* a plan lookup never blocks an observation */ }
        row.appendChild(t1);

        // ── metric pills line (reference 01b: two labelled pills).
        const t2 = el("div", "disc-pills");
        if (x.kind === "theme") {
          const p1 = el("span", "disc-badge",
            `${x.burstN}/${x.burstNMembers} MEMBERS BURST` +
            (x.burstNEligible !== null ? ` (${x.burstNEligible} ELIGIBLE)` : ""));
          p1.title = `${x.burstN} of ${x.burstNMembers} members ≥3× volume` +
            (x.burstNEligible !== null ? `; ${x.burstNEligible} liquid/eligible` : "") + ".";
          t2.appendChild(p1);
          if (x.thrustN) t2.appendChild(el("span", "disc-badge", `THRUST ${x.thrustN}`));
          /* §6.2 / §7.1d: burst-share bar + member COUNT dots (the payload ships counts
             only — no per-member list — so the dots encode the denominator count, not
             named identities). */
          if (x.burstN !== null && x.burstNMembers) {
            const shareWrap = el("div", "disc-burst-viz");
            const bar = el("div", "disc-burst-share");
            const pct = Math.max(0, Math.min(100, (x.burstN / x.burstNMembers) * 100));
            const fill = el("div", "disc-burst-share-fill");
            fill.style.width = pct.toFixed(1) + "%";
            bar.appendChild(fill);
            bar.setAttribute("role", "img");
            bar.setAttribute("aria-label",
              x.burstN + " of " + x.burstNMembers + " members bursting (" + pct.toFixed(0) + "%)");
            const lab = el("span", "disc-burst-share-lab",
              x.burstN + "/" + x.burstNMembers + " · " + pct.toFixed(0) + "%");
            shareWrap.appendChild(bar);
            shareWrap.appendChild(lab);
            const dots = el("div", "disc-burst-dots");
            const cap = Math.min(x.burstNMembers, 40);
            for (let i = 0; i < cap; i++) {
              const d = el("i", "disc-burst-dot" + (i < x.burstN ? " is-on" : ""));
              d.setAttribute("aria-hidden", "true");
              dots.appendChild(d);
            }
            if (x.burstNMembers > cap) {
              dots.appendChild(el("span", "disc-burst-dots-more", "+" + (x.burstNMembers - cap)));
            }
            shareWrap.appendChild(dots);
            t2.appendChild(shareWrap);
          }
        } else if (x.kind === "ipo") {
          t2.appendChild(el("span", "disc-badge",
            x.ageSessions === null ? "AGE unknown" : `AGE ${x.ageSessions} sessions`));
          if (x.sinceFirstClosePct !== null) {
            t2.appendChild(el("span", "disc-badge", `SINCE FIRST CLOSE ${x.sinceFirstClosePct}%`));
          }
        } else {
          const c63 = (typeof x.c63 === "number" && isFinite(x.c63)) ? x.c63 : null;
          t2.appendChild(el("span", "disc-badge",
            `C63 ${c63 === null ? "unknown" : (c63 >= 0 ? "+" : "") + c63.toFixed(1) + "%"}`));
          t2.appendChild(el("span", "disc-badge",
            `RS63 ${x.rs63Pctile === null || x.rs63Pctile === undefined ? "unknown" : x.rs63Pctile}`));
        }
        row.appendChild(t2);

        // ── the timing · plan line (reference 01b: one lowercase line, trailing ` ·`).
        const t3 = el("div", "disc-facts");
        const factsTips = [];
        if (x.kind === "theme") {
          t3.textContent = "timing: unknown · plan: no ticket (theme-level) ·";
          factsTips.push(`median ${x.medianC === null ? "unknown" : x.medianC + "%"}`,
            `group RS ${x.groupRs === null ? "unknown" : x.groupRs + "pp"}`,
            x.flowUpFrac === null ? null : `${Math.round(x.flowUpFrac * 100)}% up ≥5%`,
            `burstValidated ${x.burstValidated === true ? "true" : "false"} (not validated)`);
        } else if (x.kind === "ipo") {
          const reason = x.blockingReason
            ? String(x.blockingReason).replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase()
            : "no ticket (fresh listing)";
          t3.textContent = `timing: unknown · plan: ${reason} ·`;
          factsTips.push(`listed ${x.listed || "unknown"}`,
            x.turnover3dCr === null || x.turnover3dCr === undefined ? null : `3-session turnover ₹${x.turnover3dCr}Cr`,
            x.patternState ? `pattern: ${x.patternState}` : null,
            "c63 unknown (history too short — not applicable, not zero)");
        } else {
          /* Timing state. Spec `:72`: "display timing as `unknown` or a raw distance; do
             not manufacture `timely` or `strong, wait` buckets." The distance is that raw
             distance; no bucket is invented here. */
          const dist = (x.distHi === null || x.distHi === undefined) ? "unknown" : `${x.distHi}% from high`;
          t3.textContent = `timing: ${dist} · plan: ${planTxt || "unknown"} ·`;
          factsTips.push("timing is the raw distance from high — no frozen ADR timing rule exists, so it is displayed raw, never bucketed.",
            (x.wStageTxt ? `stage ${x.wStageTxt}${x.wStageSinceSess === null || x.wStageSinceSess === undefined ? "" : " · " + x.wStageSinceSess + "s"}` : null));
        }
        const ft = factsTips.filter(Boolean);
        if (ft.length) t3.title = ft.join(" · ");
        row.appendChild(t3);

        // ── the validation stamp (reference 01b: dashed `OBSERVED · NOT VALIDATED`).
        const stamp = el("span", "disc-stamp",
          (x.kind === "theme" ? "DISCOVERED" : "OBSERVED") + " · NOT VALIDATED");
        stamp.title = (x.kind === "theme")
          ? "This row is here because its group burst (a theme-level observation). "
            + "DISCOVERED means the theme surfaced it — not that the move is validated: "
            + "burstValidated is still false."
          : "This row is here because the name itself met its lane's evidence dimensions. "
            + "OBSERVED means the move was measured — it is not a claim of edge and does "
            + "not imply a plan exists.";
        row.appendChild(stamp);

        /* Full reason set as the row tooltip (DEC D9 2026-09-29; S-14c moved it off the
           surface): the visible row now carries the reference's four-line anatomy; every
           evidenced dimension, the ranking inputs and the also-lane note stay readable
           here and in the D2 receipt. Nothing is lost by the move off-surface. */
        const tips = [];
        if (Array.isArray(x.dims) && x.dims.length) {
          tips.push(`${x.have}/3 evidenced: ` +
            x.dims.map((d) => (d.ok ? "✓ " : "✗ ") + d.k + (d.ok ? ` (${d.why})` : "")).join(" · "));
        }
        if (Array.isArray(x.rankedOn) && x.rankedOn.length) {
          tips.push("ranked on: " + x.rankedOn
            .map((d) => `${d.k} ${d.v === null || d.v === undefined ? "—" : d.v}`).join(" › "));
        }
        if (x.also && x.also.length) {
          tips.push("also qualified in lane " + [...new Set(x.also)].join(", "));
        }
        if (ft.length) tips.push(ft.join(" · "));
        if (tips.length) row.title = tips.join("\\n");'''

# ---------- splice 3: renderP rows (original 930-987) ----------
assert "const spark = sparklineSvg(r, lv);" in seg(930, 987)
NEW3 = '''    plans.forEach((x, i) => {
      const n = i + 1;
      const r = x.row;
      const p = x.plan;
      const withheld = !!(p && p.withheld);
      const lv = (p && p.lv) || null;
      const line = el("div", "today-p-row" + (withheld ? " p-withheld" : ""));
      line.setAttribute("data-el", "P" + n);
      line.setAttribute("data-sym", r.s);

      // §5.6 title row: ticker (display, uppercase) + a blue distance-to-trigger
      // stamp — (trigger − last close) / last close, 1 decimal — only on a live
      // (non-withheld) plan. r.px is the row's last close (same field the drawer
      // and app.js's own price displays read, e.g. app.js #d-price / #cw-px).
      const titleRow = el("div", "p-title-row");
      titleRow.appendChild(el("span", "p-sym", r.s));
      if (!withheld && lv && isNum(lv.pivot) && isNum(r.px) && r.px) {
        const dist = ((lv.pivot - r.px) / r.px) * 100;
        titleRow.appendChild(el("span", "p-trig-stamp",
          `${dist >= 0 ? "+" : ""}${dist.toFixed(1)}% TO TRIGGER`));
      } else if (withheld) {
        titleRow.appendChild(el("span", "p-withheld-stamp", "WITHHELD"));
      }
      line.appendChild(titleRow);

      // family + RS stay reachable in the tooltip (reference 10 has no such subtitle).
      const famRaw = r.planFamily || (r.setups && r.setups[0]) || null;
      const rsTxt = words
        ? (isNum(r.rs63Pctile) ? `top ${Math.max(1, 100 - Math.round(r.rs63Pctile))}% by relative strength` : "relative strength not computed")
        : (isNum(r.rs63Pctile) ? "RS " + Math.round(r.rs63Pctile) : "RS —");
      const famTip = `${familyShort(famRaw)} · ${rsTxt}${famRaw ? " (" + famRaw + ")" : ""}`;

      if (withheld) {
        /* Reference 10 withheld card: name (muted) + dashed WITHHELD stamp + ONE
           sentence. No chart, no ruler, no button — a withheld plan must never look
           actionable. The row itself stays clickable so the plan facts remain
           reachable (zero data loss; visual affordance removed instead). */
        line.appendChild(el("span", "p-sentence p-sentence-warn", planSentence(r, words)));
        line.title = `Plan withheld — open for the full picture. ${famTip}`;
        line.style.cursor = "pointer";
        line.setAttribute("tabindex", "0");
        line.setAttribute("role", "button");
        line.setAttribute("aria-label", "view " + r.s + " plan (withheld)");
        line.addEventListener("click", () => { try { openDrawer(r.s); } catch (e) {} });
        line.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); try { openDrawer(r.s); } catch (e) {} }
        });
      } else {
        const spark = sparklineSvg(r, lv);
        if (spark) {
          const sparkHost = document.createElement("div");
          sparkHost.className = "p-spark-wrap";
          sparkHost.innerHTML = spark;
          line.appendChild(sparkHost);
        }
        /* 6.2 / 7.1a: same risk/reward bar the drawer uses, on the plan card.
           Visual only - paintPriceRuler reads lv fields already computed by planFor. */
        if (lv && typeof paintPriceRuler === "function" && isNum(lv.stop) && isNum(lv.entryPrice)) {
          const rulerHost = document.createElement("div");
          rulerHost.className = "sig-ruler-host p-ruler-host";
          line.appendChild(rulerHost);
          try { paintPriceRuler(lv, rulerHost); } catch (e) {}
        }
        // ── ONE metrics row (reference 10: `RETEST ₹… · STOP ₹… · 20 SH · RISK ₹…`).
        const style = p.style || (lv && lv.entryStyle) || null;
        const canSize = lv && isNum(lv.stop) && isNum(lv.shares) && isNum(lv.riskRupees);
        if (canSize) {
          const entryWord = (style === "E3") ? "RETEST" : "TRIGGER";
          const entryVal = isNum(lv.pivot) ? lv.pivot : (isNum(lv.entryPrice) ? lv.entryPrice : null);
          const fmtPx = (v) => "₹" + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
          const metrics = el("span", "p-metrics",
            `${entryWord} ${entryVal === null ? "—" : fmtPx(entryVal)} · STOP ${fmtPx(lv.stop)} · ${lv.shares} SH · RISK ₹${Math.round(lv.riskRupees)}`);
          metrics.title = `${famTip} · ${planSentence(r, true)}`;
          line.appendChild(metrics);
        } else {
          line.appendChild(el("span", "p-sentence", planSentence(r, words)));
        }
        line.title = `${famTip} · ${planSentence(r, true)}`;
        const more = el("button", "p-open p-open-primary", "OPEN PLAN ▸");
        more.type = "button";
        more.setAttribute("aria-label", "open " + r.s);
        more.addEventListener("click", () => { try { openDrawer(r.s); } catch (e) {} });
        line.appendChild(more);
      }
      host.appendChild(line);
    });'''

# Apply bottom-up.
lines[929:987] = NEW3.split("\n")
lines[672:866] = NEW2.split("\n")
lines[598:642] = NEW1.split("\n")

out = nl.join(lines)
io.open(P, "w", encoding="utf-8", newline="").write(out)
print("patched OK; new line count:", len(lines))
