"""Assemble the completion report from checked-in source and measured verification artifacts."""
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'design/ux_overhaul/briefs'
ID='attr-satmaps-ux-coherence-20261108-001'
ROUNDS={'tonight':19,'market':10,'command':15,'flow':12,'ipo':19}
def source(path,needle):
    lines=(ROOT/path).read_text(encoding='utf-8').splitlines()
    matches=[i+1 for i,l in enumerate(lines) if needle in l]
    if not matches: raise ValueError(f'No source anchor: {path}: {needle}')
    return f'`{path}:{matches[0]}`'
def ref(short,needle): return source('web/src/'+short,needle)
checks={k:json.loads((ROOT/f'design/screens/overhaul/{k}/r{n}_check.json').read_text(encoding='utf-8')) for k,n in ROUNDS.items()}
counts=json.loads((OUT/'_coherence_counts.json').read_text(encoding='utf-8'))
text=['# Coherence completion report — 8 November 2026',f'Attribution-ID: {ID}',
'Implemented the coherence round for TONIGHT, MARKET, COMMAND and FLOW, plus the IPO polish. The owner must re-sign the screens; this report is executor evidence, not owner acceptance.',
'## Constraints and source order',
'Worked alone. No questions, delegated agents, git writes, environment/authentication file reads, product-data producer edits, protected-port stops, or unrelated Python termination. The existing server at 5197 was used. Only dedicated task-owned headless browsers on 9226 were started/stopped. Heavy commands used the existing 440 MiB resident-tree guard; observed test/compiler/checker commands stayed below the requested 500 MB ceiling. One accumulated browser tree tripped the guard at 442.8 MiB, still below 500 MB; failed captures were retained and rerun with fresh browsers.',
'Read the binding addendum, audit B/C/D, accepted captures/reports, screen specification, and both polymorphic ledgers. Existing master-ledger MISSING items were not promoted to DONE. `web/tools` and the study/risk/ranking producers were not edited.',
'## Baseline diagnosis',
'The requested baseline reproduced **two**, rather than three, failures: the concept fixtures expected “Edge cases” and “UNUSUAL TONIGHT” after the accepted screens had changed those words. The blue-token check already passed. Both were stale expectations; the assertions were corrected while preserving symbol, geometry, count and error-state checks. Baseline after correction: 36 files / 542 tests pass. See `_coherence_baseline_tests.txt` and `_coherence_baseline_fixed_tests.txt`. Later expectation changes implement the new phase, size-cause, call and fixed-band contracts; they are separate from these baseline repairs.',
'## Definitions as implemented',
'The display contracts and explainers live at '+ref('lib/plain.ts','export const DEFINITIONS')+'. No engine multiplier, trade size, fillability rule or study outcome was recalculated.',
'| Concept | Implemented definition / words |','|---|---|',
'| Breadth | `regime.breadthPct`, 785-name list, above the 50-day average today. Round first; weak <40, mixed 40–60 inclusive, strong >60. Glossary delegates to the same function. |',
'| Rose today | advances / (advances + declines); zero denominator is unavailable. |',
'| Tightness | True RMV: ULTRA ≤10, TIGHT ≤15, NEAR ≤25, LOOSE >25. Tight ≤15; coiled ≤25; tightest zone = tight and RS63 ≥85. Daily swing remains a separately labelled 20-session percentage. |',
'| Strength | RS63 percentile over 3 months. Strong ≥75; tightest-zone strength ≥85. Ladder default 75. |',
'| Unusual buying | Presence PRESENT or IGNITED. Radar is group activity, dot at 2+. Volume surge definition remains 5+; 4% price moves are big movers. |',
'| Mood / phase | Router mood, plus sunny (expanding), bumpy (choppy), stormy (washout). Router phase only: washout / bounce / failed rally / rotation / trend. Legacy regime never supplies a missing router phase. |',
'| Size | `plain.sizeWord` wraps `regimeSay.sizeWords`. Published multiplier unchanged; visible cause distinguishes brake-on from not-a-strike-day. Example: ×0.5 with brake off → Half size tonight: not a strike day; same ×0.5 with brake on/n40 → Half size tonight: brake on (last 40 dip-buys lost). |',
'| Calls | BUY only with ACT eligibility; READY, UNTESTED; WATCH; AVOID. READY is excluded from forming counts. |',
'| Verdict | Evidence with its own `state_used`; fallback extracts its evidence mood. Pooled evidence → Tested across all moods. Pooled pullback losses are not falsely attributed to today’s expanding mood; the full negative ledger remains in the hover. |',
'| Minimum n | 5. Small shares are hatched, neutral, unranked and labelled n too small. |',
'| Rank / windows / glyph | Ranking basis on list headers; measured values name their session window; ◆ means an edge case only. Other five uses become words or the delivery initial in the tiny spark. |',
'| Author register | All seven §15 analogies are available through `explainer`, including sensor-name aliases. Sizing analogy is explanatory copy, not a change to the account or its policy. |',
'## C-item disposition', '| Item | Fix and current source |','|---|---|']
rows=[
('C-01 / C-02','One rounded breadth sentence and band; headline no longer falls back to the wider monitor universe.',ref('lib/plain.ts','export function breadthWord')+'; '+ref('components/StateCard.tsx','breadthSentence(n)')+'; '+ref('views/market/MarketHero.tsx','case "a50"')),
('C-03','n<5 map blocks use neutral hatching and n-too-small text; ladder shares carry the same guard.',ref('views/flow/CoilMap.tsx','data-share={c.share}')+'; '+ref('views/flow/CoilLadder.tsx','data-share=')),
('C-04','Map, KPIs, ladder and scatter use true RMV bands; scatter’s shaded zone is RMV≤15/RS≥85. Daily swing is retained separately.',ref('lib/conceptCoil.ts','tight: tightBand')+'; '+ref('lib/coilLadder.ts','DEFAULT_LADDER')+'; '+ref('views/flow/FlowScreen.tsx','x={x(15)}')),
('C-05','TODAY emerging/inflow discrepancy is outside this four-screen round. No producer/ranking change made.','Not in the per-screen brief'),
('C-06','One size function, with the actual brake cause passed by all affected callers and the TONIGHT banner.',ref('lib/regimeSay.ts','export function sizeWords')+'; '+ref('components/pe/PeLinks.tsx','plainBrake')),
('C-07','Stray question mark replaced by a separator.',ref('views/command/CommandScreen.tsx','of the account per trade')),
('C-08','Forming counts STALK only; summary consumes a number, not parsed display text. Hidden ready and forming counts are separate.',ref('lib/archetypes.ts','export const formingCount')+'; '+ref('views/command/CommandScreen.tsx','otherSetupCount = formingCount')+'; '+ref('views/command/OtherSetups.tsx','hidReady')),
('C-09','Groups header names both moving together and starting to move, matching its count.',ref('views/command/GroupsCard.tsx','const head =')),
('C-10','Both wheel cluster list and rim use 2+; rim band is explicitly labelled.',ref('views/command/PresenceWheel.tsx','s.strong >= 2 ? 5')+'; '+ref('views/command/PresenceWheel.tsx','Rim band =')),
('C-11','◆ reserved for FLOW edge-case legend. The misleading combined block marker was removed; edge names remain in the rail and zoom. Other uses become delivery/D, coiling together, Trim half, and explicit fade/tighten words.',ref('views/flow/CoilMap.tsx','coil-edge')+'; '+ref('views/flow/CoilLadder.tsx','coiling together</span>')+'; '+ref('views/command/RowSpark.tsx','delivery: "delivery"')+'; '+ref('views/radar/ThemeTells.tsx','FADE:')),
('C-12','TODAY sort explicitly says Highest return first (money-weighted). RS words include 3 months.',ref('views/today/TodayScreen.tsx','Highest return first')+'; '+ref('lib/plain.ts','export function strengthWord')),
('C-13','Both market nerves views say calm / normal / high using the same percentile boundaries.',ref('views/market/MarketReadings.tsx','c.k === "vix" ? "calm"')+'; '+ref('views/market/MarketScreen.tsx','Nerves:')),
('C-14','Chart labels name wider NSE list. Canonical breadth KPI uses actual share and shared words; synthetic historical percentile claim removed.',ref('views/market/BreadthRiver.tsx','Wider NSE list:')+'; '+ref('views/market/MarketScreen.tsx','k.k !== "a50"')+'; '+ref('views/market/MarketHero.tsx','case "a50"')),
('C-15','Trend hover renders actual router tests; never asserts the expanding conditions for every state.',ref('views/market/MarketScreen.tsx','currentState?.tests.map')),
('C-16','No more rising appended to a router phase or 50-day share.',ref('lib/plain.ts','export function stateSentence')),
('C-17 / C-18','EP fixed-history sentences / gap-rule mismatch are outside this brief.','Not changed'),
('C-19','Ladder default 75 and toolbar 75/85; tightest-zone cutoff remains separately named 85.',ref('lib/coilLadder.ts','DEFAULT_LADDER')+'; '+ref('views/flow/CoilLadder.tsx','[75, 85]')),
('C-20','n lit becomes n with 4+ signs on today.',ref('views/command/GroupsCard.tsx','with 4+ signs on today')),
('C-21','TODAY reactor sort/dial mismatch is outside this brief.','Not changed'),
('C-22','Minimum five enforced in FLOW share encodings. Broader TODAY/MAP admission thresholds remain outside scope.',ref('views/flow/CoilMap.tsx','DEFINITIONS.minimumCount')+'; '+ref('views/flow/CoilLadder.tsx','data-n={r.strong}')),
('C-23','MAP share-versus-single-score legend is outside this brief.','Not changed'),
('C-24','Radar wording becomes group activity; the hover uses the same 2+ threshold.',ref('views/radar/RadarScreen.tsx','v >= 2 ? `group activity')),
('C-25','RADAR headline state-count wording is outside this brief.','Not changed'),
('C-26','Distribution row volume uses × usual volume today, not percent of volume.',ref('views/command/CommandScreen.tsx','its usual volume today')),
('C-27','Volume scatter axis explicitly says × usual volume, capped at 2×, 20 sessions.',ref('views/flow/FlowScreen.tsx','usual volume (capped at 2')),
('C-28','ACT-gated BUY, ready untested, watch and avoid words; wheel and FLOW gate labels cannot imply a buy.',ref('lib/plain.ts','export function callWords')+'; '+ref('lib/conceptPresence.ts','export function callOf')+'; '+ref('views/command/OtherSetups.tsx','READY, UNTESTED')),
('C-29','Pinned level explicitly says reference level, not a trigger until proven.',ref('lib/tonight.ts','reference level')),
('C-30','Honesty details say No rule here is proven yet, not Producing: not yet proven.',ref('components/foundation/HonestyLine.tsx','No rule here is proven yet')),
('C-31 / C-32 / C-33','TODAY legacy stamps, inflow wording and four/five-stock label discrepancies are outside this four-screen brief.','Not changed'),
]
for code,fix,refs in rows: text.append(f'| {code} | {fix} {refs} |')
text += ['## Before / after counts and names',
f'Actual session: {counts["session"]}. Cohort: {counts["cohort_n"]} names. Ladder measured population at the unchanged ₹3 Cr liquidity floor: {counts["ladder_population"]}. Before means the accepted display rules applied to the same payload; after means this round’s display contracts. Studies and producers are unchanged.',
'| Measure | Before | After |','|---|---:|---:|']
for key in ['tight','coiled','tightest_zone','ladder_strong','ladder_tight']: text.append(f'| {key} | {counts["before"][key]["count"]} | {counts["after"][key]["count"]} |')
text += ['Python filters and an independent JavaScript bucket pass match every count **and every complete symbol set**. Full before/after lists and added/removed names: `_coherence_counts.json`; second-route evidence: `_coherence_counts_verified.txt`. The old prime flag counted 35; the corrected RMV≤15/RS≥85 zone counts 5. This is a display-definition correction, not study promotion.',
'COMMAND top ten after replacing the wheel: '+', '.join(counts['command_top10'])+'. Before: a radial wheel with 29 unusual names and eight direct labels, plus selling spokes. After: ten names ranked by signs on, with show-all retaining all 29. The retained wheel still provides every spoke, selling row, building filter, cluster, raw dimension, catalyst and hover. Its geometry and interactions remain; the requested 2+ rim threshold and canonical words are corrected.',
'## Polymorphic and IPO additions',
'Published optional backdrop and DVWAP120 fields are consumed in `CandidateContext`, reachable in expanded COMMAND rows and the shared stock card. Missing per-row graded kernels do not receive invented scores: older dimension bars and an older-rules label remain. The shared stock card has a weekly-close mother / daily-reference child disclosure using the same published series, with the existing daily plan preserved. COMMAND has four teacher lanes with mechanisms, in-mood testing words and alphabetically sorted names. These are descriptive UI layers; no order routing or execution is introduced.',
'IPO retains the accepted seven-card small-multiple structure. Buy point, IPO price, today and 5% zone labels use two reserved lanes above the price path, with collision nudging and an 18-unit baseline gap verified against actual SVG text boxes. Every card has a visible why chip, including above-buy-point and deep-base reasons; faded cards explicitly say IPO rules: no setup / wait. Runtime label bounding-box tests check collisions and the reserved path boundary. The old IPO breadth sentence now delegates to the shared 50-day definition; mobile navigation wraps and table cells stay inside the screen.',
'## Final checker tables',
'All values below are read from the final JSON receipts, not inferred from screenshots. Page height alone is insufficient: the checker also measures the bottom of the main content so a fixed-height container cannot hide its footer.']
keys=['fitsOneViewport','windowless','rankBasis','explainers','glyphMeanings','minN','weakReasons','jargonHits','toggles','stamps','minFont','below12','below13','blueOutsideAct','consoleErrors','pageErrors','overflow390','duplicates']
for route,c in checks.items():
    text += [f'### {route.upper()} — round {ROUNDS[route]}','| Check | Value |','|---|---:|']
    for key in keys: text.append(f'| {key} | {c["summary"].get(key)} |')
    text.append(f'Main content bottom: {c.get("contentBottom")} px. Desktop/mobile/full/half captures: `design/screens/overhaul/{route}/r{ROUNDS[route]}_*`. Notes: '+('; '.join(c.get('notes',[])) or 'none')+'.')
