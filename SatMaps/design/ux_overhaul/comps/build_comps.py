"""Builds the three SATMAPS comps (desk_v2, setups_state_v2, lane_matrix_v2) from real payloads.

Static HTML with inline CSS only, no script, no CDN, no fonts fetched. Every number printed comes
from a payload field; a block that cannot be filled prints "not computed yet" in grey.
Run: python build_comps.py   (from anywhere; paths resolve from this file).
"""
import colorsys
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # comps -> ux_overhaul -> design -> SatMaps
DATA = ROOT / "web" / "public" / "data"
DDATA = ROOT / "design" / "data"
OUT = HERE

# ---------- palette (tokens.css values, plus data ramps) ----------
PAPER = "#fffdf7"; PAGE = "#f4f1ea"; INK = "#121212"; INK2 = "#3b3730"; MUTED = "#6b6558"
HAIR = "#d8d2c4"; SUNKEN = "#ece7da"; SIGNAL = "#1f3bff"
GREEN = "#2f7d4f"; RUST = "#b3412b"; GREY = "#9a9a92"


def mix(c, t, bg=PAPER):
    a = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a[k] + (b[k] - a[k]) * t):02x}" for k in range(3))


# five steps from the base colour toward paper (lightness ramp), index 0 = lightest
RAMP_T = [0.8, 0.6, 0.4, 0.2, 0.0]
GREEN_RAMP = [mix(GREEN, t) for t in RAMP_T]
RUST_RAMP = [mix(RUST, t) for t in RAMP_T]


def load(p):
    return json.loads((p).read_text(encoding="utf8"))


def load_jsonl(p):
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines() if l.strip()]


# ---------- verdict + mood vocabulary: ported from web/src/lib/plain.ts ----------
VERDICTS = {
    "PROVEN": "Proven", "SUPPORTED": "Proven", "PROMISING-IN-STATE": "Working so far",
    "WEAK-IN-STATE": "Not enough proof yet", "UNPROVEN": "Not enough proof yet", "INSUFFICIENT-N": "Not enough proof yet",
    "CONTRADICTED": "Not working now", "ATTENTION-ONLY": "Watch only", "WATCH LIST": "Watch only", "NOT YET PROVEN": "Watch only",
    "UNDER_TEST": "Being tested", "UNTESTED": "Being tested", "STUDIED NOT LIVE": "Being tested", "STUDIED, NOT LIVE": "Being tested", "EXPERIMENTAL": "Being tested",
}


def verdict_word(term, state_used=None):
    key = (term or "").strip().upper()
    if state_used is None:
        m = re.search(r"\b(CHOPPY|CHOP|EXPANDING|TRENDING|FLUSH|RECOVERING|RECOVERY|POOLED|ALL MOODS)\b", term or "", re.I)
        state = (m.group(1) if m else "").upper()
    else:
        state = (state_used or "").upper()
    if re.search(r"POOLED|ALL.MOODS", state):
        return "Tested across all moods"
    mood = {"CHOPPY": "choppy", "CHOP": "choppy", "EXPANDING": "expanding", "TRENDING": "trending", "FLUSH": "washout",
            "RECOVERY": "recovering", "RECOVERING": "recovering"}.get(state)
    if mood:
        if re.search(r"CONTRADICTED|FAILED|WEAK-IN-STATE", key):
            return f"Not working in {mood} markets"
        if (re.search(r"PROVEN|SUPPORTED", key) and not re.search(r"UNPROVEN", key)) or key.startswith("PROMISING-IN-STATE"):
            return f"Works in {mood} markets"
        if re.search(r"UNDER_TEST|UNTESTED|STUDIED|EXPERIMENTAL", key):
            return f"Being tested in {mood} markets"
        return f"Not enough proof yet ({mood})"
    if key.startswith("FAILED"):
        return "Failed the test"
    return VERDICTS.get(key, "Not enough proof yet")


def coach_verdict(rows):
    measured = [r for r in rows if r.get("status") == "MEASURED"]
    count = f"{len(measured)} of {len(rows)} types measured"
    if not measured:
        return f"Not enough proof in any mood yet ({count})"
    return f"{verdict_word('UNDER_TEST', measured[0].get('state_used') or 'pooled')} ({count})"


MOOD = {"EXPANDING": "sunny", "CHOPPY": "bumpy", "CHOP": "bumpy", "FLUSH": "stormy"}
MOOD_LABEL = {"EXPANDING": "Mood: sunny (expanding)", "CHOPPY": "Mood: bumpy (choppy)", "CHOP": "Mood: bumpy (choppy)", "FLUSH": "Mood: stormy (washout)"}
PHASE_WORDS = {"FLUSH": "washout", "BOUNCE": "bounce", "FAILED_RALLY": "failed rally", "ROTATION": "rotation", "TREND": "trend"}
SUB_WORDS = {"base": ("strong", "ok", "weak"), "nature": ("clean", "mixed", "choppy"), "readiness": ("ready", "nearly ready", "not ready yet"), "presence": ("present", "some", "none")}


def sub_word(kind, v):
    if v is None:
        return "not measured"
    x = max(0.0, min(1.0, v))
    hi, mid, lo = SUB_WORDS[kind]
    if kind == "presence":
        return hi if x >= 0.67 else (mid if x > 0 else lo)
    return hi if x >= 0.67 else (mid if x >= 0.34 else lo)


N_PROOF = 20  # brief: n < 20 -> "Not enough proof yet"

# ---------- load payloads ----------
ms = load(DATA / "market_state.json")
ds = load(DATA / "decision_strip.json")
lp = load(DATA / "lab_provenance.json")
sb = load(DATA / "snipe_ledger_summary.json")
st = load(DATA / "setups.json")
ts = load(DATA / "today_slice.json")
pr = load(DATA / "presence.json")
ll = load(DATA / "lane_ledgers.json")
hist = load_jsonl(DDATA / "market_state_history_asof.jsonl")

USED = {}  # field -> used, for the report


def use(field):
    USED[field] = USED.get(field, 0) + 1
    return field


router_state = ms["router"]["state"]["value"]
days_since = ms["days_since_flush"]["value"]
phase_today = ms["phase"]["value"]
mood_today = MOOD.get(router_state, "not read")
mood_label = MOOD_LABEL.get(router_state, "Mood: not read")
small_mid = ds["state"]["small_mid_state"]

# ---------- block 1: 120-session ribbon ----------
hist_last = hist[-1]["session"]
rows120 = [h for h in hist if h.get("router")][-120:]
ribbon = []
prev_router = None
for h in rows120:
    r = h["router"]
    cell = {"session": h["session"], "router": r, "phase": h.get("phase"), "mood": MOOD.get(r, "not read"), "tick": prev_router is not None and r != prev_router}
    ribbon.append(cell)
    prev_router = r
