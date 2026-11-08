# tools/build_guru_tips.py - GURU FILE (V28) data slice: trading-brain vault -> cited tips.
# Attribution-ID: attr-satmaps-v28-data-20260920-185
# Design: design/DESIGN_GURU_FILE_20260920.md (build order steps 1-2) + design/BUILD_GRAPH_V2.md V28.
#
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/build_guru_tips.py
#   "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/build_guru_tips.py --check
#
# Deterministic: two runs over the same vault produce byte-identical output (sorted inputs, no
# timestamps, no dict iteration order leaks). READ-ONLY over the vault: this tool never writes into
# trading-brain/. The product has NO runtime dependency on the vault - the vault is read here, at
# build time, and only the frozen artifacts below are shipped:
#
#   design/data/guru_tips.json     full catalog + verbatim audit (spans, page shas, counts).
#                                  Universe-wide; NEVER inlined into desk.html.
#   design/data/guru_tips.sha256   sha256 of guru_tips.json (sha256sum format).
#   design/prototype/rts_guru.js   frozen slim prototype artifact: window.RTS_GURU, the tips the
#                                  prototype renders (same pattern as rts_metrics.js).
#
# TIP SCHEMA (frozen; the module and the test both read it):
#   id            stable slug: tip-concept-<page>-<n> | tip-report-<report>-<n>
#   kind          concept | report
#   source        display source label (group key), e.g. "Course Notes", "Traderlion"
#   source_tier   SPINE | SECONDARY | SUPPORTING | PRACTICE | OUTSIDE
#   horizon       SWING | INTRADAY   (desk defaults to swing; intraday renders as contrast only)
#   applies_to    [] or subset of coil | EP | IPO | deal  (dossier-strip matching states)
#   label         verbatim label (concept title / report table item cell)
#   text          verbatim slice of the cited file under the DOCUMENTED normalization below
#   numbers       verbatim numeric tokens found in `text` (never rewritten)
#   flags         [] or text flags; ASR garbles are FLAGGED and never fixed
#   raw_path      the raw vault path this tip cites (must exist on disk)
#   page          the vault file the tip was extracted from
#   provenance    MANAS_CORE | OUTSIDE_CONTEXT (never relabelled)
#   audit         json only: {norm_sha256, span:[a,b]} for concept/contradiction tips and
#                 {norm_sha256, raw_cell} for report tips (the pre-normalization cell)
#
# NORMALIZATION (documented; --check and the test re-implement it and assert byte equality):
#   1. CRLF/CR -> LF; the leading YAML frontmatter block is dropped
#   2. markdown headings and table lines are dropped from the text
#   3. "**" emphasis markers removed; the warning glyph's variation selector is dropped
#   4. paragraph reflow: consecutive body lines join with one space; a bullet/quote/number marker
#      ("- ", "* ", "> ", "1. ") starts a new paragraph; space runs collapse; lines trimmed
#   Numbers are never touched by the normalization, so every number in a tip is also a verbatim
#   substring of the ORIGINAL file bytes (asserted in --check and in tools/test_guru_file.cjs).
#
# GUARDS (design §Guards): display-only; reading layer never signal layer; no scores anywhere
#   (candidate lines containing score/rank/confidence/conviction words are REJECTED); no AI prose
#   (every text is a verbatim slice); verbatim numbers; ASR garbles flagged never fixed;
#   contradictions preserved side by side; provenance separation; every tip cites its raw path.
import argparse
import hashlib
import json
import re
from pathlib import Path

ATTR = "attr-satmaps-v28-data-20260920-185"
ASOF = "2026-09-20"
ROOT = Path(__file__).resolve().parents[1]
VAULT = ROOT.parent / "trading-brain"
CONCEPTS = VAULT / "wiki" / "concepts"
REPORTS = VAULT / "raw" / "Traderlion" / "reports"
CONTRADICTION_LOG = VAULT / "wiki" / "contradiction-log.md"

OUT_JSON = ROOT / "design" / "data" / "guru_tips.json"
OUT_SHA = ROOT / "design" / "data" / "guru_tips.sha256"
OUT_JS = ROOT / "design" / "prototype" / "rts_guru.js"

