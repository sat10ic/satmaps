(function (root) {
  "use strict";

  const CONCEPTS = Object.freeze([
    {
      id: "breakout",
      matches: (tokens) => tokens.includes("BREAKOUT"),
      title: "Breakout",
      interpretation: "A breakout means a move beyond an earlier price range. The label alone does not show that it happened or will continue.",
      illustration: ["Within a prior range", "Moves beyond the range"]
    },
    {
      id: "pullback",
      matches: (tokens) => tokens.includes("PULLBACK"),
      title: "Pullback",
      interpretation: "A pullback means a move against an earlier rise. The label alone does not show that it happened or that support held.",
      illustration: ["Prior rise", "Move against that rise"]
    },
    {
      id: "retest",
      matches: (tokens) => tokens.includes("RETEST"),
      title: "Retest",
      interpretation: "A retest means a return to a level crossed earlier. The label alone does not show that it happened, mark an entry, or identify a short position.",
      illustration: ["Previously crossed level", "Returns to that level"]
    }
  ]);

  // ---- S-51: IPO-manual entry and multi-timeframe explanations ---------------
  // Source: the owner-supplied IPO-base manual (S1-S5) and its normalized
  // operating layer (NOL). Every statement below is attributed to a named
  // source unit. Nothing here selects a trading rule, stop, size, order or
  // signal, and nothing here evaluates an entry for a name.
  // Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06

  const REGISTRY_VERSION = "s51-entry-timeframes-v1.0";

  // The 29 coverage-manifest units owned by S-51 (design/data/ipo_manual_coverage_manifest.json).
  const SOURCE_UNITS = Object.freeze([
    "S1-SEC-04", "S1-SEC-12", "S1-SEC-13", "S1-SEC-14", "S1-SEC-17", "S1-SEC-21",
    "S2-RULE-SETUP-02", "S2-RULE-SETUP-05", "S2-EVO-03",
    "S4-CON-01", "S4-CON-02", "S4-CON-04", "S4-CON-06", "S4-CON-08", "S4-CON-10",
    "S4-CON-11", "S4-CON-12", "S4-CON-13", "S4-CON-14", "S4-CON-15",
    "S5-RULE-06",
    "NOL-CONFLICT-02", "NOL-CONFLICT-04", "NOL-CONFLICT-05",
    "NOL-STEP-05", "NOL-STEP-06", "NOL-BASEAGE-01", "NOL-CHAIN-05", "NOL-CHAIN-06"
  ]);

  const STAGES = Object.freeze([
    {
      id: "context",
      title: "Context",
      definition: "The primary driving force in the stock.",
      source: "S1-SEC-04 (manual p.5); normalized chain CONTEXT",
      checks: "Demand and the value-price gap, subscription data, listing premium or discount, market tone, theme or catalyst.",
      notes: [
        {
          text: "Bear-market selectivity: the source advises against excessive trading in a weak market and argues for selective participation. IPOs can work across market conditions but are especially sensitive to sentiment because little price history exists. A large bet is explicitly distinguished from taking larger risk.",
          source: "S4-CON-15"
        }
      ]
    },
    {
      id: "setup",
      title: "Setup",
      definition: "The consolidation phase that absorbs the supply created by the context and prepares the next leg.",
      source: "S1-SEC-04 (manual p.5)",
      checks: "Range contraction, overlapping bars, defended lows, decreasing downside progress, right-side completion.",
      notes: [
        {
          text: "Time compression: a significantly deep base that approaches the left-side high too quickly is described as having a high failure rate.",
          source: "S1-SEC-12"
        },
        {
          text: "Very deep bases, deeper than roughly 40%, are described as meeting substantial overhead supply; the source asks for a better-developed bottom before a breakout. A 52% bottom-carving case (AWHCL) required two years and was no longer considered a normal IPO base.",
          source: "S1-SEC-13"
        },
        {
          text: "Focus on the first consolidation breakout or pivot, generally after at least several days.",
          source: "S5-RULE-06"
        },
        {
          text: "Episodic pivots inside an IPO structure are described as able to unlock value and produce large advances; low float and limited ownership are cited as accelerants.",
          source: "S1-SEC-17"
        }
      ]
    },
    {
      id: "trigger",
      title: "Trigger",
      definition: "The exact event that changes the state from setup to actionable.",
      source: "NOL-STEP-05 (TRIGGER), NOL-CHAIN-05 (core chain step)",
      checks: "The source lists alternatives: left-side-high breakout, low or mid cheat, right-side tight area, inside bar or mini coil, expansion-bar reversal, PDH or ORB refinement. See the entry choices below. This panel does not choose one.",
      notes: [
        {
          text: "Trigger and entry are separate steps in the source's chain.",
          source: "NOL-CHAIN-05, NOL-CHAIN-06"
        }
      ]
    },
    {
      id: "entry",
      title: "Entry",
      definition: "The signal that the setup has matured and supply appears sufficiently exhausted for the next leg.",
      source: "S1-SEC-04 (manual p.5); NOL-CHAIN-06 (core chain step)",
      checks: "Entry technique is the part the source says the trader can refine. The setup itself represents supply absorption and cannot be freely manipulated.",
      notes: [
        {
          text: "A late or loose entry needs a much larger favorable move for the same result: a 6%-8% stop needs roughly a 20% move to reach about 3R, and taking partial profit at 3R with the rest at breakeven can reduce the realized result to about 1R.",
          source: "S4-CON-11"
        },
        {
          text: "Fast de-risking: the source values entries that can become protected quickly after one favorable expansion bar. The point is rapid de-risking, not literal elimination of all market risk.",
          source: "S4-CON-13"
        },
        {
          text: "Bar-by-bar reading is microscopic: most useful very early in the IPO phase and around entries, not for a large trend across every bar.",
          source: "S4-CON-04"
        },
        {
          text: "Early reversal: the source separates an obvious next-day reversal entry from an earlier, anticipatory first-day entry that needs the trader to visualize a valid reversal before it happens. Visualization is scenario planning, not prediction certainty.",
          source: "S4-CON-01"
        },
        {
          text: "A very large, highly volatile outer bar can distort the analysis; focus on the subsequent contraction rather than the initial extreme bar.",
          source: "S4-CON-10"
        },
        {
          text: "Manipulate the entry, not the setup: reduce risk by improving the entry, not by moving the stop closer without structural support.",
          source: "S4-CON-12"
        },
        {
          text: "Management is setup-specific: poor management can cause underperformance even when the opportunity is valid. Management should differ between J-Curve or Flag, deep-and-wide and episodic-pivot setups. Some observations may be India-specific.",
          source: "S1-SEC-21"
        }
      ]
    },
    {
      id: "invalidation",
      title: "Invalidation",
      definition: "The price or event that proves this specific entry wrong. The source ties the stop to structural invalidation and entry type, not to one universal percentage.",
      source: "NOL-STEP-06 (INVALIDATION_AND_RISK); NOL-CONFLICT-04 resolution",
      checks: "Is the stop structural? Is the stop width appropriate for the entry type? Is liquidity sufficient? Is an event imminent?",
      notes: [
        {
          text: "Around 4% can still be acceptable for an early bottom entry if the level structurally should not fail. A wider stop can be acceptable when the intent is to hold longer, and tighter structures reduce risk.",
          source: "S4-CON-02"
        },
        {
          text: "No trigger succeeds 100% of the time; a valid setup can fill and still fail to expand in the trader's favor (the source discusses a Smartworks attempt without the desired follow-through).",
          source: "S4-CON-14"
        },
        {
          text: "Pre-event risk stays separate: an add immediately before scheduled results should have been avoided in one source case (SHANKARA), while post-earnings gaps, inside bars, undercuts and coils can become valid setup information only after the event is known.",
          source: "NOL-CONFLICT-05"
        }
      ]
    }
  ]);

  const ENTRY_ALTERNATIVES = Object.freeze([
    {
      id: "left-side-high",
      title: "Left-side-high breakout",
      detail: "The conventional entry: the breach of the left-side high. The source also prefers the left-side high to form within the first five weeks of trading, and the breakout can still be used to scale up after an earlier entry.",
      source: "S1-SEC-14; S2-RULE-SETUP-02"
    },
    {
      id: "low-cheat",
      title: "Low cheat",
      detail: "An earlier entry at a tight area near the bottom of the base. The source's example, SHANKARA, used a roughly 4.5% stop.",
      source: "S1-SEC-14"
    },
    {
      id: "mid-cheat",
      title: "Mid cheat",
      detail: "An earlier entry after volatility contraction, before the standard breakout. The source's example is KRN.",
      source: "S1-SEC-14"
    },
    {
      id: "right-side-tight-area",
      title: "Right-side tight area",
      detail: "Tight areas at the bottom and on the right side can also function as successful pivots. Earlier tight-area entries can give better-defined stops and better risk efficiency.",
      source: "S1-SEC-14"
    },
    {
      id: "inside-bar-mini-coil",
      title: "First inside bar or mini coil",
      detail: "The first inside bar close to the IPO day is repeatedly treated as a useful trigger. A daily setup can be refined on 75-minute or 15-minute charts into a mini coil or opening-range trigger.",
      source: "S3-CON-06 (timeframe refinement)"
    },
    {
      id: "expansion-reversal",
      title: "Expansion-bar reversal",
      detail: "After selling appears to dry up, a fresh downside expansion is a decision point. It creates a potential trigger structure and is not automatically an entry. A reversal through a downside-momentum bar's high can be used as evidence that control changed; placing the entry above that high also prevents a fill if the reversal never occurs.",
      source: "S4-CON-06; S4-CON-08"
    },
    {
      id: "pdh",
      title: "PDH refinement (previous day high)",
      detail: "The source suggests PDH and ORB techniques to refine an entry when a proper tight area exists, presenting them as a way to reduce the stop-loss.",
      source: "S1-SEC-14; manual p.24"
    },
    {
      id: "orb",
      title: "ORB refinement (opening range breakout)",
      detail: "The source suggests PDH and ORB techniques to refine an entry when a proper tight area exists, presenting them as a way to reduce the stop-loss.",
      source: "S1-SEC-14; manual p.24"
    }
  ]);

  const ALTERNATIVE_STANDING = "Source alternative - not selected here.";

  const TIMEFRAME_HIERARCHY = Object.freeze({
    rows: Object.freeze([
      {
        id: "daily",
        title: "Daily",
        standing: "Available - this screen's data is end-of-day.",
        detail: "Daily carries more importance than the 75-minute chart in the source's hierarchy."
      },
      {
        id: "75-minute",
        title: "75-minute",
        standing: "Data needed",
        detail: "No admitted 75-minute candles are available in this build. In the source's hierarchy, 75-minute sits below daily and above 15-minute."
      },
      {
        id: "15-minute",
        title: "15-minute",
        standing: "Data needed",
        detail: "No admitted 15-minute candles are available in this build. A 15-minute entry should be supported by strength or a ready setup on higher timeframes. Trading below 15 minutes is presented as advanced and can increase stop-outs and trade frequency."
      }
    ]),
    notes: Object.freeze([
      "Lower timeframes are used to reduce stop distance, not to invent a setup that is absent on higher timeframes.",
      "Each intraday evaluation requires admitted real candles for the name and session; none exist in this build, so none is attempted.",
      "This trade-timeframe hierarchy is not the daily/weekly position map: the position map measures a close versus averages, not entry timing. The two stay separate."
    ]),
    refusal: "Data needed - this build never creates 75-minute or 15-minute candles from daily bars or sampled quotes. Intraday evaluation starts only with admitted real intraday candles."
  });

  const INVALIDATION = Object.freeze({
    bullets: Object.freeze([
      {
        text: "Structural stop: the stop belongs where the setup would be proved wrong, not at a fixed distance. The source resolution: tie the stop to structural invalidation and entry type; do not enforce one universal stop percentage.",
        source: "NOL-CONFLICT-04"
      },
      {
        text: "Stop width varies by entry type in the source's examples: standard breakouts sometimes near 8%, and more than 8% is treated as too deep in some examples; a low cheat near 4.5% (SHANKARA); fresh lower-time-frame refinement from about 1% to 4%. These are source examples, not defaults.",
        source: "NOL-CONFLICT-04; S2-EVO-03"
      },
      {
        text: "Fresh-IPO stop guidance: examples of roughly 1.4%-2% stops after lower-time-frame refinement; for a very fresh IPO the speaker advises trying to avoid stops much wider than about 4%.",
        source: "S3-CON-06 (stop refinement)"
      },
      {
        text: "Gaps can skip a stop: a jump in price can fill beyond the intended exit, and a gap-up can miss the intended higher-time-frame entry. The source treats slippage as an explicit reason to avoid otherwise valid setups; higher-time-frame execution can be more practical when lower-time-frame liquidity is poor.",
        source: "S3-CON-17 (liquidity and choppiness); S3 gap-behavior example"
      },
      {
        text: "Failure is still possible: no trigger succeeds 100% of the time, and a valid setup can fill and fail to expand.",
        source: "S4-CON-14"
      }
    ])
  });

  const CONFLICTS = Object.freeze([
    {
      id: "breakout-volume",
      title: "Breakout volume",
      text: "The original rules prefer heavy volume on the breakout. For a base under roughly two weeks, candle behavior and pattern carry more weight and first-breakout volume is not treated as mandatory; volume importance grows as the base ages. This stays conditional, not one universal rule.",
      source: "NOL-CONFLICT-02; NOL-BASEAGE-01; S2-RULE-SETUP-05"
    },
    {
      id: "stop-distance",
      title: "Stop distance",
      text: "Source positions range from near 8% (standard, with more than 8% too deep in some examples) to roughly 4.5% (low cheat) and about 1%-4% (fresh lower-time-frame refinement). Resolution: tie the stop to structural invalidation and entry type.",
      source: "NOL-CONFLICT-04"
    },
    {
      id: "earnings-risk",
      title: "Earnings risk",
      text: "Distinguish pre-event gap risk from post-event price information. Post-earnings gaps, inside bars, undercuts and coils can become valid setup information only after the event is known.",
      source: "NOL-CONFLICT-05"
    }
  ]);

  // ---- S-52: IPO-manual management, adds/reductions and setup-specific exits --
  // Source: the owner-supplied IPO-base manual (S1-S5) and its normalized
  // operating layer (NOL), the twelve coverage-manifest units owned by S-52
  // (design/data/ipo_manual_coverage_manifest.json) plus the cross-node units
  // this panel quotes. Every statement is attributed to a named source unit.
  // Nothing here selects a stop, a size, an order, a trailing reference or a
  // signal, and nothing here changes any existing plan or level field.
  // The eight-week HOLD below is the SOURCE holding period (S2-RULE-TM-03). It
  // is NOT the undefined eight-week PIVOT hypothesis registered by S-43, which
  // stays Definition needed / Not tested (DEC-072, DEC-073: no silent change).
  // Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01

  const MANAGEMENT_VERSION = "s52-management-exits-v1.0";

  // The 12 coverage-manifest units owned by S-52.
  const MANAGEMENT_SOURCE_UNITS = Object.freeze([
    "S1-SEC-01", "S2-RULE-TM-01", "S2-RULE-TM-02", "S2-RULE-TM-03", "S2-RULE-TM-04",
    "S2-RULE-TM-05", "S2-RULE-TM-06", "S2-EVO-04", "NOL-STEP-07", "NOL-STEP-08",
    "NOL-CHAIN-08", "NOL-CHAIN-09"
  ]);

  // ---- management checklist: the source's own questions, no answers ----------
  // NOL-STEP-07 (POSITION_MANAGEMENT) and NOL-STEP-08 (SETUP_SPECIFIC_EXIT)
  // arrive as QUESTIONS with an empty if_missing. A question with no admitted
  // answer stays "Definition needed" here; nothing is inferred to fill it.
  const MANAGEMENT_CHECKLIST = Object.freeze([
    Object.freeze({
      id: "eight-week-hold",
      group: "Hold",
      title: "Does the historical eight-week rule apply?",
      detail: "The source's own condition: the historical study applies an eight-week hold when the stock sustains above the pivot for about three weeks after breakout, unless the initial stop is hit. The eight-week HOLD is a holding period in the source's study. It is not the undefined eight-week PIVOT hypothesis (S-43), which remains Definition needed / Not tested.",
      standing: "Source condition, not an instruction for this plan.",
      source: "S2-RULE-TM-03; NOL-STEP-07; S1-SEC-01"
    }),
    Object.freeze({
      id: "add-valid-setup",
      group: "Adds",
      title: "What new valid structure would permit an add?",
      detail: "The historical study allows averaging up only on a new valid setup, including standard bases, three-week tight closings, shakeouts, continuation cheat areas, and pocket-pivot style entries. The standard entry remains the breakout of the left-side high; cheat entries can be used to pre-empt it.",
      standing: "Source alternative list - not selected here.",
      source: "S2-RULE-TM-04; S2-RULE-TM-01; S2-RULE-TM-02; NOL-STEP-07"
    }),
    Object.freeze({
      id: "add-concentration",
      group: "Adds",
      title: "Would another add create excessive concentration?",
      detail: "The source asks this as its own question and in one case rejected an additional add because four trades would create excessive concentration. No concentration limit, open-risk budget or cap is defined in the source, so none is applied here.",
      standing: "Question only - no cap is defined or inferred.",
      source: "NOL-STEP-07; S2-CASE-03 (four trades would be excessive concentration)"
    }),
    Object.freeze({
      id: "reduce-warning-signs",
      group: "Reductions",
      title: "What warning signs justify reducing added quantity?",
      detail: "The source scales out added quantity when severe warning signs or weakness appear while preserving the initial quantity for a decisive exit. The severity threshold, which signs count and how much to reduce are discretionary and not defined.",
      standing: "Discretionary - severity and amount are not defined.",
      source: "S2-RULE-TM-05; NOL-STEP-07; S2-CASE-02 (behavior change after very high volume)"
    }),
    Object.freeze({
      id: "core-exit-definition",
      group: "Exits",
      title: "What defines the final core exit?",
      detail: "A decisive break below the 50-day EMA is used as the ultimate exit for core positions in this framework. The instruction layer explicitly says: do not collapse all exits into the 50 DEMA rule.",
      standing: "Source core exit - not the only exit.",
      source: "S2-RULE-TM-06; NOL-OVER-04; NOL-STEP-07"
    }),
    Object.freeze({
      id: "setup-specific-exit",
      group: "Exits",
      title: "Fast J-Curve / Flag, or slower deep/wide, or episodic pivot?",
      detail: "Is this a fast J-Curve or IPO Flag that should be trailed tightly or sold into strength? Is this a slower deep or wide structure that can use a longer trailing reference? Has price become climactic or changed character? Management should differ between these families and poor management can cause underperformance even when the opportunity is valid.",
      standing: "Source family split - no family is selected for this name here.",
      source: "NOL-STEP-08; S1-SEC-21; S1-SEC-09; S2-EVO-04"
    }),
    Object.freeze({
      id: "structural-risk",
      group: "Risk",
      title: "Structural risk: is the stop where the setup would be proved wrong?",
      detail: "Tie the stop to structural invalidation and entry type rather than to one universal percentage. Source examples range from roughly 1.4%-2% after lower-time-frame refinement, through roughly 4.5% on a low cheat, to near 8% on a standard breakout; these are attributed examples, not defaults.",
      standing: "Examples only - no stop is set or changed.",
      source: "S4-CON-02; NOL-CONFLICT-04; NOL-STEP-06; S1-SEC-02"
    }),
    Object.freeze({
      id: "liquidity-slippage",
      group: "Risk",
      title: "Liquidity, slippage and circuit: can this position actually be managed?",
      detail: "Low-liquidity IPOs are described as more choppy on lower timeframes, slippage is an explicit reason the speaker sometimes avoids otherwise valid setups, and higher-time-frame execution can be more practical when lower-time-frame liquidity is poor. Gaps can skip a stop and a circuit band can prevent a fill entirely. A structural level is not an executable exit when the market cannot reach it.",
      standing: "Source practice - this panel computes no slippage, fill or circuit adjustment.",
      source: "S3-CON-17; S4-CON-02; NOL-STEP-06"
    }),
    Object.freeze({
      id: "imminent-event",
      group: "Risk",
      title: "Is an event imminent?",
      detail: "Pre-event gap risk stays separate from post-event price information: post-earnings gaps, inside bars, undercuts and coils can become valid setup information only after the event is known, and one reviewed case identifies a scheduled result two days after entry as a missed risk factor. Whether an event is imminent is not decided here; no future event date is admitted.",
      standing: "No admitted forward calendar - imminence is not evaluated.",
      source: "NOL-CONFLICT-05; NOL-STEP-06; S2-CASE-02"
    })
  ]);

  const CHECKLIST_ANSWER_NEEDED = "Definition needed";
  const CHECKLIST_NOT_EVALUATED = "Not evaluated";
  const CHECKLIST_REFUSAL =
    "Definition needed - this panel reads no position, no order, no fill and no forward event calendar. " +
    "Every question above stays unanswered unless a separate versioned rule admits the answer. " +
    "No stop, size, target, order or trailing reference is created, changed or implied here.";

  // ---- structural risk / liquidity / event standing from the row's OWN data --
  // Display only: the row already carries these measures for its own reasons.
  // A missing measure reads "Not evaluated"; it never becomes a verdict and
  // never becomes a zero, a neutral value or an inferred one.
  function observationText(value, formatter) {
    if (value === null || value === undefined) return CHECKLIST_NOT_EVALUATED;
    try {
      const shown = formatter ? formatter(value) : String(value);
      return shown === "" ? CHECKLIST_NOT_EVALUATED : shown;
    } catch (_) {
      return CHECKLIST_NOT_EVALUATED;
    }
  }

  function riskLiquidityStanding(row) {
    const source = row && typeof row === "object" ? row : {};
    const lines = [
      {
        id: "adtv",
        label: "20-session ADTV",
        value: observationText(source.adtvCr, (v) => "₹" + Number(v).toFixed(2) + " Cr")
      },
      {
        id: "circuit",
        label: "Circuit band",
        value: observationText(source.circuitBand, (v) => String(v))
      },
      {
        id: "circuit-state",
        label: "Circuit state",
        value: observationText(source.circuit, (v) => String(v).replace(/_/g, " "))
      },
      { id: "t2t", label: "Square off (T2T)", value: source.isT2T === true ? "yes" : (source.isT2T === false ? "no" : CHECKLIST_NOT_EVALUATED) },
      {
        id: "hazards",
        label: "Observed hazards",
        // An EMPTY array is an observation - the existing hazard scan ran and
        // flagged nothing - which is not the same as a missing measure.
        value: Array.isArray(source.hazards)
          ? (source.hazards.length ? source.hazards.join(", ") : "none flagged in this row")
          : CHECKLIST_NOT_EVALUATED
      },
      {
        id: "volume-caveat",
        label: "Volume comparability",
        value: source.volCaveat === true
          ? "circuit session - volume not comparable to a normal session"
          : (source.volCaveat === false ? "normal-session basis" : CHECKLIST_NOT_EVALUATED)
      },
      {
        id: "last-earnings",
        label: "Last admitted earnings filing (this source)",
        value: observationText(source.epEvent && source.epEvent.filingSession, (v) => String(v))
      },
      {
        id: "forward-calendar",
        label: "Next scheduled event",
        value: CHECKLIST_NOT_EVALUATED
      }
    ];
    return {
      lines: lines,
      note: "These are the row's own dated measures, shown as observed context for the management questions above. " +
        "A missing measure reads " + CHECKLIST_NOT_EVALUATED + " and is never filled in with a zero, a neutral value or an estimate. " +
        "No forward earnings or event calendar is admitted in this build, so event imminence cannot be evaluated here.",
      status: CHECKLIST_NOT_EVALUATED
    };
  }

  function buildManagementGuide(row, sessionDate) {
    const date = validDate(sessionDate) ? sessionDate : null;
    return {
      version: MANAGEMENT_VERSION,
      status: CHECKLIST_NOT_EVALUATED,
      statusReason: "The source presents management as open questions and as setup-specific practice, not as a rule this product can evaluate. " +
        "No dated management record, open position or admitted order exists for any name here.",
      snapshot: date ? "Snapshot date " + date + " · source labels only." : "Snapshot date unavailable · source labels only.",
      items: MANAGEMENT_CHECKLIST.map((item) => ({
        id: item.id, group: item.group, title: item.title, detail: item.detail,
        standing: item.standing, source: item.source,
        answer: CHECKLIST_ANSWER_NEEDED
      })),
      risk: riskLiquidityStanding(row),
      refusal: CHECKLIST_REFUSAL,
      holdVersusPivot: {
        hold: "Eight-week HOLD (source): a holding period in the historical study once the stock sustains above the pivot for about three weeks after breakout, unless the initial stop is hit.",
        pivot: "Eight-week PIVOT (S-43): an undefined pivot hypothesis, registered as Definition needed / Not tested. It is a different thing and stays that way here.",
        distinct: true,
        source: "S2-RULE-TM-03; S1-SEC-01; NOL-STEP-07"
      },
      examples: [
        {
          id: "eight-week-then-trailed",
          text: "DMART: the breakout held above the pivot for roughly three weeks, activating the eight-week hold; after that period ended the first position was trailed with the 50-day EMA.",
          source: "S2-CASE-01"
        },
        {
          id: "half-sold-on-strength",
          text: "JUBLINGREA: half was sold around 560 after roughly 62% gain with results noted as upcoming, and the final exit around 694 followed a decisive 50 DEMA break.",
          source: "S2-CASE-05"
        },
        {
          id: "sell-into-strength",
          text: "LAXMICHEM / LAXMIORG: roughly 50% gain on average cost, half booked around 320 and the remainder around 400, framed as selling into strength after a large move.",
          source: "S2-CASE-04"
        },
        {
          id: "rejected-for-concentration",
          text: "PSP Projects: another 3WTC appeared but the additional add was rejected because four trades would create excessive concentration; remaining positions were closed on a decisive 50 DEMA break.",
          source: "S2-CASE-03"
        },
        {
          id: "climactic-but-followed",
          text: "CRAFTSMAN: a trailing stop triggered for a reported net gain of about 51%; although the decline looked possibly climactic, the rule was followed and a re-entry needed a new valid base.",
          source: "S2-CASE-06"
        },
        {
          id: "fast-vs-slow",
          text: "J-Curves and IPO Flags require tighter management - selling into strength or tight trailing - because an exhausted move can become a prolonged base or round-trip unrealized gains, while management differs again for deep-and-wide bases and episodic-pivot breakouts.",
          source: "S1-SEC-09; S1-SEC-21; S2-EVO-04"
        }
      ]
    };
  }

  function admittedIntradayAvailability() {
    // Single refusal choke point for intraday evaluation. Live and intraday
    // admission are disabled in this build; there is no admitted 75-minute or
    // 15-minute candle source, and no code path converts daily bars or quote
    // snapshots into intraday candles.
    return {
      available: false,
      reason: TIMEFRAME_HIERARCHY.refusal
    };
  }

  function validDate(value) {
    return typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
      Number.isFinite(Date.parse(value + "T00:00:00Z")) &&
      new Date(value + "T00:00:00Z").toISOString().slice(0, 10) === value;
  }

  function buildSetupExplanation(row, sessionDate) {
    const labels = row && Array.isArray(row.setups)
      ? row.setups.filter((label) => typeof label === "string" && label.trim()).map((label) => label.trim())
      : [];
    const date = validDate(sessionDate) ? sessionDate : null;
    const observed = labels.length
      ? "Source labels: " + labels.join(", ") + " · snapshot date " + (date || "unavailable") + "."
      : "No setup label is present in this source row · snapshot date " + (date || "unavailable") + ".";
    const tokens = labels.flatMap((label) => label.toUpperCase().split(/[^A-Z0-9]+/).filter(Boolean));
    const items = CONCEPTS.filter((concept) => concept.matches(tokens)).map((concept) => ({
      id: concept.id,
      title: concept.title,
      interpretation: concept.interpretation,
      illustration: concept.illustration.slice()
    }));
    const statusReason = items.length
      ? "No dated candles or saved rule version are linked to this label. It has not been checked."
      : "No plain-language explanation is registered for this source label.";
    const intraday = admittedIntradayAvailability();

    return {
      observed, status: "Not evaluated", statusReason, items,
      registryVersion: REGISTRY_VERSION,
      stages: STAGES.map((stage) => ({
        id: stage.id, title: stage.title, definition: stage.definition,
        source: stage.source, checks: stage.checks,
        notes: stage.notes.map((note) => ({ text: note.text, source: note.source }))
      })),
      alternatives: ENTRY_ALTERNATIVES.map((alt) => ({
        id: alt.id, title: alt.title, detail: alt.detail, source: alt.source,
        standing: ALTERNATIVE_STANDING
      })),
      timeframes: {
        rows: TIMEFRAME_HIERARCHY.rows.map((tf) => ({ id: tf.id, title: tf.title, standing: tf.standing, detail: tf.detail })),
        notes: TIMEFRAME_HIERARCHY.notes.slice(),
        status: intraday.available ? "available" : "Data needed",
        reason: intraday.reason
      },
      invalidation: INVALIDATION.bullets.map((bullet) => ({ text: bullet.text, source: bullet.source })),
      conflicts: CONFLICTS.map((conflict) => ({ id: conflict.id, title: conflict.title, text: conflict.text, source: conflict.source })),
      management: buildManagementGuide(row, date)
    };
  }

  const api = Object.freeze({
    buildSetupExplanation,
    buildManagementGuide,
    registryVersion: REGISTRY_VERSION,
    sourceUnits: SOURCE_UNITS,
    stages: STAGES,
    entryAlternatives: ENTRY_ALTERNATIVES,
    alternativeStanding: ALTERNATIVE_STANDING,
    timeframeHierarchy: TIMEFRAME_HIERARCHY,
    invalidation: INVALIDATION,
    conflicts: CONFLICTS,
    admittedIntradayAvailability,
    managementVersion: MANAGEMENT_VERSION,
    managementSourceUnits: MANAGEMENT_SOURCE_UNITS,
    managementChecklist: MANAGEMENT_CHECKLIST,
    managementAnswerNeeded: CHECKLIST_ANSWER_NEEDED,
    managementNotEvaluated: CHECKLIST_NOT_EVALUATED,
    managementRefusal: CHECKLIST_REFUSAL
  });
  root.SATMapsSetupExplanations = api;
  if (typeof module === "object" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