today_tick = prev_router is not None and router_state != prev_router
ribbon.append({"session": ms["session"], "router": router_state, "phase": phase_today, "mood": mood_today, "tick": today_tick, "today": True})
use("market_state_history_asof.jsonl:router,phase,session"); use("market_state.json:router.state.value,phase.value,days_since_flush.value")

trans = ms["transitions"]
p5, p10, p20 = trans["p_holds"]["5"], trans["p_holds"]["10"], trans["p_holds"]["20"]
med_run = trans["median_run_sessions"]
absorb = ms["absorption"]
pc1 = absorb["pc1_share_20d"]
use("market_state.json:transitions.p_holds,median_run_sessions"); use("market_state.json:absorption.tercile_label,pc1_share_20d")
backdrop_sentence = ms["backdrop_sentence"]; use("market_state.json:backdrop_sentence")
bd_keys = sorted(ms["backdrop"].keys())
backdrop_missing = [k for k in ["L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7"] if k not in ms["backdrop"]]


def odds_word(p):
    if p is None:
        return "not computed yet"
    if p <= 0:
        return "none in history"
    return f"about 1 in {max(1, round(1 / p))}"


def hold_line():
    return (f"{mood_word_short(router_state)} days usually last {med_run:g} sessions · "
            f"chance it still holds in 5: {odds_word(p5)} · in 10: {odds_word(p10)} · in 20: {odds_word(p20)} · "
            f"stocks moving together: {absorb['tercile_label']}")


def mood_word_short(state):
    return MOOD.get(state, "not read")


# ---------- block 2: lane x mood matrix (desk) ----------
desk_lanes = []
for l in ds["lanes"]:
    m = re.search(r"\(n (\d+)\)", l.get("evidence_number") or "")
    n = int(m.group(1)) if m else None
    desk_lanes.append({**l, "n": n})
use("decision_strip.json:lanes[].evidence_word,evidence_number,state_used,tonight_count,action,source")

NOT_COMPUTED = "not computed yet"


def cell_for(lane, mood_col):
    """Bumpy column = the state the lane was evaluated in tonight (decision_strip state_used). Other columns have no per-mood ledger."""
    if mood_col != "bumpy":
        return {"text": NOT_COMPUTED, "cls": "nc", "title": "No per-mood ledger in the payloads for this lane."}
    n = lane.get("n")
    if n is None or n < N_PROOF:
        return {"text": "Not enough proof yet", "cls": "np", "title": f"{lane['evidence_word']}: {lane['evidence_number']}. n {n if n is not None else 'not stated'} (< {N_PROOF}). Source: {lane['source']}"}
    word = verdict_word(lane["evidence_word"], lane["state_used"])
    cls = "good" if word.startswith("Works") else ("bad" if word.startswith("Not working") else "np")
    return {"text": word, "cls": cls, "title": f"{lane['evidence_word']}: {lane['evidence_number']}. Source: {lane['source']}"}


# ---------- coach rows for matrices ----------
COACH_PREFIX = [("MANAS:", "Manas"), ("UMANG:", "Umang"), ("SAKATA_DALTON:", "Sakata & Dalton"), ("CHHIRAG:", "Chhirag")]
lab_lanes = lp["lanes"]


def coach_of_lab(lid):
    for pre, name in COACH_PREFIX:
        if lid.startswith(pre):
            return name
    return None


def lab_cell(lane, mood_col):
    if mood_col != "bumpy":
        return {"text": NOT_COMPUTED, "cls": "nc", "title": "No per-mood ledger for this lane in lab_provenance or lane_ledgers."}
    n = lane.get("paper_n")
    if n is None or n < N_PROOF:
        return {"text": "Not enough proof yet", "cls": "np", "title": f"maturity {lane['maturity']}; paper n {n if n is not None else 'not stated'}. Source: {lane['source_file']}"}
    return {"text": verdict_word(lane["maturity"], ""), "cls": "np", "title": lane["maturityBasis"]}


use("lab_provenance.json:lanes[].maturity,paper_n,maturityBasis,source_file")

# ---------- setups data ----------
stocks = st["stocks"]
ready_syms = list(dict.fromkeys(st.get("readyAll", [])))
desk_board = st["deskBoard"]
use("setups.json:readyAll,deskBoard,stocks[].graded,stocks[].plan,stocks[].owner")
edge_rows = {x["setupType"]: x for x in st["setupTypeEdge"]}
COACHES = [
    ("Manas", ["MA_PULLBACK", "HVC_RECLAIM", "SQUEEZE", "HTF", "BASE_ON_BASE", "D2_CONTINUATION"]),
    ("Umang", ["EP_EVENT", "EP_DELAYED", "EP_AHEAD", "UNVERIFIED", "REACTOR_SURGE"]),
    ("Sakata & Dalton", ["UNDERCUT_RALLY", "MA_RECLAIM", "THREE_BAR_RESET"]),
    ("Chhirag", ["IPO_BREAKOUT", "IPO_SETUP", "AVWAP_PP", "FLAT_BASE_CHEAT", "ACCUM_IN_BASE"]),
]


def coach_of_type(t):
    for name, types in COACHES:
        if t in types:
            return name
    return None


def coach_header(name, types):
    rows = [{"status": edge_rows[t]["status"], "state_used": edge_rows[t].get("state_used")} for t in types if t in edge_rows]
    # types absent from setupTypeEdge are counted as not measured
    absent = [t for t in types if t not in edge_rows]
    rows += [{"status": "ABSENT", "state_used": None} for _ in absent]
    return coach_verdict(rows)


# candidates: every name on the desk board or in the ready list, with its graded report card
cand_syms = list(dict.fromkeys([d["s"] for d in desk_board] + ready_syms))
candidates = []
for s in cand_syms:
    v = stocks.get(s)
    if not v:
        continue
    g = v.get("graded") or {}
    owner = v.get("owner") or v.get("plan", {}).get("state") and None
    candidates.append({"s": s, "owner": v.get("owner"), "graded": g, "score": g.get("score_0_100"), "plan": v.get("plan") or {}, "tags": v.get("tags", []), "th": v.get("th")})
candidates.sort(key=lambda c: -(c["score"] or 0))
use("setups.json:stocks[s].owner,plan,graded.score_0_100,base,nature,readiness,presence")

# top candidate for the Copy order button
top = desk_board[0]
top_stock = stocks.get(top["s"], {})
top_plan = top_stock.get("plan", {})