# ---- frozen extraction parameters ------------------------------------------------------------
CAP_CONCEPT_PER_PAGE = 2      # max tips shipped per concept page (deterministic selection below)
CAP_REPORT_PER_REPORT = 3     # max tips shipped per Traderlion report (Umang gets its own cap)
CAP_REPORT_INTRADAY = 6       # the Umang report is the one intraday source: give it more room
TEXT_MIN, TEXT_MAX = 40, 240  # a tip text must be a readable sentence slice
PAYLOAD_BUDGET_BYTES = 98304  # 96 KiB declared budget for rts_guru.js (payload-slim guard)
FORBIDDEN = re.compile(r"\b(score|scored|scores|ranking|rank|ranked|confidence|conviction)\b", re.I)
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
GARBLE_RE = re.compile(r"[^\x00-\x7f]")  # non-ASCII inside a report value cell = ASR garble marker
DANGLING = re.compile(r"(?:\b(?:or|and|the|of|to|with|by|in|on|at|for|from|that|which|a|an)\b|[:\-\u2014,;])\s*$", re.I)
GOOD_START = re.compile(r"^[A-Z0-9(\"'\u201c\u2265\u2264<>~>\u26a0\u20b9$]")

NORMALIZATION_NOTE = (
    "CRLF->LF; frontmatter dropped; headings+tables dropped; '**' removed; warning-glyph variation "
    "selector dropped; paragraph reflow (bullet/quote/number markers start a new paragraph, "
    "continuation lines join with one space), space runs collapsed, trimmed"
)

# ---- tier vocabulary (design §Source tiers) ---------------------------------------------------
TIER_ORDER = {"SPINE": 0, "SECONDARY": 1, "SUPPORTING": 2, "PRACTICE": 3, "OUTSIDE": 4}
FAMILIES = [
    # (needle, tier, source label, provenance)
    ("course notes", "SPINE", "Course Notes", "MANAS_CORE"),
    ("tightness study", "SPINE", "Course Notes", "MANAS_CORE"),
    ("overhaul", "SECONDARY", "Overhaul v2 Book", "MANAS_CORE"),
    ("groww", "SUPPORTING", "Groww Sessions", "MANAS_CORE"),
    ("chartgym", "PRACTICE", "CHARTGYM", "MANAS_CORE"),
    ("tradetm", "OUTSIDE", "TradeTM", "OUTSIDE_CONTEXT"),
    ("traderlion", "OUTSIDE", "Traderlion", "OUTSIDE_CONTEXT"),
    ("chhirag", "OUTSIDE", "Chhirag Kedia", "OUTSIDE_CONTEXT"),
    ("arxiv", "OUTSIDE", "arxiv", "OUTSIDE_CONTEXT"),
]
DEFAULT_FAMILY = ("SPINE", "Manas Arora (vault)", "MANAS_CORE")  # vault-native (tags: manas-arora)
SOURCE_BY_REPORT = {"REPORT_uman stocksgeeks intraday.md": "Umang Stocksgeeks (intraday)"}
DEFAULT_REPORT_SOURCE = "Traderlion"

# applies_to vocabulary - deterministic keyword map over title+aliases+tags+text (display metadata
# only; it decides which dossier-strip states a tip may surface under, never a trigger).
APPLIES_RULES = [
    ("coil", re.compile(r"\b(tightness|tight|vcp|contraction|contracting|consolidat\w*|coil\w*|"
                        r"pocket pivot|strong start|dry volume|squeeze|base|bases)\b", re.I)),
    ("EP", re.compile(r"\b(ep|episodic|earnings|catalyst|gap-up|gap up|surprise)\b", re.I)),
    ("IPO", re.compile(r"\b(ipo|listing|newly listed)\b", re.I)),
    ("deal", re.compile(r"\b(deal|block deal|bulk deal|stake|delivery volume)\b", re.I)),
]
APPLIES_STATES = ["coil", "EP", "IPO", "deal"]
HORIZON_BY_REPORT = {"REPORT_uman stocksgeeks intraday.md": "INTRADAY"}
INTRADAY_FLAG = "intraday source - contrast only, the desk defaults to swing"


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:48]


def norm_cell(s):
    """Normalization steps 3-4 for one table cell (single line)."""
    s = s.replace("**", "").replace("\u26a0\ufe0f", "\u26a0")
    s = re.sub(r"^[ \t]*([-*>]\s+|\d+\.\s+)", "", s)
    return re.sub(r"[ \t]+", " ", s).strip()