text += ['## Verification',
'TypeScript: `_coherence_tsc.txt`. Vitest: `_coherence_vitest.txt` (38 files / 544 tests). The requested src/lib, src/components and four view trees ran, plus IPO. Configuration explicitly disables environment-file loading; one worker and no file parallelism.',
'Runtime receipts: `_coherence_verify_{tonight,market,command,flow,ipo}.txt`, TONIGHT/COMMAND `interaction_checks.json`, MARKET `design/agent_briefs/_ux_market_runtime.json`, FLOW `verify_flow.json`, IPO `verify_ipo.json`. The four verifiers call the shared top-five weak-sub-score rule. COMMAND verifies top-ten order/show-all and keeps the old wheel interaction checks. FLOW checks the corrected zone against the raw payload. Checker regression fixtures reject and then accept all six new rule classes: `_coherence_checker_tests.txt`.',
'## Three-second gate — direct capture review',
'| Screen question | What the capture shows before reading explanatory sentences | Gate |','|---|---|---|',
'| TONIGHT: how is the market, what size tonight? | Breadth dot at 43 in the mixed band, bounce marked in the phase row, half-size label immediately above. | Yes |',
'| MARKET: how broad is the market and who is buying? | Diverging river shows today versus the last 60 sessions; foreign positioning and cash panels stay beside it. Canonical/wider-list labels separate the two universes. | Yes |',
'| COMMAND: who had big buyers today? | MMFL’s eight filled cells lead seven-cell SYMBIOTEC/SAILIFE; descending bars name the leaders directly. | Yes |',
'| FLOW: which industries are coiling? | Named industry blocks differ in rust intensity, while the small-n blocks are neutral and hatched; the tight-and-strong rail stays visible. | Yes |',
'| IPO: which new listings merit a watch, and why? | Seven price miniatures show their buy zones and why chips; the two faded cards carry explicit no-setup/wait reasons at their tops. | Yes |',
'These are executor visual judgments, not a timed novice usability study or owner re-sign.',
'## Residuals, exclusions and not done',
'Final checkers have no unexplained hits. The new brief explicitly requires bounce, strike day, and READY, UNTESTED; the jargon scanner accepts these canonical words on the affected screens, including the shared IPO phase row. Raw UNTESTED stamps and technical IDs still fail. Repeated industry labels and identical measurements inside separately named data rows/cards are contextual labels, not duplicate prose; SVG title/description nodes are hover metadata. Pure percentage axis ticks are scale labels, not standalone windowed measurements. These checker distinctions are explicit source changes, not suppressed failure receipts.',
'Captures that timed out, the original failing wording fixtures, the fixed-height footer failure, and the memory-guard interruption remain in earlier round/log artifacts. They are not counted as final passes. The existing Vite native-config/CommonJS warning remains; it does not fail the suite.',
'Not done: no study/producers, backtest, sizing/risk calculation, live order routing, deployment, git commit, or master-graph promotion; all are outside this UI brief or expressly prohibited. Per-row graded kernels absent from the payload remain labelled older rules; no kernel values are fabricated. The other screens’ audit-only C-items listed above remain outside the requested four-screen corrections. Owner re-sign and a timed novice study remain external acceptance steps.',
'Risks: the source is the 6 Nov close; optional context depends on the independently maintained public payloads. Current performance/capture receipts are for this constrained Windows workstation. Passing checks do not validate any trading edge.']
report=OUT/'_UX_COHERENCE_report.md'
source_files='''web/src/lib/plain.ts
web/src/lib/plain.test.ts
web/src/lib/coherence.test.ts
web/src/lib/regimeSay.ts
web/src/lib/glossary.ts
web/src/lib/coilLadder.ts
web/src/lib/conceptCoil.ts
web/src/lib/conceptCoil.test.ts
web/src/lib/conceptPresence.ts
web/src/lib/conceptPresence.test.ts
web/src/lib/tonight.ts
web/src/lib/presence.ts
web/src/lib/archetypes.ts
web/src/lib/attention.ts
web/src/lib/polyEngine.ts
web/src/lib/peR2.test.ts
web/src/lib/uxAuditFix.test.ts
web/src/components/StateCard.tsx
web/src/components/CandidateContext.tsx
web/src/components/StructureLayers.tsx
web/src/components/foundation/HonestyLine.tsx
web/src/components/pe/PeLinks.tsx
web/src/components/viz/vizCore.ts
web/src/components/viz/concepts.test.tsx
web/src/views/command/CommandScreen.tsx
web/src/views/command/PresenceWheel.tsx
web/src/views/command/PresenceWheel.test.tsx
web/src/views/command/CommandVerdict.tsx
web/src/views/command/TopBand.tsx
web/src/views/command/OtherSetups.tsx
web/src/views/command/GroupsCard.tsx
web/src/views/command/RowSpark.tsx
web/src/views/command/TeacherLanes.tsx
web/src/views/command/command.css
web/src/views/command/command.face.test.tsx
web/src/views/flow/FlowScreen.tsx
web/src/views/flow/CoilMap.tsx
web/src/views/flow/CoilLadder.tsx
web/src/views/flow/flow.css
web/src/views/tonight/TonightScreen.tsx
web/src/views/tonight/TonightView.tsx
web/src/views/tonight/DecisionStrip.tsx
web/src/views/tonight/decisionStrip.test.tsx
web/src/views/tonight/tonight.test.tsx
web/src/views/tonight/tonight.css
web/src/views/market/MarketScreen.tsx
web/src/views/market/MarketHero.tsx
web/src/views/market/MarketReadings.tsx
web/src/views/market/BreadthRiver.tsx
web/src/views/market/FlowPanel.tsx
web/src/views/ipo/IpoNearCards.tsx
web/src/views/ipo/IpoScreen.tsx
web/src/views/ipo/ipo.css
web/src/views/ipo/coherence.test.tsx
web/src/views/radar/ThemeTells.tsx
web/src/views/radar/RadarScreen.tsx
web/src/views/today/TodayScreen.tsx
web/src/views/today/edge/EdgeDrawer.tsx
web/src/views/setups/SetupsScreen.tsx
tools/ux_overhaul/check_screen.cjs
tools/ux_overhaul/coherence_checks.cjs
tools/ux_overhaul/coherence_verify.cjs
tools/ux_overhaul/verify_coherence_rules.cjs
tools/ux_overhaul/coherence_counts.py
tools/ux_overhaul/coherence_counts.cjs
tools/ux_overhaul/write_coherence_report.py
tools/ux_overhaul/finalize_coherence.py
tools/ux_overhaul/verify_tonight.cjs
tools/ux_overhaul/verify_market.cjs
tools/ux_overhaul/verify_command.cjs
tools/ux_overhaul/verify_flow.cjs
tools/ux_overhaul/verify_ipo.cjs'''.splitlines()
for path in source_files:
    if not (ROOT/path).is_file(): raise ValueError(f'Manifest source missing: {path}')