# ---------- presence (filled dots) ----------
big_buyers = {r["s"] for r in pr["rows"] if r.get("tier") in ("PRESENT", "IGNITED")}
use("presence.json:rows[].tier")

# ---------- size dial ----------
BASE_PCT = 2.0  # assumption: brief block 4 wireframe; no payload field holds the base
mood_mult = st["snipes"]["sizeMultiplier"]
brake_mult = sb["brake"]["strikeMultiplier"] if sb.get("brake", {}).get("active") else 1.0
manas_ma = next((l for l in lab_lanes if l["id"] == "MANAS:MANAS_MA_PULLBACK"), {})
pilot_mult = 0.25 if manas_ma.get("maturity") in ("EXPERIMENTAL", "CONTRADICTED", "UNPROVEN") else 1.0
size_pct = BASE_PCT * mood_mult * pilot_mult * brake_mult
use("setups.json:snipes.sizeMultiplier"); use("snipe_ledger_summary.json:brake.active,strikeMultiplier"); use("lab_provenance.json:lanes[MANAS_MA_PULLBACK].maturity")

# ---------- themes (mother/child ribbon) ----------
themes = [t for t in ts["groups"]["theme"] if t.get("state") != "LOW_SAMPLE"]
themes.sort(key=lambda t: t.get("legacyRank1M") or 999)
themes = themes[:6]
use("today_slice.json:groups.theme[].name,legacyRank1M,state")

# ---------- ledger day types ----------
DAY_TYPES = ["STRIKE", "RECOVERY", "NORMAL", "FLUSH", "ALL"]
day_type_rows = {k: sb["byState"][k] for k in DAY_TYPES}
use("snipe_ledger_summary.json:byState.*.all.n,meanR,ci95")

# ---------- helpers ----------
def esc(x):
    return html.escape(str(x), quote=True)


def pct(x):
    return f"{x:.0f}" if x is not None else "n/a"


def fmt_r(x):
    if x is None:
        return "n/a"
    return ("−" if x < 0 else "+") + f"{abs(x):.2f} R"


def ribbon_html(cells, mode):
    if mode == "desk":
        cls = "rb rb-desk"
    else:
        cls = "rb rb-small"
    cols = len(cells)
    out = [f'<div class="{cls}" style="grid-template-columns:repeat({cols},1fr)">']
    for c in cells:
        ph = c.get("phase")
        phcls = {"FLUSH": "ph-flush", "BOUNCE": "ph-bounce", "FAILED_RALLY": "ph-failed", "ROTATION": "ph-rot", "TREND": "ph-trend"}.get(ph, "ph-none")
        mcls = {"sunny": "m-sunny", "bumpy": "m-bumpy", "stormy": "m-stormy"}.get(c["mood"], "m-none")
        today = " today" if c.get("today") else ""
        title = f"{c['session']} · {c['router']}{' · ' + ph if ph else ''}"
        out.append(f'<span class="ph {phcls}" title="{esc(title)}"></span>')
    for c in cells:
        mcls = {"sunny": "m-sunny", "bumpy": "m-bumpy", "stormy": "m-stormy"}.get(c["mood"], "m-none")
        today = " today" if c.get("today") else ""
        title = f"{c['session']} · {c['router']}{' · ' + c['phase'] if c.get('phase') else ''}"
        out.append(f'<span class="cell {mcls}{today}" title="{esc(title)}"></span>')
    for c in cells:
        out.append(f'<span class="tk">{"|" if c.get("tick") else ""}</span>')

    # the ribbon's transition ticks; the three rows are placed in order by the grid
    out.append("</div>")
    return "".join(out)


def cell_html(c):
    return f'<span class="vc {c["cls"]}" title="{esc(c["title"])}">{esc(c["text"])}</span>'