# ---- normalization ---------------------------------------------------------------------------
def normalize(raw):
    """Documented normalization (see header). Returns the reflowed text."""
    t = raw.replace("\r\n", "\n").replace("\r", "\n")
    if t.startswith("---\n"):
        end = t.find("\n---\n", 4)
        if end != -1:
            t = t[end + 5:]
    out, cur = [], []

    def flush():
        if cur:
            out.append(" ".join(cur))
            del cur[:]

    for ln in t.split("\n"):
        stripped = ln.lstrip()
        is_head = stripped.startswith("#")
        is_table = "|" in ln
        starts_bullet = bool(re.match(r"^[ \t]*([-*>]\s+|\d+\.\s+)", ln))
        s = norm_cell(ln)
        if is_head or is_table:
            flush()
            continue
        if not s:
            flush()
            continue
        if starts_bullet:
            flush()
        cur.append(s)
    flush()
    return "\n".join(out)


def raw_lines(raw):
    return raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")


# ---- frontmatter ------------------------------------------------------------------------------
def parse_frontmatter(raw):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", raw, re.S)
    fm = m.group(1) if m else ""
    out = {"title": None, "aliases": [], "tags": [], "sources": [], "status": None}
    for line in fm.split("\n"):
        s = line.strip()
        if s.lower().startswith("title:"):
            out["title"] = s.split(":", 1)[1].strip().strip('"')
        if s.lower().startswith("status:"):
            out["status"] = s.split(":", 1)[1].strip().strip('"')
        if s.lower().startswith("aliases:"):
            out["aliases"] = [x.strip() for x in s.split(":", 1)[1].strip("[]").split(",") if x.strip()]
        if s.lower().startswith("tags:"):
            out["tags"] = [x.strip() for x in s.split(":", 1)[1].strip("[]").split(",") if x.strip()]
    # every quoted string in the frontmatter, in file order: entries are `- "path"` or
    # `[["path", "note"], ...]`; both carry their paths as quoted strings.
    out["sources"] = re.findall(r'"([^"]+)"', fm)
    return out


def classify(sources, tags):
    """Highest-priority family present; vault-native pages (manas-arora tag) default to the
    Manas spine. Returns (tier, source_label, provenance, matched)."""
    hay = " | ".join(sources).lower()
    best = None
    for needle, tier, label, prov in FAMILIES:
        if needle in hay and (best is None or TIER_ORDER[tier] < TIER_ORDER[best[1]]):
            best = (needle, tier, label, prov)
    if best is None:
        return (DEFAULT_FAMILY[0], DEFAULT_FAMILY[1], DEFAULT_FAMILY[2], "vault-native")
    return (best[1], best[2], best[3], "sources:" + best[0])


def applies_to(blob):
    return [state for state, rx in APPLIES_RULES if rx.search(blob)]


def numbers_in(text):
    seen, out = set(), []
    for m in NUM_RE.finditer(text):
        tok = m.group(0)
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def resolve_raw_path(sources, page_rel, prefer_label):
    """First existing vault-relative path in the frontmatter sources list, preferring one whose
    family matches the tip's source label; else the page itself. Absolute/external citations stay
    in raw_refs but are never asserted as an on-disk path."""
    cands = []
    for s in sources:
        if "[[" in s or "://" in s or re.match(r"^[A-Za-z]:[\\/]", s):
            continue
        if not re.search(r"\.(md|txt|pdf|html|json)$", s, re.I):
            continue
        if (VAULT / s).exists():
            cands.append(s)
    prefer_needles = [f[0] for f in FAMILIES if f[2] == prefer_label] or [prefer_label.lower()]
    for s in cands:
        low = s.lower()
        if any(n in low for n in prefer_needles):
            return s
    return cands[0] if cands else page_rel


# ---- candidate sentences ----------------------------------------------------------------------
def sentence_candidates(norm):
    """Deterministic sentence candidates: (start, end) offsets into `norm`."""
    out = []
    pos = 0
    for line in norm.split("\n"):
        start = pos
        pos = start + len(line) + 1
        if len(line) < TEXT_MIN:
            continue
        off = 0
        for part in re.split(r"(?<=[.!?])\s+", line):
            idx = line.find(part, off)
            off = idx + len(part)
            s, e = start + idx, start + idx + len(part)
            txt = norm[s:e]
            if len(txt) < TEXT_MIN or len(txt) > TEXT_MAX:
                continue
            if not NUM_RE.search(txt) or not GOOD_START.match(txt):
                continue
            if DANGLING.search(txt):
                continue
            if FORBIDDEN.search(txt):
                continue
            if "[[" in txt or "]]" in txt or "http" in txt or "wiki/" in txt:
                continue
            out.append((s, e, txt))
    return out


