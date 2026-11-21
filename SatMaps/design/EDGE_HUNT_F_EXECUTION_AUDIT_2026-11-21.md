# Edge hunt F, execution audit (21 Nov 2026)

Registration: `design/EDGE_HUNT_F_EXECUTION_AUDIT_PREREG_2026-11-21.md` (md5 292ddb94d3c0a5de5bfea3e20e73d23d), committed before the run. Numbers: `design/data/edge_hunt_f_execution_audit.json`. The question came from the outside review saved at `design/reviews/SWING_EDGE_REVIEW_GPT_SOL_2026-11-20.md`.

## What was registered, and what it gave

**Registered reading: changed.** With a holding that has no opening price carried unsold until it trades, Rs 1,50,000 became Rs 3,011,958 (+20.9% a year) against the published Rs 8,215,702 (+28.9%). Worst fall -47.8%. Ahead of holding every liquid stock (+10.9% a year) in 9 of 15 years. Above 100 of 100 random portfolios run on the same terms (their middle +8.3% a year, best +16.5%).

The count behind it: 13 of 708 sales in the published run (1.84% of sales, 3.59% of the rupees sold) were booked at a last close on a day the stock had no opening price.

## What the check after the run showed (not registered, so labelled)

1. **All 13 of those symbols never price again in the store.** For 10 of them a new symbol starts within five sessions at a price within 10% of the old one: MERCK to PGHL; RNAM to NAM-INDIA; ESSELPACK to EPL; MAGMA to POONAWALLA; MAHINDCIE to CIEINDIA; TWL to TITAGARH; LSIL to LLOYDSENGG; TRIL to TARIL; GET&D to GVT&D; SABTNL to AQYLON. These are changes of name or mergers. The stock could be sold, or simply went on being held under its new name; it was the store that lost track of it.
2. **The benchmark was on the same terms as the published run after all.** Holding every liquid stock ends at Rs 767,101 as written, and at Rs 767,098 if a frozen holding is instead sold at its last close; the two lines never differ by more than Rs 363. It stays fully invested, so "kept at its last close" and "sold at its last close" are the same money.

So the outside review was right about the code (a last close was booked as a sale) and not right about its effect (the comparison with the benchmark was like for like). The parity run is the harsher treatment: it locks the money of a renamed stock away for ever.

## How the slow rule is quoted from now on

**+20.9% to +28.9% a year on 2011 to 2026 prices, depending on how 13 renamed or merged holdings are treated; holding every liquid stock made +10.9%; above every random portfolio it was compared with, under either treatment.** The registered consequence (replace the published figure with the parity figure) is not applied as written, because the assumption it rested on is shown wrong above; quoting the range is the stricter of the honest choices open.

## Not settled

- The right treatment is to follow a stock into its new symbol. That needs a table of symbol changes across the whole store, applied to the rule, the random portfolios and the benchmark alike, and registered before it is run. Direction unknown.
- A stock that truly stops trading is still valued at its last close on every side. Taxes and market impact are not modelled. One history. Nothing here has been traded.
- The paper account MOMENTUM_15 uses the same run function. A held stock that changes symbol would be booked as sold at its last close. It has not made its first monthly change yet.