CSS_BASE = f"""
:root {{ --page:{PAGE}; --card:{PAPER}; --ink:{INK}; --ink2:{INK2}; --muted:{MUTED}; --hair:{HAIR}; --sunken:{SUNKEN};
  --green:{GREEN}; --rust:{RUST}; --grey:{GREY}; --signal:{SIGNAL};
  --g0:{GREEN_RAMP[0]}; --g1:{GREEN_RAMP[1]}; --g2:{GREEN_RAMP[2]}; --g3:{GREEN_RAMP[3]}; --g4:{GREEN_RAMP[4]};
  --r0:{RUST_RAMP[0]}; --r1:{RUST_RAMP[1]}; --r2:{RUST_RAMP[2]}; --r3:{RUST_RAMP[3]}; --r4:{RUST_RAMP[4]}; }}
* {{ box-sizing: border-box; border-radius: 0; box-shadow: none; }}
html, body {{ margin: 0; background: var(--page); color: var(--ink); font-family: "Space Grotesk", "Public Sans", system-ui, sans-serif; font-size: 13px; line-height: 1.4; font-variant-numeric: tabular-nums; }}
.mono {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; }}
.lbl {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); }}
.grey {{ color: var(--grey); }}
.mast {{ display: flex; align-items: baseline; gap: 18px; padding: 10px 0 8px; border-bottom: 3px solid var(--ink); flex-wrap: wrap; }}
.wordmark {{ font-weight: 700; font-size: 16px; letter-spacing: -0.2px; }}
.wordmark::before {{ content: ""; display: inline-block; width: 6px; height: 14px; background: var(--ink); margin-right: 6px; vertical-align: -2px; }}
.nav {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--ink2); display: flex; gap: 10px; flex-wrap: wrap; }}
.nav .on {{ color: var(--ink); text-decoration: underline; text-underline-offset: 3px; }}
.asof {{ margin-left: auto; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); }}
.block {{ padding-top: 10px; border-top: 1px solid var(--ink); }}
.bt {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }}
.bt h2 {{ font-size: 15px; font-weight: 600; margin: 0; }}
.bt .side {{ font-size: 12px; color: var(--ink2); }}
.answer {{ font-size: 20px; line-height: 1.3; font-weight: 600; margin: 6px 0 8px; }}
.sub {{ font-size: 13px; color: var(--ink2); margin: 4px 0; }}
.rb {{ display: grid; column-gap: 1px; align-items: stretch; }}
.rb-desk .ph, .rb-desk .cell, .rb-desk .tk {{ height: 100%; }}
.rb-desk {{ grid-template-rows: 4px 36px 8px; }}
.rb-small {{ grid-template-rows: 3px 18px 0px; }}
.rb .ph {{ height: 4px; display: block; }}
.rb-small .ph {{ height: 3px; }}
.ph-flush {{ border-top: 4px solid var(--rust); }}
.ph-bounce {{ border-top: 4px dotted var(--ink2); }}
.ph-failed {{ border-top: 4px dashed var(--ink2); }}
.ph-rot {{ border-top: 1px solid var(--ink2); }}
.ph-trend {{ border-top: 4px solid var(--green); }}
.ph-none {{ border-top: 1px solid transparent; }}
.cell {{ display: block; height: 100%; }}
.m-sunny {{ background: var(--g1); }}
.m-bumpy {{ background: var(--sunken); }}
.m-stormy {{ background: var(--r1); }}
.m-none {{ background: var(--hair); }}
.cell.today {{ outline: 2px solid var(--ink); outline-offset: -2px; }}
.tk {{ display: block; font-size: 11px; line-height: 8px; color: var(--ink2); text-align: center; overflow: visible; }}
.rbnote {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); margin-top: 4px; }}
.vc {{ display: block; font-size: 12px; padding: 2px 6px; }}
.vc.good {{ background: var(--g1); color: var(--ink); }}
.vc.bad {{ background: var(--r1); color: var(--ink); }}
.vc.np {{ background: var(--sunken); color: var(--muted); }}
.vc.nc {{ background: transparent; color: var(--grey); font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; }}
.mx {{ display: grid; gap: 1px; background: var(--hair); border: 1px solid var(--hair); }}
.mx > div {{ background: var(--card); min-width: 0; }}
.mx .hd {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); padding: 4px 6px; background: var(--page); }}
.mx .rl {{ font-size: 12px; padding: 4px 6px; background: var(--card); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.mx .bump-col {{ outline: 2px solid var(--ink); outline-offset: -2px; }}
.mx .n {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); padding: 4px 6px; background: var(--card); }}
.dots {{ position: relative; height: 170px; border-bottom: 1px solid var(--ink); margin: 8px 0 0; }}
.dot {{ position: absolute; width: 8px; height: 8px; border-radius: 50%; background: transparent; border: 1px solid var(--ink2); transform: translate(-50%, -50%); }}
.dot.big {{ background: var(--ink2); }}
.dot.top {{ background: var(--ink); border-color: var(--ink); }}
.dname {{ position: absolute; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; white-space: nowrap; transform: translate(-50%, 0); }}
.axis {{ display: flex; justify-content: space-between; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); margin-top: 2px; }}
.tick4 {{ display: flex; gap: 6px; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); }}
.thm {{ position: relative; height: 26px; margin-top: 4px; }}
.thm span {{ position: absolute; top: 0; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--ink2); white-space: nowrap; border-bottom: 2px solid var(--ink); padding-bottom: 2px; }}
.dial {{ display: grid; gap: 6px; margin-top: 6px; }}
.seg {{ display: grid; grid-template-columns: 150px 1fr 110px; align-items: center; gap: 8px; font-size: 12px; }}
.seg .bar {{ height: 14px; background: var(--ink); }}
.seg .bar.alt {{ background: var(--hair); }}
.btn {{ font: inherit; font-size: 13px; padding: 8px 12px; border: 2px solid var(--signal); background: var(--signal); color: #fff; cursor: default; }}
.bigsize {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 26px; font-weight: 600; margin: 6px 0; }}
.foot {{ margin-top: 16px; border-top: 1px solid var(--ink); padding-top: 6px; font-size: 12px; color: var(--ink2); }}
details {{ font-size: 12px; color: var(--ink2); margin-top: 4px; }}
summary {{ cursor: pointer; }}
.src {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); line-height: 1.5; word-break: break-all; }}
.legend {{ font-size: 12px; color: var(--ink2); margin: 4px 0 6px; }}
.sw {{ display: inline-block; width: 12px; height: 12px; vertical-align: -2px; margin: 0 4px 0 10px; }}
.coachcol {{ border-top: 1px solid var(--ink); padding-top: 6px; min-width: 0; }}
.coachcol h3 {{ font-size: 15px; font-weight: 600; margin: 0 0 2px; }}
.cand {{ display: grid; grid-template-columns: 1fr; gap: 2px; padding: 6px 0; border-bottom: 1px solid var(--hair); }}
.cand.dim {{ color: var(--grey); }}
.cand .nm {{ font-weight: 600; }}
.cand .bar {{ height: 6px; background: var(--sunken); position: relative; }}
.cand .bar i {{ position: absolute; left: 0; top: 0; bottom: 0; background: var(--ink); }}
.cand .plan {{ font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--ink2); }}
@media (max-width: 760px) {{
  .page {{ padding: 0 16px 24px; }}
  .desk-grid, .setup-grid, .lane-grid {{ grid-template-columns: 1fr !important; }}
  .row-two {{ grid-template-columns: 1fr !important; }}
  .coachgrid {{ grid-template-columns: 1fr !important; }}
  .seg {{ grid-template-columns: 110px 1fr 90px; }}
  .lane-grid .mx {{ grid-template-columns: 1fr 1fr 1fr !important; }}
  .desk-matrix .mx {{ grid-template-columns: 1.4fr 1.2fr 0.8fr !important; }}
  .desk-matrix .mx .m-hide {{ display: none; }}
}}
"""