def pick_candidates(cands, cap):
    """Deterministic pick: most numeric tokens first, then earlier offset."""
    scored = sorted((len(NUM_RE.findall(t)), -s, s, e, t) for s, e, t in cands)
    picked = [(s, e, t) for _n, _neg, s, e, t in scored[:cap]]
    picked.sort(key=lambda t: t[0])
    return picked


# ---- concept pages ----------------------------------------------------------------------------
def concept_tips():
    tips = []
    pages = sorted(CONCEPTS.glob("*.md"))
    per_page, empty_pages = {}, []
    for page in pages:
        raw = page.read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(raw)
        norm = normalize(raw)
        tier, source, prov, matched = classify(fm["sources"], fm["tags"])
        page_rel = "wiki/concepts/" + page.name
        raw_path = resolve_raw_path(fm["sources"], page_rel, source)
        picked = pick_candidates(sentence_candidates(norm), CAP_CONCEPT_PER_PAGE)
        per_page[page_rel] = len(picked)
        if not picked:
            empty_pages.append(page_rel)
        blob = " ".join([fm["title"] or "", " ".join(fm["aliases"]), " ".join(fm["tags"]), norm])
        states = applies_to(blob)
        for n, (s, e, txt) in enumerate(picked, 1):
            flags = []
            if "\u26a0" in txt:
                flags.append("\u26a0 vault flag kept verbatim (never resolved here)")
            if fm["status"]:
                flags.append("vault page status: " + fm["status"])
            tips.append({
                "id": "tip-concept-%s-%d" % (slug(page.stem), n),
                "kind": "concept",
                "source": source,
                "source_tier": tier,
                "horizon": "SWING",
                "applies_to": states,
                "label": fm["title"] or page.stem,
                "text": txt,
                "numbers": numbers_in(txt),
                "flags": flags,
                "raw_path": raw_path,
                "raw_refs": fm["sources"][:4],
                "page": page_rel,
                "provenance": prov,
                "tier_match": matched,
                "audit": {"norm_sha256": sha256_text(norm), "span": [s, e]},
            })
    return tips, pages, per_page, empty_pages


# ---- Traderlion reports (the §4 "Key numbers, rules & thresholds" table) -----------------------
def report_header_source(raw):
    m = re.search(r"^Source file:\s*`([^`]+)`", raw, re.M)
    return m.group(1) if m else None


