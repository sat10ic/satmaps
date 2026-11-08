import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { EvidenceBadge } from "./EvidenceBadge";
import { provenGate, type Feature } from "@/lib/featureRegistry";

const face = (html: string) => html.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
const row = (over: Partial<Feature>): Feature => ({ id: "t", name: "Test", status: "PROVEN", evidence: "e", n: 300, ciLow: 0.01, canAct: true, ...over });

describe("EvidenceBadge: the Proven face needs n >= 300, CI low > 0 and can_act", () => {
  it("a PROVEN-looking fixture row with no sample size does not pass the gate, so it cannot print Proven", () => {
    const fixture = row({ n: undefined as unknown as number });
    expect(provenGate(fixture).pass).toBe(false);
    expect(fixture.status).toBe("PROVEN");
  });

  it("the real lp_post_flush row (UNPROVEN) prints Not yet proven", () => {
    expect(face(renderToStaticMarkup(<EvidenceBadge id="lp_post_flush" />))).toBe("Not yet proven");
  });

  it("gate passes only when all three bars clear", () => {
    expect(provenGate(row({})).pass).toBe(true);
    expect(provenGate(row({ n: 299 })).pass).toBe(false);
    expect(provenGate(row({ ciLow: 0 })).pass).toBe(false);
    expect(provenGate(row({ ciLow: undefined })).pass).toBe(false);
    expect(provenGate(row({ canAct: false })).pass).toBe(false);
    expect(provenGate(row({ canAct: undefined })).pass).toBe(false);
    expect(provenGate(row({ status: "PROMISING" })).pass).toBe(false);
    expect(provenGate(undefined).pass).toBe(false);
  });
});
