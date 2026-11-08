# Advisor integration trace — 2026-10-28

## Current shape

- `web/tools/advisor_analysis.py:1-4,113-121` explicitly treats the local engine as authoritative; builds a deterministic request, never calls an LLM in `build_request`. It requires matching `session` across `setups`, `readings`, `today_slice`, `ep`, `ipo`; mismatch makes request stale (`:113-123`).
- Stock input is existing setup records only: READY+eligible or WATCH+quality eligible, plus explicit PETRONET/SYRMA review examples (`:41-45,145-153`). Each record includes shared decision/reasons, specialist fields, readings, daily metrics, EP/IPO events, input mode and evidence refs (`:48-75`). The daily row key is now correctly `s` (`:51-53`). The model response keys are limited to requested stocks/themes; this cannot add arbitrary symbols (`:208-249`).
- Theme input selects top five on 1M turnover-weighted return when available; otherwise 1M median, then adds groups attached to eligible stocks and owner examples (`:77-110,157-177`). Request has finite metrics and explicit safety instructions (`:179-197`).
- Images are optional manifest rows, accepted only for 1W/1D/4H/1H/15M with current session, timezone capture, existing path and verified SHA256 (`:23,126-143`). Per entity `inputMode` becomes `chart-reviewed` only with images; themes are always `metric-only` (`:55-58,101-110`). Current saved request has 0 charts and all 573 entities metric-only.

## Response and execution

- Contract: JSON `inputId`, maps `stocks` and `themes`; every requested entity must return `summary`, `thesis`, evidence/conflict/missing-confirmation/next-check string arrays, allowed `timeframes`, and entity-specific `evidenceRefs`. Keys must match exactly; timeframe claims need matching image evidence; field lengths capped (`:208-249,307-308`). Imported outputs are stamped with model/runner/session/generation/input id and `uncalibrated=true`, `notAnOrder=true` (`:252-270`). Request and sources/images are revalidated before run/import (`:273-280,327-334`).
- Mechanics: `--prepare` writes request plus `pending` output and no model call (`:311-326`). `--run` invokes local Pi CLI with model default `xai/grok-4.7`, disables tools/extensions/MCP/skills, attaches images as CLI `@path`, parses JSON, validates and saves (`:338-359`). `--import RESPONSE.json` validates a separate response (`:327-336`). I did not call the provider.
- Nightly `web/tools/refresh_all.py:338-344` runs only `advisor_analysis.py --prepare`; nonfatal. Comment explicitly says legacy `advisor_pi.py` is no longer part of refresh. Saved files currently say request `ready`, analysis `pending`, session `2026-10-27`, 398 stock keys + 175 theme keys, 0 chart attachments, all metric-only. Thus no current response is shown.
- `advisor.tsx:57-93` reads `/data/advisor_analysis.json`, session-gates ready/pending/stale, renders a collapsible AI section. Embedded in Setups Focus (`focus.tsx:134`), Today (`TodayScreen.tsx:701`), and edge drawer (`EdgeDrawer.tsx:269`); theme counterpart at `advisor.tsx:349`.

## Decision scope / reuse

- It reasons over records already admitted by deterministic setup rules; does not create/rank independent stock candidates. Top-five theme selection is deterministic in request builder. Prompt preserves shared state and prohibits promotion of non-READY names/orders (`advisor_analysis.py:179-197,307-308`).
- Minimal reuse for nightly reasoning: keep current pre-request boundary after final stamped scans; widen the input builder to a deterministic, timestamp-bound pool of candidate/mover records, preserving existing decision fields and a `reviewOnly`/eligibility flag; allow the model to compare/rank only those supplied keys and return cited thesis/conflict/next-check fields; keep output advisory and deterministic engine authority unchanged. Current refresh supplies no chart manifest, so this is metric-only unless an upstream chart capture manifest is added.

## Harness/docs

Hermes `satmaps-nightly` calls `run_nightly.ps1` through `satmaps_nightly.py` (`design/AUTONOMOUS_DECISIONS_2026-09-29.md:958-963`); refresh's advisor hook remains prepare-only. No advisor-specific Hermes/OpenClaw response harness found. `docs/TECHNICAL_SPECIFICATION_2026-10-14.md:528-542` is older; current source above governs.

**Certain:** The request/UI protocol exists, but saved output is pending. It is a post-selection explainer, not an AI shortlist generator.

## 28-Oct call-sheet comparison

The loaded `web/public/data/advisor_analysis_request.json` has session 2026-10-27, status ready, 398 stock keys and `sourceMeta.chartCount=0` (`request.charts` length 0). Saved `web/public/data/advisor_analysis.json` is pending for that same session with empty stocks/themes: no generated analysis is currently available. Comparing the 11 symbols in `design/trade_plan_2026-10-28/calls_2026-10-28.json` against the request stock-key set: **HINDUNILVR is included; DRREDDY, GANDHAR, LTTS, HINDPETRO, GICRE, ATHERENERG, ONESOURCE, PVRINOX, EMKAY, UNITDSPR are absent.** Thus current advisor coverage is partial for the manual call sheet, even though the request contains 398 other setup-derived stock records.

Contract scope is precise: `validate_response` rejects extra entity keys (`:207-213`) and requires response keys equal the complete requested key set (`:247-249`); it cannot introduce any of those ten absent symbols. It checks shape, references, timeframes and lengths, not truth or selection eligibility. The `PROMPT` says keep selection separate, never promote non-READY shared decisions, no orders (`:307-308`); output schema has only narrative fields plus provenance, no rank/status/action field (`:252-270`). There is no code path here that changes shared selection. Review-only examples can be discussed but must not be promoted.