def report_rows(path):
    """Rows of the '## 4. Key numbers, rules & thresholds' table: (item, value, meaning, citation,
    tag) with value/item kept verbatim (pre-normalization) for the audit."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    rows, in_sec = [], False
    for ln in raw_lines(raw):
        s = ln.strip()
        if s.startswith("## "):
            in_sec = s.lower().startswith("## 4")
            continue
        if not in_sec or not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 5 or set(cells[0]) <= set("-: "):
            continue
        if cells[0].lower() == "item":
            continue
        rows.append(tuple(cells[:5]))
    return raw, rows


def report_tips():
    tips = []
    reports = sorted(REPORTS.glob("REPORT_*.md"))
    per_report = {}
    for rep in reports:
        raw, rows = report_rows(rep)
        horizon = HORIZON_BY_REPORT.get(rep.name, "SWING")
        cap = CAP_REPORT_INTRADAY if horizon == "INTRADAY" else CAP_REPORT_PER_REPORT
        rel = "raw/Traderlion/reports/" + rep.name
        src_file = report_header_source(raw)
        # number-bearing rows first (verbatim-numbers guard), in table order
        picked = [r for r in rows if NUM_RE.search(norm_cell(r[1]))][:cap]
        per_report[rel] = len(picked)
        for n, (item, value, _meaning, _citation, tag) in enumerate(picked, 1):
            text = norm_cell(value)
            flags = []
            if horizon == "INTRADAY":
                flags.append(INTRADAY_FLAG)
            if tag:
                flags.append("source tag: " + norm_cell(tag))
            if GARBLE_RE.search(value) or "[UNCLEAR]" in tag:
                flags.append("\u26a0 ASR garble kept verbatim (never fixed)")
            tips.append({
                "id": "tip-report-%s-%d" % (slug(rep.stem), n),
                "kind": "report",
                "source": SOURCE_BY_REPORT.get(rep.name, DEFAULT_REPORT_SOURCE),
                "source_tier": "OUTSIDE",
                "horizon": horizon,
                "applies_to": applies_to(norm_cell(item) + " " + text),
                "label": norm_cell(item),
                "text": text,
                "numbers": numbers_in(text),
                "flags": flags,
                "raw_path": rel,
                "raw_refs": [src_file] if src_file else [],
                "page": rel,
                "provenance": "OUTSIDE_CONTEXT",
                "tier_match": "raw/Traderlion",
                "audit": {"norm_sha256": sha256_text(normalize(raw)), "raw_cell": value,
                          "raw_label": item},
            })
    return tips, reports, per_report


# ---- contradictions (vault contradiction-log.md, preserved side by side) ----------------------
def contradiction_entries():
    """Every entry of wiki/contradiction-log.md, parsed from the RAW lines (the normalized text
    drops headings) with continuation/sub-bullet lines joined into the entry's verbatim parts."""
    if not CONTRADICTION_LOG.exists():
        return [], None, []
    raw = CONTRADICTION_LOG.read_text(encoding="utf-8", errors="replace")
    norm = normalize(raw)
    entries, cur, started = [], None, False
    for ln in raw_lines(raw):
        s = ln.strip()
        if s.startswith("##"):
            if s.lower().startswith("## entries"):
                started = True
                continue
            if started:
                break  # the entries section ended
            continue
        if not started:
            continue
        m = re.match(r"^-\s*\[(\d{4}-\d{2}-\d{2})\]\s*(.*)$", s)
        if m:
            if cur:
                entries.append(cur)
            cur = {"date": m.group(1), "parts": [norm_cell(m.group(2))]}
        elif cur is not None and s:
            cur["parts"].append(norm_cell(ln))
    if cur:
        entries.append(cur)
    out = []
    for i, e in enumerate(entries, 1):
        parts = [p for p in e["parts"] if p]
        text = " ".join(parts).strip()
        pages = re.findall(r"\[\[([^\]]+)\]\]", text)
        sides = [s.strip() for s in re.split(r"\s+vs\s+", text, maxsplit=1)] if re.search(r"\bvs\b", text) else []
        out.append({
            "id": "tip-contradiction-%02d" % i,
            "kind": "contradiction",
            "source": "Vault contradiction log",
            "source_tier": "SPINE",
            "horizon": "SWING",
            "applies_to": applies_to(text),
            "label": e["date"] + " \u00b7 sources disagree \u2014 both kept",
            "text": text,
            "side_a": sides[0] if len(sides) == 2 else None,
            "side_b": sides[1] if len(sides) == 2 else None,
            "pages": pages,
            "numbers": numbers_in(text),
            "flags": ["sources disagree \u2014 both kept (never resolved here)"],
            "raw_path": "wiki/contradiction-log.md",
            "raw_refs": ["wiki/contradiction-log.md"],
            "page": "wiki/contradiction-log.md",
            "provenance": "MANAS_CORE",
            "tier_match": "vault:contradiction-log",
            "audit": {"norm_sha256": sha256_text(norm), "span": None, "parts": parts},
        })
    return out, sha256_text(norm), entries


# ---- assembly ---------------------------------------------------------------------------------
def counts_of(tips, key):
    out = {}
    for t in tips:
        v = t[key]
        if isinstance(v, list):
            for x in v:
                out[x] = out.get(x, 0) + 1
        else:
            out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items()))


