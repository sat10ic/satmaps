// PE_UI components: each renders a calm "not built yet" line when its file is absent, and the real face when present.
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PeMarketLineView, PeStateStripView, PeStateTableView, TeacherChipsFor, StageChipView, IpoClassChipView, SizeCellView, KalmanHintView, PeBlock } from "./PeEngine";
import { stageFor, ipoClassFor, kalmanFor } from "@/lib/polyEngine";
import { SwitchboardView } from "./PeLinks";
import { switchboardModel } from "@/lib/polyEngine";
import { hashWithEng } from "@/lib/useEngineFilter";

const MS = { router: { state: { value: "CHOPPY", label: "x" } }, phase: { value: "FAILED_RALLY", label: "x" }, breadth: { pct_above_20d: { value: 25.1, label: "above 20d" } } };
const T = { setups: [{ setup_id: "MANAS_BOTTOM_REVERSAL", teacher: "MANAS", intended_states: ["CHOPPY"], intended_today: true, provisional: true }], stocks: { GREAVESCOT: { fired: [{ setup_id: "MANAS_BOTTOM_REVERSAL", teacher: "MANAS", mechanism: "sellers exhausted", provisional: true }] } } };

describe("missing-file fallbacks", () => {
  it("market line says not built yet when market_state.json is absent", () => {
    const html = renderToStaticMarkup(<PeMarketLineView ms={null} t={T} />);
    expect(html).toContain("not built yet");
    expect(html).toContain("market_state.json");
  });
  it("state strip and table say not built yet when absent", () => {
    expect(renderToStaticMarkup(<PeStateStripView ms={null} />)).toContain("not built yet");
    expect(renderToStaticMarkup(<PeStateTableView ms={undefined} />)).toContain("not built yet");
  });
  it("teacher chips render nothing when teachers.json is absent", () => {
    expect(renderToStaticMarkup(<TeacherChipsFor t={null} sym="GREAVESCOT" />)).toBe("");
  });
  it("stage, IPO class, sizing and kalman render nothing when their input is absent", () => {
    expect(renderToStaticMarkup(<StageChipView info={stageFor(null, "X")} />)).toBe("");
    expect(renderToStaticMarkup(<IpoClassChipView info={ipoClassFor(null, null)} />)).toBe("");
    expect(renderToStaticMarkup(<SizeCellView size={undefined} />)).toBe("");
    expect(renderToStaticMarkup(<KalmanHintView h={kalmanFor(null, "X")} />)).toBe("");
  });
});

describe("present data renders the honest face", () => {
  it("switchboard selection targets COMMAND with the setup filter", () => {
    expect(hashWithEng("#command", "MANAS_BOTTOM_REVERSAL")).toBe("#command?eng=MANAS_BOTTOM_REVERSAL");
  });
  it("collapses off setups and explains the dotted provisional border", () => {
    const data = { ...T, setups: [...T.setups, { setup_id: "MANAS_BREAKOUT", teacher: "MANAS", intended_states: ["EXPANDING"], intended_today: false, provisional: false }], shadow_would_fire: { MANAS_BREAKOUT: 12 } };
    const html = renderToStaticMarkup(<SwitchboardView m={switchboardModel(data, MS)} onPick={() => undefined} />);
    expect(html).toContain("1 off today (need EXPANDING)");
    expect(html).toContain("would fire 12");
    expect(html).toContain("dotted border = provisional");
    expect(html).not.toContain("<em> prov.</em>");
  });
  it("market line carries the state and the EXPERIMENTAL note", () => {
    const html = renderToStaticMarkup(<PeMarketLineView ms={MS} t={T} />);
    expect(html).toContain("Market: CHOPPY · failed rally.");
    expect(html).toContain("attention only");
  });
  it("state strip draws gauges for percentage readings", () => {
    const html = renderToStaticMarkup(<PeStateStripView ms={MS} />);
    expect(html).toContain("pe-bar");
    expect(html).toContain("25.1%");
  });
  it("teacher chip is labelled experimental, provisional, with the mechanism in the hover", () => {
    const html = renderToStaticMarkup(<TeacherChipsFor t={T} sym="GREAVESCOT" />);
    expect(html).toContain("MANAS · Bottom reversal");
    expect(html).toContain("· provisional");
    expect(html).toContain("sellers exhausted");
    expect(html).toContain("EXPERIMENTAL: attention only, not sized.");
  });
  it("stage chip and IPO class chip show their headline and hover", () => {
    const st = stageFor({ stocks: { A: { fired: { stage_stage2: { aligned: true, baseNo: 1 }, stage_base: { baseNo: 1 } } } } }, "A");
    expect(renderToStaticMarkup(<StageChipView info={st} />)).toContain("Stage 2 · base 1");
    const ipo = ipoClassFor("DEEP_WIDE", { shallowMaxDepth: 20, deepMaxDepth: 35, deepNarrowMaxD: 25 });
    expect(renderToStaticMarkup(<IpoClassChipView info={ipo} />)).toContain("Deep wide");
  });
  it("sizing cell shows risk and bound-by", () => {
    const html = renderToStaticMarkup(<SizeCellView size={{ shares: 36, loss: 372, binding: "risk", bindingRules: ["profile risk"] }} />);
    expect(html).toContain("₹372 risk · bound by: risk budget");
  });
  it("block frame shows the EXPERIMENTAL note label", () => {
    expect(renderToStaticMarkup(<PeBlock title="Teacher" note="EXPERIMENTAL">x</PeBlock>)).toContain("EXPERIMENTAL");
  });
});
