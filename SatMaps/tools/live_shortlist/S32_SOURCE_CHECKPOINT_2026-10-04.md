Attribution-ID: attr-satmaps-s32-sampled-analytics-20261004-001

# S32 sampled analytics source checkpoint

Status: stable source/test packet for independent review; no product build or cold-browser acceptance was run.

Changed source and test files:

- `tools/live_shortlist/analytics.py`: peer raw-price changes require matching explicit units and acceptable start/latest timestamp skew; verified volume unit is returned; same-time duplicate polls do not advance a sample, while conflicting quote/volume values are refused. Shared session rows deduplicate identical polls and fail closed on contradictory same-time values for health, giveback, and peers. Lifecycle and event analytics require one complete symbol/series/plan-version/session scope, validate timestamps, sort and deduplicate event IDs, and refuse mixed/identity-free streams. TTF pairing resets at stale/unavailable/session/invalidation boundaries. A false-alert rate is explicitly not evaluated because S-31 events do not define a frozen call denominator; raw event-kind counts remain separate. Prospective outcomes require a supplied horizon and complete, matching later samples.
- `tools/live_shortlist/adapter.py`: preserve an explicitly supplied provider price unit; NSE normalization maps only an explicitly supplied `priceUnit`.
- `tools/live_shortlist/make_staging_fixture.py`: keep frozen EOD session (`2026-10-01`) distinct from observed session (`2026-10-02`); bind events and replay observations to exact observed-plan context; no outcome horizon is supplied.
- `ui/js/live_facet.js`: latest observation requires an aware timestamp, validated identity/session, availability, and non-future time. Licensed/near-live badges require source metadata and valid current data; observed age is checked against the configured age budget, separate from declared source delay. Receive age also requires an aware timestamp. Frozen and observed sessions display separately. Main labels explain exchange time, average-daily-range units, and direction. Lifecycle/gaps, volume unit, peer raw-price basis, and outcome/call-rate refusal are visible.
- `tools/live_shortlist/test_analytics.py`, `tools/live_shortlist/test_live_facet.cjs`: regressions cover the S32 stale-gap counterexample, lifecycle scope/order/deduplication, shared same-time conflicts, volume duplicates, unit/skew gates, source/receive-age admission and refusal, and visible wording.

Verification: analytics 15/15, existing adapter 19/19, live facet DOM 9/9, JavaScript syntax check passed, Python compilation passed.

Limitations: these are fixture/source checks, not provider evidence or real-browser acceptance. Provider and operational alert paths remain disabled. No prospective outcome is asserted by the staging fixture because no authorized horizon is supplied; false-alert rate stays unavailable pending a frozen call definition. No full app build was run; the previously accepted builder remains unchanged. Staging target `views/staging/s32_live_shortlist_20261004_luna01.html` is absent, and no matching producer/wrapper process was found. Protected-state hashes and complete build preflight remain pending root review/clearance.

Current SHA-256:

- `tools/live_shortlist/analytics.py`: `1F8516112C87BD524B42D48824B36AEFFD91AEF98BC8120CAAF4021315DC06F5`
- `tools/live_shortlist/adapter.py`: `E7384591B5A4378C0F946E53350023B4F70ED1BE996EB4362212459B19790B64`
- `tools/live_shortlist/make_staging_fixture.py`: `487A6889ED2F054B9FDC4074F6445500F5DD1BC030870A3369283220352CFCE8`
- `tools/live_shortlist/test_analytics.py`: `83FE15B8CF55D423EC966B8B01816336B01BC56BB97F7423B03757224CD9026E`
- `tools/live_shortlist/test_live_facet.cjs`: `33BC2260AE25E97982FEB0AC8A293FBA90371518319606C318804F41EB477381`
- `ui/js/live_facet.js`: `E7E5CB7D9316D681F50A16CEEFF5BD5966DBD87A30852021DF8992ABFF31599F`