def build():
    concept, pages, per_page, empty_pages = concept_tips()
    report, reports, per_report = report_tips()
    contradictions, contradiction_sha, raw_entries = contradiction_entries()
    tips = concept + report
    tips.sort(key=lambda t: (TIER_ORDER[t["source_tier"]], t["source"], t["id"]))
    contradictions.sort(key=lambda t: t["id"])

    sources = []
    for label in sorted({t["source"] for t in tips}):
        group = [t for t in tips if t["source"] == label]
        sources.append({
            "label": label,
            "tier": group[0]["source_tier"],
            "provenance": group[0]["provenance"],
            "horizons": sorted({t["horizon"] for t in group}),
            "count": len(group),
        })

    by_applies = counts_of(tips, "applies_to")
    by_tier = counts_of(tips, "source_tier")

    named_absences = [
        {
            "id": "NA-UMANG-RAW-2",
            "what": "the 2 raw Umang/stocksgeeks transcripts are NOT ingested",
            "why": ("design §Prerequisites 1: transcribe-first (raw -> .translit.txt -> source pages -> "
                    "concept enrich). Only the fidelity-checked report exists on disk, so no tip is "
                    "extracted from the raw transcripts - nothing is fabricated for them."),
            "evidence": ("no pending transcript file exists under trading-brain/raw/ (checked 2026-09-20: "
                         "no *uman*, *translit* or *.pending* file besides the two on-disk Umang files "
                         "raw/Traderlion/uman stocksgeeks intraday.txt and "
                         "raw/Traderlion/reports/REPORT_uman stocksgeeks intraday.md); the vault tree "
                         "shows no file modified in the last 3 days"),
            "count": 2,
        },
        {
            "id": "NA-CLIENT-ALLOWLIST",
            "what": "the client allowlist curation (deals) is not done",
            "why": ("design §Prerequisites 3 (separate, non-blocking): deal-family tips below are "
                    "keyword-matched vault sentences about deals/delivery, not curated deal-flow facts."),
            "evidence": "counts.tips_by_applies_to['deal'] = %d" % by_applies.get("deal", 0),
            "count": by_applies.get("deal", 0),
        },
        {
            "id": "NA-PRACTICE-TIER",
            "what": "the PRACTICE tier (CHARTGYM) yields no tip in this build",
            "why": ("no wiki/concepts page cites CHARTGYM in its sources frontmatter, so the tier is "
                    "declared empty rather than filled with a guessed source label."),
            "evidence": "counts.tips_by_tier has no 'PRACTICE' key over all %d pages" % len(pages),
            "count": 0,
        },
        {
            "id": "NA-PAGES-WITHOUT-TIPS",
            "what": "%d concept pages yielded no qualifying tip" % len(empty_pages),
            "why": ("deterministic rule: a tip needs a %d-%d char sentence slice carrying a number, "
                    "with a clean start and none of the guard words declared in payload.guards." % (TEXT_MIN, TEXT_MAX)),
            "evidence": ", ".join(empty_pages) if empty_pages else "(none)",
            "count": len(empty_pages),
        },
    ]

    payload = {
        "attribution_id": ATTR,
        "asof": ASOF,
        "design": "design/DESIGN_GURU_FILE_20260920.md",
        "vault": "trading-brain",
        "normalization": NORMALIZATION_NOTE,
        "guards": [
            "display-only - nothing here is a trigger",
            "reading layer, never signal layer",
            "no scores anywhere",
            "no AI-generated prose - every text is a verbatim slice",
            "verbatim numbers; ASR garbles flagged, never fixed",
            "contradictions preserved side by side, never resolved",
            "provenance separation: Manas core != outside context",
            "every tip cites its raw vault path; no runtime dependency on the vault",
        ],
        "statement": "display-only, never a trigger.",
        "subtitle": "cited tips from the vault \u2014 reading layer, never a signal layer.",
        "payload_budget_bytes": PAYLOAD_BUDGET_BYTES,
        "selection_rule": (
            "concept tips: number-bearing verbatim sentences, max %d per page, most numeric tokens "
            "first then earlier offset; report tips: the number-bearing verbatim '## 4. Key numbers' "
            "table rows, max %d per report (%d for the intraday Umang report); contradictions: every "
            "entry of wiki/contradiction-log.md" % (CAP_CONCEPT_PER_PAGE, CAP_REPORT_PER_REPORT, CAP_REPORT_INTRADAY)
        ),
        "counts": {
            "concept_pages_scanned": len(pages),
            "concept_pages_with_tips": sum(1 for v in per_page.values() if v),
            "concept_pages_without_tips": empty_pages,
            "reports_scanned": len(reports),
            "reports_with_tips": sum(1 for v in per_report.values() if v),
            "contradiction_entries": len(contradictions),
            "tips": len(tips),
            "tips_by_tier": by_tier,
            "tips_by_source": counts_of(tips, "source"),
            "tips_by_horizon": counts_of(tips, "horizon"),
            "tips_by_applies_to": by_applies,
            "tips_by_provenance": counts_of(tips, "provenance"),
            "contradictions_by_applies_to": counts_of(contradictions, "applies_to"),
        },
        "sources": sources,
        "tips": tips,
        "contradictions": contradictions,
        "named_absences": named_absences,
    }
    payload["counts"]["tips_total_incl_contradictions"] = len(tips) + len(contradictions)
    payload["counts"]["shipped_in_js"] = payload["counts"]["tips_total_incl_contradictions"]
    payload["contradiction_log_sha256"] = contradiction_sha
    return payload


