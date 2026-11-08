# mini-Jev — typed decisions for orchestration gates

Local implementation of the "Jev" idea (state + typed questions -> probability-scored labels)
against **OpenCode Go** (owner's subscription), with a local `simple-jev` backend planned as
offline fallback.

## Files
- `minijev.py` — client. `ask(state, question, backend="opencode-go")`.
  - Question types: `choice` (labels), `score` (ordered rubric -> expected index), `noul` (P(yes)).
  - Answers are letter-coded (A/B/C) and scored from **token logprobs at the answer position**
    (top_logprobs over the letter tokens), then mapped back to labels.
  - `deepseek-v4.1-flash` is a *reasoning* model on the relay: the relay returns logprobs under
    `logprobs.reasoning_content`; we prefer the `content` channel and scan after the last
    `ANSWER` marker. `max_tokens=500` gives the thinking room to finish before the answer line.
- `calibrate.py` — fixture runner: hit-rate by confidence bucket; writes
  `design/data/minijev_calibration.json`.
- `packs/triage_v1.json` — 12 known-answer fixtures drawn from real orchestration events
  (stdin-tty quirk, byte-identical builds, claim-vs-evidence, file ownership, design severity,
  provenance attribution).

## Usage
```bash
python tools/minijev/minijev.py "<state>" "<question>"        # smoke
python tools/minijev/calibrate.py [packs/other.json]          # calibration
```
Key resolution (never printed): `OPENCODE_GO_API_KEY` env -> hermes `.env` -> opencode CLI auth.
Relay requirements (learned the hard way): browser-like User-Agent (Cloudflare 1010 otherwise),
`HTTP-Referer`/`X-Title` attribution, and an opaque `x-opencode-session` header.

## Calibration status — 2026-09-21 (v1 pack, n=12)
- Run history: 4/12 (harness bugs) -> 11/12 -> 10/12. Harness fixes: multi-token labels split by
  the tokenizer (fixed via letter coding); thinking consuming the token budget (fixed via 500).
- **Objective items (n=8): 8/8 across runs** — byte compare, evidence-claims, ownership,
  provenance. **Judgment items (n=4): 2-3/4**, and errors arrive at conf ~0.98.
- **VERDICT UPDATE — live pack (n=10, real current build material, ground truths verified against disk, 2026-09-21): 10/10 (100%)** in the >=0.9 bucket — parallel-agent scope audits, claim-vs-disk checks, review severity pre-sort, builder-guard safety, shortfall-honesty. Clears the predeclared bar on this pack.
- Failure mode to respect: overconfidence on wrong judgment calls (v1 pack). Operating rule: **pre-screen + escalate; never auto-accept**; packs are orchestrator-authored and still small.

## Next steps (when picked up)
1. Grow the pack to n>=30, including harder/subtler cases and adversarial near-misses.
2. Compare the local backend: `vendor/simple-jev` hf_server (prefill-logits scoring, no thinking
   channel) with Qwen3.5-0.8B (HF: confirmed available) — likely cleaner for this exact duty.
3. Cross-check scorer: regex the content text for the ANSWER line as a second vote; log when the
   logprob-scorer and regex disagree.