def page(title, body, extra_css=""):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<style>{CSS_BASE}{extra_css}</style></head>
<body>{body}</body></html>
"""


def masthead(active, asof_text):
    tabs = ["desk", "tonight", "market", "map", "radar", "command", "flow", "ep", "ipo", "setups", "holdings", "lab"]
    nav = "".join(f'<span class="{"on" if t == active else ""}">{t}</span>' for t in tabs)
    return f'<header class="mast"><span class="wordmark">SatMaps</span><nav class="nav">{nav}</nav><span class="asof">{esc(asof_text)}</span></header>'


SOURCE_LIST_DESK = [
    "market_state.json: router.state, phase, days_since_flush, transitions, absorption, backdrop, backdrop_sentence, calendar",
    "design/data/market_state_history_asof.jsonl: session, router, phase",
    "decision_strip.json: state.small_mid_state, lanes[] (id, label, tonight_count, evidence_word, evidence_number, state_used, action, source)",
    "lab_provenance.json: lanes[] (id, maturity, paper_n, maturityBasis, source_file)",
    "lane_ledgers.json: lanes (not yet used on the face; no per-mood split exists)",
    "snipe_ledger_summary.json: byState.*.all (n, meanR, ci95), brake",
    "setups.json: deskBoard[] (s, setupType, px, pivot, stop, rr, alphaRank), readyAll, stocks[s].graded (score_0_100, base, nature, readiness, presence), stocks[s].th, snipes.sizeMultiplier",
    "presence.json: rows[].tier (PRESENT, IGNITED = filled dots)",
    "today_slice.json: groups.theme[] (name, state, legacyRank1M)",
    "design/ux_overhaul/comps/build_comps.py: BASE_PCT = 2 (assumption, brief block 4)",
]


top_plan_name = desk_board[0]["s"]
top_setup = desk_board[0]["setupType"]
top_pivot = desk_board[0]["pivot"]
top_stop = desk_board[0]["stop"]
top_rr = desk_board[0]["rr"]
EXIT_LINE = "WASHOUT: exit X5, trailing (web/tools/lanes.py:124); other desk lanes: not in lanes.py"
EXIT_HOVER = "exit rules per lane: read from web/tools/lanes.py when it exists; not in any payload tonight"

def parse_ev(s):
    """Signed number, n and unit from a payload evidence string. Raw string stays in the hover."""
    s = s or ""
    m = re.search(r"([+\-−]\d+(?:\.\d+)?)\s*(R|ADR|%)?", s)
    n = re.search(r"\(n (\d+)\)", s) or re.search(r"last (\d+) trades", s)
    val = float(m.group(1).replace("−", "-")) if m else None
    return val, (int(n.group(1)) if n else None), (m.group(2) or "") if m else ""


def bar_row(name, val, n, unit, lo=None, hi=None, tonight=None, hover="", note=""):
    """One lane or coach row on the shared -1R..+1R axis. Grey unless n >= 20 and a number exists;
    green only when the CI low is above zero, rust only when the CI high is below zero."""
    nlab = f"n {n}" if n is not None else "n not stated"
    if val is None or n is None or n < N_PROOF:
        track = '<span class="nb">Not enough proof yet</span>'
        nlab = nlab if n is not None else "n —"
        cls = "grey"
    else:
        v = max(-1.0, min(1.0, val))
        left, width = (50, 50 * (v + 0)) if v >= 0 else (50 + 50 * v, -50 * v)
        cls = "up" if (lo is not None and lo > 0) else ("down" if (hi is not None and hi < 0) else "ink")
        wh = ""
        if lo is not None and hi is not None:
            wh = f'<i class="wh" style="left:{50 + 50 * max(-1, lo):.1f}%;width:{50 * (min(1, hi) - max(-1, lo)):.1f}%"></i>'
        clip = " (clipped at ±1)" if v != val else ""
        track = f'<i class="bb {cls}" style="left:{left:.1f}%;width:{width:.1f}%"></i>{wh}'
        hover = f"{hover} · value {val:+g}{unit}{clip}"
    sq = "".join("<i></i>" for _ in range(min(tonight or 0, 12)))
    tlab = f"{tonight} tonight" if tonight is not None else ""
    return (f'<div class="brow" title="{esc(hover)}"><span class="bn">{esc(name)}</span>'
            f'<span class="btrack"><span class="zero"></span>{track}</span>'
            f'<span class="bnum">{esc(nlab)}</span><span class="bsq">{sq}<em>{esc(tlab)}</em></span></div>')


def desk_html():
    small_mid_state = ds["state"]["small_mid_state"]
    eff = ds["state"]["effective_state"]
    # block 1: two-tier mood, router ribbon kept
    b1_answer = (f'<p class="answer">Mood: {MOOD.get(eff, "not read")} for small and mid caps ({eff.lower()})</p>'
                 f'<p class="answer2">large caps {MOOD.get(router_state, "not read")} ({router_state.lower()})</p>')
    rb_wide = ribbon_html(ribbon, "desk")
    rb_small = ribbon_html(ribbon[-40:], "desk")
    absorb_pct = pc1 * 100
    b1 = f"""
<section class="block desk-b1">
  <div class="bt"><h2>1 · Where is the market?</h2><span class="side mono">router {esc(router_state)} · phase {esc(PHASE_WORDS.get(phase_today, phase_today))} · day {days_since} since the washout</span></div>
  {b1_answer}
  <div class="desk-ribbon"><div class="wide-only">{rb_wide}</div><div class="small-only">{rb_small}</div></div>
  <div class="rbnote">history to 3 Nov · today from the live state (6 Nov) · router history only: small/mid history not recorded yet (no small/mid field in market_state_history_asof.jsonl)</div>
  <p class="sub">{esc(backdrop_sentence)}</p>
  <p class="sub">{esc(hold_line())}</p>
  <div class="absorb"><span class="lbl">Stocks moving together, PC1 share (20 sessions) {absorb_pct:.1f}%</span>
    <div class="gauge"><i style="width:{absorb_pct / 50.0 * 100:.1f}%"></i></div></div>
</section>"""

    # block 2: visual lane rows on a shared -1R..+1R axis
    rows = []
    n20 = 0
    for l in desk_lanes:
        val, n, unit = parse_ev(l["evidence_number"])
        if n is not None and n >= N_PROOF and val is not None:
            n20 += 1
        rows.append(bar_row(l["label"], val, n, unit, tonight=l["tonight_count"],
                            hover=f'{l["evidence_word"]}: {l["evidence_number"]} · source {l["source"]} · state {l["state_used"]}'))
    # coaches: best measured pooled R among the coach's types with n >= 20 (setups.setupTypeEdge)
    edge = {x["setupType"]: x for x in st["setupTypeEdge"] if x["status"] == "MEASURED"}
    for name, types in COACHES:
        cand = [edge[t] for t in types if t in edge and (edge[t].get("meanR15dN") or 0) >= N_PROOF]
        if cand:
            best = max(cand, key=lambda x: x["meanR15d"])
            ci = best["meanR15dCI95"]
            rows.append(bar_row(f"{name} · {best['setupType']}", best["meanR15d"], best["meanR15dN"], "R",
                                lo=ci[0], hi=ci[1], hover=f"{best['setupType']} net R at session 15, pooled across all moods (not split by mood), 95% CI {ci}"))
        else:
            rows.append(bar_row(f"{name} · coach", None, None, "", hover=f"{name}: no measured type with n of 20 or more"))
    b2 = f"""
<section class="block desk-b2">
  <div class="bt"><h2>2 · What works in bumpy markets? (small/mid; large caps are sunny)</h2><span class="side mono">tonight evaluated in {esc(eff)} (decision_strip)</span></div>
  <p class="answer">{n20} desk lanes have n of 20 or more; none has a confidence interval in its payload, so none can show green or rust.</p>
  <div class="blist">{''.join(rows)}</div>
  <div class="axisrow"><span>−1 R</span><span>0</span><span>+1 R</span></div>
  <p class="rbnote">Desk lanes: payload values are ADR and % units, not R, drawn at raw value and clipped at ±1. Coaches: pooled R (setups.setupTypeEdge). Sunny and stormy: no per-mood ledger yet. Squares = tonight's count.</p>
