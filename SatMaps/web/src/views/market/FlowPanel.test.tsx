import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { FlowPanel, cashText, type FlowPayload } from "./FlowPanel";
const missing = { status: "NOT-COVERED", reason: "NOT-COVERED: fixture observation absent" };
const rows = Array.from({ length: 20 }, (_, i) => ({ date: `session-${i}`, net_cr: i === 0 ? 1200 : i-10, pct_turnover: i === 0 ? 1.25 : (i-10)/100, z: null }));
const data: FlowPayload = {
  session: "2026-11-06", governance_banner: "Context, not a trigger", holistic_read: "Source read retained",
  positioning: {status:"OK",long_pct:24.6,bottom_decile:false,covering_change_5d_pp:13.5},
  cap_spread: {status:"OK",value_pp:6,sentence:"Large caps led small caps by 6 points",tiers:[{tier:"Large caps",return_pct:4},{tier:"Mid caps",return_pct:1},{tier:"Small caps",return_pct:-2}]},
  blocks: {status:"OK",net_by_turnover_tier_cr:{lt10cr:0,"10-50cr":46,ge50cr:-77},classified_blocks:3}, mf_category_cash: missing,
  cash: {status:"OK",daily_series:{fii:rows,dii:rows}},
};
const html = (d: FlowPayload|null = data, unit: "net_cr"|"pct_turnover" = "net_cr") => renderToStaticMarkup(<FlowPanel data={d} initialUnit={unit} />);
describe("MARKET flow", () => {
  it("pairs twenty dates, preserves positive and negative amounts and both unit selections", () => {
    expect(html().match(/class="mf-day"/g)).toHaveLength(40);
    expect(html()).toContain('+1,200 \u20b9 cr');
    expect(html()).toContain('aria-pressed="true">\u20b9 cr');
    expect(html(data,"pct_turnover")).toContain('+1.25% turnover');
    expect(html(data,"pct_turnover")).toContain('aria-pressed="true">% turnover');
    expect(html(data,"pct_turnover")).toContain('observed central 90%');
    expect(html()).toContain('z60: not available');
  });
  it("requires OK coverage as well as twenty paired sessions", () => {
    for(const n of [0,1,4,19]) {
      const text=html({...data,cash:{status:"OK",daily_series:{fii:rows.slice(0,n),dii:rows.slice(0,n)}}});
      expect(text).toContain(`Not enough history yet: ${n} of 20 sessions on file`);
      expect(text).not.toContain('class="mf-day"');
      expect(text).not.toContain('Cash flow units');
    }
    expect(html({...data,cash:{...data.cash,status:"NOT-COVERED"}})).not.toContain('class="mf-day"');
    expect(html({...data,cash:{status:"OK",daily_series:{fii:rows,dii:rows.map(r=>({...r,date:r.date+"-other"}))}}})).toContain('0 of 20');
  });
  it("uses latest twenty and never fills missing cash with zero", () => {
    expect(cashText(null,"net_cr")).toBe("not available");
    const extra=[{...rows[0]!,date:"old-day"},...rows];
    const text=html({...data,cash:{status:"OK",daily_series:{fii:extra,dii:extra}}});
    expect(text.match(/class="mf-day"/g)).toHaveLength(40);
    expect(text).not.toContain('old-day');
    expect(html(null)).toContain("Buying data is not available yet");
  });
  it("does not call bearish positioning rare unless the actual decile flag is true", () => {
    expect(html()).toContain("25 of every 100 bets are long");
    expect(html()).not.toContain("are unusually bearish");
    expect(html({...data,positioning:{...data.positioning,bottom_decile:true}})).toContain("are unusually bearish");
    expect(html({...data,positioning:{...data.positioning,covering_change_5d_pp:-2}})).toContain("fell 2.0 points");
    expect(html()).toContain("bought back 13.5 points");
  });
  it("keeps tier values, three block bars, source read and raw missing reasons in hover", () => {
    const text=html();
    expect(text).toContain('Who is buying'); expect(text).toContain('Source read retained');
    expect(text.match(/class="mf-cap-chip"/g)).toHaveLength(3);
    expect(text).toContain('46'); expect(text).toContain('77');
    expect(text).toContain('Fund cash levels by category: not tracked yet');
    expect(text).toContain('fixture observation absent');
    const body=text.replace(/<span[^>]*class="hover-card"[\s\S]*?<\/span><\/span>/g,'');
    expect(body).not.toContain('NOT-COVERED');
  });
});
