#!/usr/bin/env python3
"""One-off 2026-10-04: S-38 -> BLOCKED (external wait) + DEC-077 + review doc F/G + worklog row."""
import json
import datetime

NL = chr(10)

# ---------- 1) graph: S-38 -> BLOCKED with a precise wait note ----------
gp = 'design/build_graph_spec_v1.json'
g = json.load(open(gp, encoding='utf-8'))
for n in g['nodes']:
    if n.get('id') == 'S-38':
        n['status'] = 'BLOCKED'
        block = ('BLOCKED 2026-10-04 (external-data wait): mechanics parts 1+2 landed and cold-reviewed '
                 '(design/S38_SOURCE_REVIEW_2026-10-04.md F; staging hermes01+hermes02; probe 0 fails; canonical byte-identical). '
                 'Remaining acceptance = result interactions against ADMITTED data, needs a dated futures universe + complete 15-min candles (S-39 admission). '
                 'Do not rebuild or re-review before that admission.')
        n['note'] = (n.get('note', '') + ' | ' + block).strip(' |')
        n['status_changed'] = {'at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
                               'by': 'hermes-receiving-agent', 'to': 'BLOCKED'}
        print('S-38 -> BLOCKED')
json.dump(g, open(gp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('graph saved; BLOCKED count =', sum(1 for x in g['nodes'] if x.get('status') == 'BLOCKED'))

# ---------- 2) DEC-077 ----------
dp = 'design/AUTONOMOUS_DECISIONS_2026-09-29.md'
d = open(dp, encoding='utf-8').read().rstrip()
dec = NL.join([
    '',
    '### DEC-077 - S-38 posture: mechanics landed, real-data acceptance deferred (external wait)',
    '',
    '- **Date:** 2026-10-04 ~04:xx IST. **Actor:** receiving agent (owner-adjudicated).',
    '- **Evidence:** `design/S38_SOURCE_REVIEW_2026-10-04.md` section F - two protected staging builds (hermes01 35,087,455 B; hermes02 35,089,649 B), cold probe 0 failures/0 console/0 page errors/0 remote on both; drawer/watch/sort interactions real; vision checks before/after CSS round; canonical artifacts byte-identical pre/post (sha256 sets).',
    '- **Decision:** S-38 -> BLOCKED (external-data wait): result interactions require an admitted dated futures universe + complete 15-min candles per S-39. No DONE; no fabricated parity; mechanics+disabled-state evidence stands.',
    '- **Continue:** per handoff "continue unrelated eligible nodes" - loop re-picks past S-38.',
])
open(dp, 'w', encoding='utf-8', newline='').write(d + NL + dec)
print('DEC-077 appended')

# ---------- 3) review doc: sections F + G ----------
rp = 'design/S38_SOURCE_REVIEW_2026-10-04.md'
r = open(rp, encoding='utf-8').read().rstrip()
sec = NL.join([
    '',
    '## F. Build + cold-review evidence (2026-10-04)',
    '',
    '- Two PROTECTED staging builds (both `--no-history --no-persist`, input `sec_bhavdata_full_02102026.csv` sha `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336` verified before each):',
    '  - `views/staging/s38_screener_review_20261004_hermes01.html` - 35,087,455 B (pre-CSS-round evidence);',
    '  - `views/staging/s38_screener_review_20261004_hermes02.html` - 35,089,649 B (current candidate; +2,194 B CSS/JS round).',
    '- Probe `tools/s38_cold_review.cjs` (197 lines, codex-runtime node + playwright): both artifacts **0 failures / 0 console errors / 0 page errors / 0 remote requests**. Cases: disabled cold state (visible, exact not-a-zero-match disclaimer, 0 tables/0 buttons in-product); labeled-fixture remount -> 5 rows = 5 cards, counts line exact (`matched 3 / not matched 1 / unavailable 1 / error 0 / evaluated 4 of 5`); typed sort asc `[TARSONS, MOREPENLAB, MOLBIO, MOLBIO, POLYMED]` / desc `[MOLBIO, MOLBIO, MOREPENLAB, TARSONS, POLYMED]` (null last both ways); detail click -> existing drawer OPEN on real symbol MOLBIO; watch add `[TARSONS]` -> remove `[]`; 1280x800 fit with 0 px overflow.',
    '- Vision round 1 flagged the results block as unstyled (run-together chips, no rules, raw buttons, left-flushed numbers) and a disabled-copy/results contradiction. Fix round: results-block CSS family (`.sc-results/.sc-cards/.sc-table/.sc-sort/.sc-num/.sc-watch/.sc-results-note`) in `ui/css/app.css`; `ui/js/screener.js` numeric cell class + suppress the two disabled-only copy lines when a result is mounted. Vision round 2 (hermes02 shots, `views/audit/s38/`): chips = separate pills; heavy rule + row hairlines; C63 right-aligned monospace; sort arrow indicator; compact Watch buttons; laptop width clean.',
    '- Canonical protection: `preflight_hashes_before.txt` vs `..._after.txt` vs `..._after2.txt` - **byte-identical** (newest `market_map_2026-*.html`, `track_record.json/_gz`, `focus_zone_log.jsonl`, `run_live.py`, `ui/js/levels.js`, frozen input CSV).',
    '- Known, non-blocking notes: fixture intentionally duplicates MOLBIO (duplicate-identity case); `Shortlist` header left vs Watch right (cosmetic); unavailable rows keep enabled Watch (intended - same shortlist act for every evaluated name); `C63 %` header spacing.',
    '',
    '## G. Posture',
    '',
    'S-38 -> **BLOCKED (external-data wait)** per DEC-077. Mechanics parts 1+2 are landed with cold-review evidence; result-interaction acceptance against admitted data waits on S-39 (dated futures universe + complete 15-min candles). No DONE recorded; no fixtures in product artifacts.',
])
open(rp, 'w', encoding='utf-8', newline='').write(r + NL + sec)
print('review doc F+G appended')

# ---------- 4) worklog row (clone last row shape) ----------
wp = 'design/MODEL_WORK_LOG.jsonl'
lines = open(wp, encoding='utf-8').read().rstrip().split(NL)
tpl = json.loads(lines[-1])
row = dict(tpl)
row.update({
    'id': 'attr-satmaps-s38-coldreview-20261004-001',
    'wave': 'build-graph round 36',
    'deliverable': 'S-38 cold-review cycle: two protected staging builds (hermes01/hermes02), cold-review probe (disabled + labeled-fixture interactions), vision-verified CSS round, canonical byte-identical; node -> BLOCKED(external wait) per DEC-077',
    'role': 'receiving agent (owner-adjudicated)',
    'scope': 'S-38 screener results mechanics + disabled-state evidence; no product data introduced',
    'files': ['tools/s38_cold_review.cjs', 'ui/js/screener.js', 'ui/css/app.css',
              'views/staging/s38_screener_review_20261004_hermes01.html',
              'views/staging/s38_screener_review_20261004_hermes02.html',
              'views/audit/s38/caseA_screener_1600.png', 'views/audit/s38/caseB_results_1600.png',
              'views/audit/s38/caseB_sorted_1600.png', 'views/audit/s38/caseB_detail_1600.png',
              'views/audit/s38/caseC_results_1280.png', 'design/S38_SOURCE_REVIEW_2026-10-04.md'],
    'status': 'delivered; node BLOCKED (external-data wait S-39)',
    'verification_status': 'verified',
    'verification': 'probe 0 failures both artifacts; vision round-1 -> CSS fix -> vision round-2 pass; canonical sha256 sets byte-identical; frozen input sha checked',
    'notes_limitations': 'result interactions exercised via runtime-mounted LABELED fixture only; real-data acceptance deferred to S-39; fixture duplicate row intentional; minor cosmetics kept (Shortlist header alignment, C63 % spacing)',
    'completion_report': 'design/S38_SOURCE_REVIEW_2026-10-04.md',
    'completion_report_section': 'F+G',
    'date': '2026-10-04',
})
open(wp, 'a', encoding='utf-8', newline='').write(json.dumps(row, ensure_ascii=False) + NL)
print('worklog row appended:', row['id'])