# ---- JS artifact ------------------------------------------------------------------------------
def js_payload(payload):
    """Slim prototype artifact: audit fields stripped, contradictions kept (they are the
    side-by-side block), counts + statement carried for the module and the test."""
    keep = ("id", "kind", "source", "source_tier", "horizon", "applies_to", "label", "text",
            "numbers", "flags", "raw_path", "provenance")
    slim_tips = [{k: t[k] for k in keep} for t in payload["tips"]]
    xkeep = keep + ("side_a", "side_b", "pages")
    slim_x = [{k: t[k] for k in xkeep} for t in payload["contradictions"]]
    return {
        "attribution_id": payload["attribution_id"],
        "asof": payload["asof"],
        "design": payload["design"],
        "normalization": payload["normalization"],
        "statement": payload["statement"],
        "subtitle": payload["subtitle"],
        "payload_budget_bytes": payload["payload_budget_bytes"],
        "selection_rule": payload["selection_rule"],
        "counts": payload["counts"],
        "sources": payload["sources"],
        "tips": slim_tips,
        "contradictions": slim_x,
        "named_absences": payload["named_absences"],
    }


def render_json(payload):
    return json.dumps(payload, indent=1, ensure_ascii=False) + "\n"


def render_js(payload):
    note = (payload["normalization"] + ". " + payload["selection_rule"] + " " +
            "Display-only: nothing here is a trigger; the reading layer never feeds the signal "
            "layer; no scores; ASR garbles are flagged, never fixed; contradictions are kept side "
            "by side. Vault read at build time - the page has no runtime dependency on it. "
            "Universe-wide audit lives in design/data/guru_tips.json and is never inlined here.")
    body = json.dumps(js_payload(payload), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    head = ("// GENERATED by tools/build_guru_tips.py - do not edit.\n"
            "// attribution-id: %s\n"
            "// note: %s\n" % (ATTR, note))
    return head + "window.RTS_GURU = " + body + ";\n"


# ---- check mode -------------------------------------------------------------------------------
def check():
    payload = build()
    js = render_js(payload)
    js_bytes = len(js.encode("utf-8"))
    failures = []
    if not OUT_JSON.exists() or OUT_JSON.read_bytes() != render_json(payload).encode("utf-8"):
        failures.append("guru_tips.json is NOT byte-identical to a fresh render (re-run the builder)")
    if not OUT_JS.exists() or OUT_JS.read_bytes() != js.encode("utf-8"):
        failures.append("rts_guru.js is NOT byte-identical to a fresh render (re-run the builder)")
    if OUT_SHA.exists():
        want = sha256_text(render_json(payload))
        got = OUT_SHA.read_text(encoding="utf-8").split()[0]
        if want != got:
            failures.append("guru_tips.sha256 does not match the fresh render")
    if js_bytes > PAYLOAD_BUDGET_BYTES:
        failures.append("rts_guru.js %d B exceeds the declared %d B budget" % (js_bytes, PAYLOAD_BUDGET_BYTES))

    norm_cache = {}
    for t in payload["tips"] + payload["contradictions"]:
        page = VAULT / t["page"]
        if not page.exists():
            failures.append("%s: page missing %s" % (t["id"], t["page"]))
            continue
        if t["page"] not in norm_cache:
            raw = page.read_text(encoding="utf-8", errors="replace")
            norm_cache[t["page"]] = (raw, normalize(raw))
        raw, norm = norm_cache[t["page"]]
        if t["audit"]["norm_sha256"] != sha256_text(norm):
            failures.append("%s: normalized page sha mismatch" % t["id"])
        if t["audit"].get("span") is not None:
            a, b = t["audit"]["span"]
            if norm[a:b] != t["text"]:
                failures.append("%s: text != normalized span slice" % t["id"])
        if t["audit"].get("raw_cell") is not None:
            if norm_cell(t["audit"]["raw_cell"]) != t["text"]:
                failures.append("%s: text != normalized raw cell" % t["id"])
            if t["audit"]["raw_cell"] not in raw:
                failures.append("%s: raw cell not verbatim in the file" % t["id"])
            if norm_cell(t["audit"]["raw_label"]) != t["label"]:
                failures.append("%s: label != normalized raw label" % t["id"])
            if t["audit"]["raw_label"] not in raw:
                failures.append("%s: raw label not verbatim in the file" % t["id"])
        if t["kind"] == "concept" and t["label"] not in raw:
            failures.append("%s: label not verbatim in the page" % t["id"])
        if t["kind"] == "contradiction" and t["label"][:10] not in raw:
            failures.append("%s: contradiction date not in the log" % t["id"])
        if t["audit"].get("parts") is not None:
            if " ".join(t["audit"]["parts"]) != t["text"]:
                failures.append("%s: text != joined verbatim parts" % t["id"])
            for part in t["audit"]["parts"]:
                if part not in norm:
                    failures.append("%s: part not verbatim in the normalized page: %r" % (t["id"], part[:60]))
        for n in t["numbers"]:
            if n not in raw:
                failures.append("%s: number %r not verbatim in the raw file" % (t["id"], n))
        if not (VAULT / t["raw_path"]).exists():
            failures.append("%s: raw_path does not resolve: %s" % (t["id"], t["raw_path"]))
        if FORBIDDEN.search(t["text"]) or FORBIDDEN.search(t["label"]):
            failures.append("%s: forbidden score/rank/confidence/conviction word in text/label" % t["id"])
        for key in t:
            if re.search(r"score|rank|confidence", key, re.I):
                failures.append("%s: score-like field %r" % (t["id"], key))
    if not payload["tips"]:
        failures.append("no tips extracted")
    if not payload["contradictions"]:
        failures.append("no contradiction entry extracted")

    print("GURU FILE check")
    print("  concept pages scanned      : %d (with tips: %d, without: %d)"
          % (payload["counts"]["concept_pages_scanned"], payload["counts"]["concept_pages_with_tips"],
             len(payload["counts"]["concept_pages_without_tips"])))
    print("  reports scanned            : %d (with tips: %d)"
          % (payload["counts"]["reports_scanned"], payload["counts"]["reports_with_tips"]))
    print("  tips (concept+report)      : %d" % payload["counts"]["tips"])
    print("  contradiction entries      : %d" % payload["counts"]["contradiction_entries"])
    print("  tips by tier               : %s" % payload["counts"]["tips_by_tier"])
    print("  tips by source             : %s" % payload["counts"]["tips_by_source"])
    print("  tips by horizon            : %s" % payload["counts"]["tips_by_horizon"])
    print("  tips by applies_to         : %s" % payload["counts"]["tips_by_applies_to"])
    print("  tips by provenance         : %s" % payload["counts"]["tips_by_provenance"])
    print("  named absences             : %s" % [a["id"] for a in payload["named_absences"]])
    print("  guru_tips.json             : %d B, sha256 %s"
          % (len(render_json(payload).encode("utf-8")), sha256_text(render_json(payload))))
    print("  rts_guru.js                : %d B (budget %d B)" % (js_bytes, PAYLOAD_BUDGET_BYTES))
    if failures:
        print("\nFAILED (%d):" % len(failures))
        for f in failures:
            print("  - " + f)
        return 1
    print("\nOK: byte-identical re-render, every text a verbatim normalized slice, every number "
          "verbatim in the raw file, every raw_path resolves, no score words, payload within budget.")
    return 0


def write():
    payload = build()
    body = render_json(payload)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(body, encoding="utf-8", newline="\n")
    OUT_SHA.write_text("%s  guru_tips.json\n" % sha256_text(body), encoding="utf-8", newline="\n")
    js = render_js(payload)
    OUT_JS.write_text(js, encoding="utf-8", newline="\n")
    print("wrote %s (%d B, sha256 %s)"
          % (OUT_JSON.relative_to(ROOT).as_posix(), len(body.encode("utf-8")), sha256_text(body)))
    print("wrote %s" % OUT_SHA.relative_to(ROOT).as_posix())
    print("wrote %s (%d B, budget %d B)"
          % (OUT_JS.relative_to(ROOT).as_posix(), len(js.encode("utf-8")), PAYLOAD_BUDGET_BYTES))
    print("tips: %d (concept %d / report %d) + contradictions %d"
          % (payload["counts"]["tips"],
             sum(1 for t in payload["tips"] if t["kind"] == "concept"),
             sum(1 for t in payload["tips"] if t["kind"] == "report"),
             payload["counts"]["contradiction_entries"]))
    print("by tier %s" % payload["counts"]["tips_by_tier"])
    print("by source %s" % payload["counts"]["tips_by_source"])
    print("by horizon %s" % payload["counts"]["tips_by_horizon"])
    print("by applies_to %s" % payload["counts"]["tips_by_applies_to"])
    print("pages without tips: %s" % payload["counts"]["concept_pages_without_tips"])
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="GURU FILE V28 tip extractor (deterministic)")
    ap.add_argument("--check", action="store_true", help="verify the artifacts without writing")
    args = ap.parse_args()
    raise SystemExit(check() if args.check else write())