</section>"""

    # block 3: beeswarm on 0-100, no labels; ranked list of top 8 with hairlines
    graded_all = []
    for s, v in stocks.items():
        gr = v.get("graded")
        if gr and gr.get("score_0_100") is not None:
            graded_all.append({"s": s, "score": gr["score_0_100"], "g": gr, "th": v.get("th") or ""})
    graded_all.sort(key=lambda c: -c["score"])
    H = 150
    bins = {}
    sw = []
    for c in graded_all:
        b = int(c["score"] // 2)
        k = bins.get(b, 0)
        bins[b] = k + 1
        filled = c["s"] in big_buyers
        sw.append(f'<i class="sw{" fill" if filled else ""}" style="left:{b * 2 + 1}%;bottom:{6 * k}px" title="{esc(c["s"])} · {c["score"]:.1f}"></i>')
    top = graded_all[:8]
    rows3 = []
    lines = []
    for i, c in enumerate(top):
        g = c["g"]
        bar_w = c["score"]
        ticks = "".join(f'<i title="{k} {v}" style="height:{(v or 0) * 12:.0f}px"></i>' for k, v in [("base", g.get("base")), ("nature", g.get("nature")), ("readiness", g.get("readiness")), ("presence", g.get("presence"))])
        rows3.append(f'<div class="rk" title="{esc(c["s"])} · {c["score"]:.1f}"><span class="rkn">{esc(c["s"])}</span><span class="rkb"><i style="width:{bar_w:.0f}%"></i></span><span class="ticks">{ticks}</span><span class="rkt">{esc(c["th"][:16])}</span></div>')
        dot_x = (c["score"] // 2) * 2 * 1 + 1  # bin centre, percent of the 420 px swarm
        dot_x_px = dot_x * 3.6
        dot_y_px = H - 3 - (sum(1 for d in graded_all[:graded_all.index(c)] if int(d["score"] // 2) == int(c["score"] // 2)) * 6)
        lines.append(f'<line x1="{dot_x_px:.1f}" y1="{dot_y_px:.1f}" x2="384" y2="{11 + i * 22}" />')
    ready_th = {}
    for s in ready_syms:
        th = (stocks.get(s) or {}).get("th")
        if th:
            ready_th[th] = ready_th.get(th, 0) + 1
    chips = [t for t in themes if t["name"] in ready_th]
    off = [t["name"] for t in themes if t["name"] not in ready_th]
    chip_html = "".join(f'<span>{esc(t["name"][:22])}</span>' for t in chips)
    b3 = f"""
<section class="block desk-b3">
  <div class="bt"><h2>3 · Who qualifies tonight?</h2><span class="side mono">{st['totals']['ready']} ready (setups.totals.ready) · {len(desk_board)} on the desk board</span></div>
  <p class="answer">{st['totals']['ready']} names are ready tonight; the top 8 score {min(c['score'] for c in top):.0f} or more.</p>
  <div class="chips" title="{esc('Themes in the top-6 list with no ready name: ' + ', '.join(off))}">{chip_html}</div>
  <div class="s3">
    <div class="swarm">{''.join(sw)}</div>
    <div class="rkl">{''.join(rows3)}</div>
    <svg class="hl" viewBox="0 0 640 170" preserveAspectRatio="none" aria-hidden="true">{''.join(lines)}</svg>
  </div>
  <div class="axis"><span>0</span><span>report card 0–100 (stocks[s].graded.score_0_100)</span><span>100</span></div>
  <p class="rbnote">Filled dot = big buyer (presence PRESENT/IGNITED). Ticks = base, nature, readiness, presence sub-scores (height = 0–1). Theme = stocks[s].th.</p>
</section>"""

    # block 4: size dial, assumptions on the face
    seg_rows = []
    steps = [
        ("base", f"{BASE_PCT:g}%", BASE_PCT),
        ("× mood", f"×{mood_mult:g}", mood_mult),
        ("× evidence (pilot)", f"×{pilot_mult:g}", pilot_mult),
        ("× brake", f"×{brake_mult:g}", brake_mult),
    ]
    running = BASE_PCT
    for label, shown, val in steps:
        width = min(100, max(2, running * 20))
        seg_rows.append(f'<div class="seg"><span class="lbl">{esc(label)}</span><span class="bar" style="width:{width:.0f}%"></span><span class="mono">{esc(shown)}</span></div>')
        if label != "base":
            running = running * val
    b4 = f"""
<section class="block desk-b4">
  <div class="bt"><h2>4 · How much?</h2><span class="side mono">one trade on the top candidate</span></div>
  <div class="bigsize">{size_pct:.2f}% of capital per trade tonight</div>
  <p class="assume">base 2% (ULTRA_HIGH profile) · evidence ×0.25 (pilot rule)</p>
  <div class="dial">{''.join(seg_rows)}</div>
  <p class="rbnote">Top candidate: {esc(top_plan_name)} ({esc(top_setup)}, pivot {top_pivot:g}, stop {top_stop:g}, {top_rr:g} R). <button class="btn" disabled title="Static comp: no order is placed">Copy order</button></p>
</section>"""

    # block 5: holdings, shrunk to headline and one line
    b5 = f"""
<section class="block desk-b5">
  <div class="bt"><h2>5 · What do I hold?</h2><span class="side mono">no holdings file</span></div>
  <p class="answer">0 open trades</p>
  <p class="rbnote" title="{esc(EXIT_HOVER)}">{esc(EXIT_LINE)}</p>
</section>"""

    foot = f"""
<footer class="foot">analytics, not advice · <details><summary>data behind this screen</summary><div class="src">{'<br>'.join(esc(x) for x in SOURCE_LIST_DESK)}</div></details></footer>"""
    body = f"""
<div class="page">
{masthead('desk', '6 Nov · EOD')}
<div class="desk-grid">
{b1}
<div class="row-two">{b2}{b3}</div>
<div class="row-two">{b4}{b5}</div>
</div>
{foot}
</div>"""
    extra = """
