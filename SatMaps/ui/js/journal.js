/* ui/js/journal.js — Step 6: positions, the trade journal.
 *
 * Desk V2 §3 M-block and Step 6 of the handoff. Positions are a REAL feature, not
 * a stub: log an entry, mark it closed, and the journal persists to localStorage so
 * a rebuild of the artifact does not silently discard a position.
 *
 * Rules that are not negotiable here:
 *   - An open position NEVER shows a green number. That is a P/L the tool cannot
 *     know, and the spec forbids inventing one (Desk V2: never show a value the
 *     tool has not measured). P/L appears only on a CLOSED position, where the
 *     entry and exit prices were both real.
 *   - Nothing animates. A position is a fact, not a stream.
 *   - `null` renders as an em dash with a stated reason, never as 0.
 */
"use strict";
(function () {
  const KEY = "satmaps_journal_v1";
  const isNum = (v) => typeof v === "number" && isFinite(v);
  const el = (tag, cls, txt) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined && txt !== null) e.textContent = String(txt);
    return e;
  };
  const rupee = (v) => (isNum(v) ? "₹" + v.toFixed(2) : "—");

  function load() {
    try {
      const raw = localStorage.getItem(KEY);
      if (!raw) {
        if (typeof DATA !== "undefined" && DATA.journal && Array.isArray(DATA.journal.open) && DATA.journal.open.length) {
          return DATA.journal;
        }
        return { open: [], closed: [] };
      }
      const j = JSON.parse(raw);
      if (!j || !Array.isArray(j.open) || !Array.isArray(j.closed)) return { open: [], closed: [] };
      return j;
    } catch (e) { return { open: [], closed: [] }; }
  }
  function save(j) {
    try { localStorage.setItem(KEY, JSON.stringify(j)); } catch (e) {}
  }

  function openPositions() { return load().open; }

  /* ── log a position from a plan row (called by the drawer and the P rows) ── */
  function logPosition(sym, entry, stop, shares, note) {
    const j = load();
    if (j.open.some((p) => p.sym === sym)) return { ok: false, why: `${sym} is already logged as open` };
    j.open.push({
      sym: String(sym || "—"),
      entry: isNum(entry) ? entry : null,
      stop: isNum(stop) ? stop : null,
      shares: isNum(shares) ? shares : null,
      note: note || "",
      opened: new Date().toISOString().slice(0, 10),
      // lastClose is deliberately null until a real price is fed in. It is never
      // back-filled with the session close, because the entry was not at the close.
      lastClose: null,
    });
    save(j);
    return { ok: true, why: "" };
  }

  /* ── close a position: only NOW can a P/L be shown, and only from real prices ── */
  function closePosition(sym, exit) {
    const j = load();
    const i = j.open.findIndex((p) => p.sym === sym);
    if (i < 0) return { ok: false, why: `${sym} is not logged as open` };
    if (!isNum(exit)) return { ok: false, why: "no exit price supplied — a closed position needs both prices" };
    const p = j.open.splice(i, 1)[0];
    const pl = (isNum(p.entry) && p.entry > 0) ? (exit - p.entry) * (isNum(p.shares) ? p.shares : 0) : null;
    // R = (exit - entry) / (entry - stop), which is only a RISK MULTIPLE when the
    // stop is BELOW the entry. When the stop is at or above the entry the denominator
    // is negative and the ratio INVERTS: a probe that logged entry 227.88 with stop
    // 232.65 and exit 240.00 reported a real +₹121.20 profit as -2.54R (measured
    // 2026-09-26). Such a position is not a long with a stop - it is an inverted or
    // short setup - so no R is published and the reason is returned instead of a
    // confident, wrong number.
    const risk = (isNum(p.entry) && isNum(p.stop)) ? (p.entry - p.stop) : null;
    const rMult = (isNum(exit) && isNum(risk) && risk > 0) ? (exit - p.entry) / risk : null;
    const rWhy = rMult === null
      ? (isNum(risk) ? `stop ${p.stop} is not below entry ${p.entry}, so there is no risk multiple to report`
                      : "no stop was logged, so there is no risk multiple to report")
      : null;
    j.closed.push(Object.assign({}, p, { exit, closed: new Date().toISOString().slice(0, 10), pl, rMult, rWhy }));
    save(j);
    return { ok: true, why: "", pl, rMult, rWhy };
  }

  /* ── the M-block, mounted inside TODAY ──────────────────────────────────── */
  function mount(host) {
    if (!host) return;
    const j = load();
    const box = el("div", "today-m-block");
    const open = j.open;

    if (!open.length && !j.closed.length) {
      const empty = el("div", "today-m-empty muted",
        "No positions. Open a plan and press Log to start a trade journal.");
      empty.setAttribute("data-el", "M1");
      box.appendChild(empty);
      host.appendChild(box);
      return;
    }

    for (const p of open) {
      const n = open.indexOf(p) + 2;   // M1 is the empty state
      const row = el("div", "today-m-row");
      row.setAttribute("data-el", "M" + n);
      row.appendChild(el("span", "m-sym", p.sym));
      // NO P/L on an open position — see the header note. The stop is the fact
      // the trader can act on, and it is shown with its own window.
      const noteText = p.nextAction || `${p.shares === null ? "size not set" : p.shares + " sh"} · stop ${rupee(p.stop)}`;
      row.appendChild(el("span", "m-note", noteText));
      const close = el("button", "p-open", "Close");
      close.type = "button";
      close.addEventListener("click", () => {
        const raw = window.prompt("exit price for " + p.sym, "");
        const v = parseFloat(raw);
        if (!raw) return;
        const res = closePosition(p.sym, v);
        if (!res.ok) { window.alert(res.why); return; }
        if (typeof window.renderToday === "function") window.renderToday(document.getElementById("today"));
      });
      row.appendChild(close);
      box.appendChild(row);
    }

    if (j.closed.length) {
      const t = el("div", "today-m-closed");
      t.appendChild(el("b", null, "Closed"));
      for (const p of j.closed.slice(-5)) {
        const r = el("div", "today-m-row closed");
        r.appendChild(el("span", "m-sym", p.sym));
        const bits = [`${rupee(p.entry)} → ${rupee(p.exit)}`];
        if (isNum(p.pl)) bits.push(`₹${Math.round(p.pl).toLocaleString("en-IN")}`);
        // An R is shown ONLY when the stop was below the entry. Otherwise the
        // reason is shown - never a confident, sign-flipped multiple.
        if (isNum(p.rMult)) bits.push(`${p.rMult >= 0 ? "+" : ""}${p.rMult.toFixed(2)}R`);
        else if (p.rWhy) bits.push(`no R: ${p.rWhy}`);
        r.appendChild(el("span", "m-note", bits.join(" · ")));
        box.appendChild(r);
      }
    }
    host.appendChild(box);
  }

  window.SATMAPS_JOURNAL = { openPositions, logPosition, closePosition, mount, load };
})();
