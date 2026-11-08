import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PresenceWheel } from "./PresenceWheel";
import { CommandVerdict } from "./CommandVerdict";
import type { WheelItem, WheelModel } from "@/lib/conceptPresence";

const items: WheelItem[] = Array.from({length:20}, (_,i)=>({
  s:`STOCK${i}`, ind:`Industry ${i%3}`, tier:i%2 ? "PRESENT":"IGNITED", score:i/20,
  rank:i+1, foot:null, dir:null, ret:null, adr:null, exc:i%10, mdv:null, plain:`Reason ${i}`,
  catalyst:null, dims:null, life:null, maturity:"CONTRADICTED", actionable:false,
  entry:null, stop:null, call:"WATCH", avoid:false, strong:true,
}));
const model: WheelModel = {items,all:items,session:"2026-11-06",ready:0,ignited:10,present:10,building:0,selling:0,noIndustry:0,missing:[]};
const render = (m: WheelModel|null, state: "ready"|"loading"|"error" = "ready") => renderToStaticMarkup(<PresenceWheel model={m} state={state} building={false} onBuilding={()=>undefined} />);
describe("COMMAND wheel preservation",()=>{
  it("limits labels to the eight largest exception counts while retaining all spokes",()=>{
    const html=render(model);
    expect((html.match(/class="cm-wheel-label"/g)??[]).length).toBe(8);
    expect((html.match(/role="button" tabindex="0"/g)??[]).length).toBe(20);
    const labels=[...html.matchAll(/class="cm-wheel-label"[\s\S]*?<text[^>]*>(STOCK\d+)/g)].map(m=>m[1]);
    expect(labels.sort()).toEqual(["STOCK6","STOCK7","STOCK8","STOCK9","STOCK16","STOCK17","STOCK18","STOCK19"].sort());
    for(const item of items) expect(html).toContain(`${item.s}: ${item.plain}`);
    expect(html).toContain("buyers + price moving"); expect(html).toContain("big buyers present");
  });
  it("keeps loading and input-failure states",()=>{
    expect(render(null,"loading")).toContain('aria-busy="true"');
    expect(render(null,"error")).toContain("presence.json");
  });
  it("does not overclaim pullback proof from pooled history",()=>{
    const html=renderToStaticMarkup(<CommandVerdict id="lp_post_flush" />);
    expect(html).toContain("Tested across all moods");
    expect(html).not.toContain("Not working in expanding markets");
    expect(html).toContain("last-12-month ledger -0.07R N 3,637");
    expect(html).toContain("replay N 2,017 at +0.24R");
  });
});