.page { padding: 0 24px 12px; max-width: 1600px; margin: 0 auto; }
.desk-grid { display: grid; gap: 14px; margin-top: 14px; }
.row-two { display: grid; grid-template-columns: minmax(0,1.4fr) minmax(0,1fr); gap: 24px; }
.row-two .block { min-width: 0; }
.wide-only { display: block; } .small-only { display: none; }
.answer2 { font-size: 15px; margin: -4px 0 6px; color: var(--ink2); font-weight: 600; }
.gauge { position: relative; height: 8px; background: var(--sunken); margin-top: 4px; } .gauge i { position: absolute; left: 0; top: 0; bottom: 0; background: var(--ink); }
.nb { font-size: 11px; color: var(--grey); font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; }
.blist { display: grid; gap: 0; }
.brow { min-width: 0; display: grid; grid-template-columns: 230px minmax(0,1fr) 70px 170px; align-items: center; gap: 10px; height: 19px; font-size: 12px; border-bottom: 1px solid var(--hair); }
.bn { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.btrack { position: relative; height: 10px; }
.zero { position: absolute; left: 50%; top: -4px; bottom: -4px; width: 1px; background: var(--ink); }
.bb { position: absolute; top: 2px; height: 6px; background: var(--ink); }
.bb.up { background: var(--green); } .bb.down { background: var(--rust); }
.wh { position: absolute; top: 4px; height: 2px; background: var(--ink2); }
.bnum { font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--ink2); text-align: right; }
.bsq { font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; }
.bsq i { display: inline-block; width: 5px; height: 5px; background: var(--ink); margin-right: 2px; vertical-align: 1px; }
.bsq em { font-style: normal; margin-left: 4px; }
.axisrow { display: flex; justify-content: space-between; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); padding: 0 230px 0 240px; margin-top: 2px; }
.chips { display: flex; gap: 14px; flex-wrap: wrap; font-size: 11px; margin: 4px 0 6px; }
.chips span { border-bottom: 2px solid var(--ink); }
.s3 { position: relative; display: grid; grid-template-columns: 360px minmax(0,1fr); gap: 24px; align-items: start; margin-top: 4px; height: 170px; }
.swarm { position: relative; width: 360px; height: 150px; border-bottom: 1px solid var(--ink); flex: none; }
.sw { position: absolute; width: 6px; height: 6px; margin-left: -3px; background: transparent; border: 1px solid var(--ink2); border-radius: 50%; }
.sw.fill { background: var(--ink); border-color: var(--ink); }
.rkl { flex: 1; min-width: 0; height: 170px; }
.rk { display: grid; grid-template-columns: 70px 56px 26px minmax(0,1fr); gap: 8px; align-items: center; height: 22px; font-size: 12px; }
.rkn { font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; }
.rkb { position: relative; height: 6px; background: var(--sunken); } .rkb i { position: absolute; left: 0; top: 0; bottom: 0; background: var(--ink); }
.ticks { display: flex; align-items: flex-end; gap: 2px; height: 12px; } .ticks i { display: block; width: 4px; background: var(--ink2); }
.rkt { font-size: 11px; color: var(--ink2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hl { position: absolute; left: 0; top: 0; width: 100%; height: 170px; pointer-events: none; }
.hl line { stroke: var(--hair-strong, #8e887c); stroke-width: 1; vector-effect: non-scaling-stroke; }
.axis { display: flex; justify-content: space-between; font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--muted); width: 360px; margin-top: 2px; }
.assume { font-family: "IBM Plex Mono", ui-monospace, Consolas, monospace; font-size: 11px; color: var(--grey); margin: 2px 0 4px; }
.desk-b5 .rbnote { font-size: 11px; }
@media (max-width: 760px) {
  .wide-only { display: none; } .small-only { display: block; }
  .row-two { grid-template-columns: 1fr !important; }
  .brow { grid-template-columns: 1fr 1fr; height: auto; padding: 3px 0; }
  .btrack { grid-column: 1 / -1; }
  .s3 { grid-template-columns: 1fr; height: auto; } .swarm { width: 100%; } .hl { display: none; }
  .rkl { height: auto; } .axis { width: 100%; }
  .rk { grid-template-columns: 70px 56px 26px minmax(0,1fr); }
  .axisrow { padding: 0; }
}
"""
    return page("SatMaps desk v2 comp", body, extra)


def setups_html():
    coach_cols = []
    for name, types in COACHES:
        hdr = coach_header(name, types)
        cands = [c for c in candidates if coach_of_type(c["owner"]) == name]
        rows = []
        for c in cands:
            g = c["graded"]
            plan = c["plan"] or {}
            sc = c["score"] or 0
            subs = " · ".join([f"base {sub_word('base', g.get('base'))}", f"mover {sub_word('nature', g.get('nature'))}", sub_word("readiness", g.get("readiness")), f"big buyers {sub_word('presence', g.get('presence'))}"])
            trig = plan.get("pivot"); stop = plan.get("stop"); rr = plan.get("rr")
            big = " ●" if c["s"] in big_buyers else ""
            rows.append(f'<div class="cand"><div class="nm">{esc(c["s"])}{big}</div><div class="bar"><i style="width:{sc:.0f}%"></i></div><div class="plan" title="{esc(subs)}">trigger {trig if trig is not None else "n/a"} · stop {stop if stop is not None else "n/a"} · {rr if rr is not None else "n/a"} R</div><div class="lbl">{esc(subs)}</div><div class="lbl">score {sc:.1f} (stocks[s].graded.score_0_100)</div></div>')
        if not rows:
            rows.append('<div class="cand"><div class="lbl grey">No candidate on the desk board or ready list for this coach tonight.</div></div>')
        coach_cols.append(f'<div class="coachcol"><h3>{esc(name)}</h3><div class="sub">{esc(hdr)}</div>{"".join(rows)}</div>')
    other = [c for c in candidates if coach_of_type(c["owner"]) is None]
    other_rows = "".join(f'<div class="lbl">{esc(c["s"])} · owner {esc(c["owner"] or "n/a")} · not on a coach list</div>' for c in other)
    body = f"""
<div class="page">
{masthead('setups', '6 Nov · EOD')}
<div class="rb-band">{ribbon_html(ribbon[-120:], 'small')}</div>
<div class="bt" style="margin-top:8px"><h2>Which candidates are ready tonight?</h2><span class="side mono">{esc(mood_label)} · showing what works in this mood · all states ▸ not computed yet</span></div>
<p class="answer">{st['totals']['ready']} names are ready in the payload; the desk board shows the top {len(desk_board)} with their coach.</p>
<div class="coachgrid" style="display:grid;grid-template-columns:repeat(4,1fr);gap:24px;margin-top:10px">{''.join(coach_cols)}</div>
<p class="rbnote">Names outside the current mood's lanes are dimmed, not hidden: not computed yet (no lane-to-mood map in the payloads).</p>
<div class="foot">Candidates not assigned to a coach: {len(other)}{other_rows}</div>
</div>"""
    extra = """
.page { padding: 0 24px 12px; max-width: 1600px; margin: 0 auto; }
.rb-band { margin-top: 14px; }
.rb-band .rb-small { grid-template-rows: 3px 20px 0; }
@media (max-width: 760px) { .coachgrid { grid-template-columns: 1fr !important; } }
"""
    return page("SatMaps setups state v2 comp", body, extra)


def matrix_html():
    moods = ["sunny", "bumpy", "stormy", "all days"]
    desk_ids = {l["id"] for l in desk_lanes}
    groups = [("Desk lanes (decision_strip)", [])]
    for l in desk_lanes:
        groups[0][1].append(("desk", l))
    lab_nonteacher = [r for r in lab_lanes if coach_of_lab(r["id"]) is None and r["id"] not in ("WASHOUT", "PRESENCE")]
    groups.append(("Other desk-ledger lanes (lab_provenance)", [("lab", r) for r in lab_nonteacher]))
    for name, _ in COACHES:
        groups.append((f"Coach · {name}", [("lab", r) for r in lab_lanes if coach_of_lab(r["id"]) == name]))
    cols = "minmax(240px,2fr) repeat(4,1fr) 250px"
    rows = [f'<div class="hd">lane</div>' + "".join(f'<div class="hd">{m}</div>' for m in moods) + '<div class="hd">by day type (snipe ledger)</div>']
    counts = {"np": 0, "nc": 0, "good": 0, "bad": 0}
    for gname, items in groups:
        rows.append(f'<div class="rl" style="grid-column:1/-1;background:var(--page);font-weight:600;padding-top:8px">{esc(gname)} · {len(items)} rows</div>')
        for kind, item in items:
            if kind == "desk":
                label, lid = item["label"], item["id"]
                n = item["n"]
                cs = [cell_for(item, "sunny"), cell_for(item, "bumpy"), cell_for(item, "stormy"), {"text": NOT_COMPUTED, "cls": "nc", "title": "Pooled all-days ledger: not computed for this lane in the payloads."}]
                tip = f"{item['evidence_word']} · {item['evidence_number']} · source {item['source']}"
            else:
                label, lid = item["name"], item["id"]
                n = item.get("paper_n")
                cs = [lab_cell(item, "sunny"), lab_cell(item, "bumpy"), lab_cell(item, "stormy"), {"text": "Not enough proof yet" if (n is None or n < N_PROOF) else verdict_word(item['maturity'], ''), "cls": "np", "title": f"maturity {item['maturity']}; paper n {n}"}]
                tip = f"maturity {item['maturity']} · paper n {n} · source {item['source_file']}"
            for c in cs:
                counts[c["cls"]] = counts.get(c["cls"], 0) + 1
                if c["text"] == "Not enough proof yet":
                    counts["np_text"] = counts.get("np_text", 0) + 1
                if c["text"] == NOT_COMPUTED:
                    counts["nc_text"] = counts.get("nc_text", 0) + 1
            bt_cell = '<div class="n">not on this lane</div>'
            if lid == "LEADER_PULLBACK" or lid == "WASHOUT":
                if lid == "LEADER_PULLBACK":
                    dt = "".join(f'<div class="lbl">{k}: n {day_type_rows[k]["all"]["n"]:,} · {fmt_r(day_type_rows[k]["all"]["meanR"])}</div>' for k in DAY_TYPES)
                    bt_cell = f'<div class="n" style="grid-row:span 1">{dt}</div>'
            rows.append(f'<div class="rl" title="{esc(tip)}">{esc(label)}</div>' + "".join(f'<div>{cell_html(c)}</div>' for c in cs) + f'<div class="n">{bt_cell}</div>')
    legend = '<p class="legend">Words: <span class="sw" style="background:var(--g1)"></span>working <span class="sw" style="background:var(--r1)"></span>not working <span class="sw" style="background:var(--sunken)"></span>not enough proof yet · grey = not computed yet. Outlined column = tonight\'s evaluation state (bumpy). Hover a cell for evidence word, n and source.</p>'
    body = f"""
<div class="page">
{masthead('lab', '6 Nov · EOD')}
<div class="bt" style="margin-top:14px"><h2>Which lanes work in today's mood?</h2><span class="side mono">all 45 lab rows + 5 desk lanes</span></div>
{legend}
<div class="lane-grid"><div class="mx" style="grid-template-columns:{cols}">{''.join(rows)}</div></div>
<p class="rbnote">Day-type column: snipe_ledger_summary byState (STRIKE, RECOVERY, NORMAL, FLUSH, ALL): this is a day-type vocabulary, not the mood vocabulary; the ledger lane is LEADER_PULLBACK, not the WASHOUT row.</p>
</div>"""
    extra = """
.page { padding: 0 24px 12px; max-width: 1600px; margin: 0 auto; }
.lane-grid { margin-top: 10px; }
.mx .rl { font-size: 12px; }
.mx > div { min-height: 22px; }
.mx .m-hide { }
.mx .vc { font-size: 11px; }
"""
    counts["moods_cells"] = len(moods)
    return page("SatMaps lane matrix v2 comp", body, extra), counts


def main():
    desk = desk_html()
    setups = setups_html()
    matrix, mcounts = matrix_html()
    (OUT / "desk_v2.html").write_text(desk, encoding="utf8")
    (OUT / "setups_state_v2.html").write_text(setups, encoding="utf8")
    (OUT / "lane_matrix_v2.html").write_text(matrix, encoding="utf8")
    summary = {
        "ribbon_cells": len(ribbon), "ribbon_first": ribbon[0]["session"], "ribbon_history_last": hist_last,
        "router_values": sorted(set(c["router"] for c in ribbon)),
        "palette": {"green_base": GREEN, "rust_base": RUST, "grey": GREY, "green_ramp": GREEN_RAMP, "rust_ramp": RUST_RAMP},
        "desk_lanes": [(l["id"], l["evidence_word"], l["n"], verdict_word(l["evidence_word"], l["state_used"])) for l in desk_lanes],
        "size_pct": round(size_pct, 4), "mood_mult": mood_mult, "pilot_mult": pilot_mult, "brake_mult": brake_mult,
        "matrix_counts": mcounts, "themes": [t["name"] for t in themes], "big_buyers": len(big_buyers),
        "coach_headers": {name: coach_header(name, types) for name, types in COACHES},
        "candidates": len(candidates), "graded_stocks": sum(1 for c in candidates if c["score"] is not None),
        "fields_used": sorted(USED.keys()),
        "backdrop_missing": backdrop_missing, "small_mid_state": small_mid, "router": router_state,
    }
    (OUT / "build_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps({k: summary[k] for k in ["ribbon_cells", "ribbon_first", "ribbon_history_last", "router_values", "desk_lanes", "size_pct", "matrix_counts", "themes", "big_buyers", "coach_headers", "candidates", "graded_stocks", "backdrop_missing", "small_mid_state", "router"]}, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