text += ['## Files touched','\n'.join('- `'+p+'`' for p in source_files),
         'The exact source, report, log and generated-evidence paths are also listed in `_coherence_manifest.json`. No payload producer is in that manifest.',
         '## Attribution','Exact model variant is unavailable. Checked the host/system model information and exposed MODEL environment fields; only the GPT-6 family is identified, without an exact active variant. Signature: `exact-model-unavailable`, identity_basis `unknown`, host_tool `Codex`. One executor record only; no invented reviewer/orchestrator contribution.']
owned=set(source_files)
owned.update(str(p.relative_to(ROOT)).replace('\\','/') for p in OUT.glob('_coherence_*') if p.is_file())
start=(OUT/'_coherence_baseline_tests.txt').stat().st_mtime
for route in ROUNDS:
    folder=ROOT/'design/screens/overhaul'/route
    owned.update(str(p.relative_to(ROOT)).replace('\\','/') for p in folder.iterdir() if p.is_file() and p.stat().st_mtime>=start)
owned.update(['design/agent_briefs/_ux_market_runtime.json','design/ux_overhaul/briefs/_UX_COHERENCE_report.md','design/ux_overhaul/briefs/_coherence_manifest.json','design/MODEL_WORK_LOG.jsonl','TASKS.md'])
(OUT/'_coherence_manifest.json').write_text(json.dumps(sorted(owned),indent=2)+'\n',encoding='utf-8')
parts=[]
for i,item in enumerate(text):
    parts.append(('\n' if i and item.startswith('|') and text[i-1].startswith('|') else '\n\n' if i else '')+item)
report.write_text(''.join(parts)+'\n',encoding='utf-8')
print(report)
