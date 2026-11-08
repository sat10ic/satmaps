// The kept COMMAND panels (C-LP leader pullbacks, C-OS other setups, C-GR groups, badges) must carry no raw code on their face (glossary section 2.12),
// and the word "ready" belongs to ACT only (sections 2.3 / 2.8). Rendered from the real nightly files in public/data, so a code that slips back in fails here.
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { scanFace } from "@/lib/glossary";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { UntestedBadge } from "@/components/evidence/UntestedBadge";
import { SnipeTable } from "./CommandScreen";
import { OtherSetups } from "./OtherSetups";
import { GroupsCard } from "./GroupsCard";
import { PlanRuler } from "@/components/visual/PlanRulerMini";
import type { Snipes } from "@/lib/snipes";
import type { ArchData } from "@/lib/archetypes";

const nodeFs = "node:fs", nodeUrl = "node:url";
const { readFileSync, existsSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (p: string, enc: "utf8") => string; existsSync: (p: string) => boolean };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const data = <T,>(f: string): T | null => { const p = fileURLToPath(new URL(`../../../public/data/${f}`, import.meta.url)); return existsSync(p) ? (JSON.parse(readFileSync(p, "utf8")) as T) : null; };

/* the face = text nodes only: <title> (hover) and every attribute are removed */
const face = (html: string) => html.replace(/<span[^>]*role="tooltip"[^>]*>[\s\S]*?<\/b>(?:<span>[\s\S]*?<\/span>)?<\/span>/g, " ").replace(/<title>[\s\S]*?<\/title>/g, " ").replace(/<[^>]*>/g, " ").replace(/&#x27;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ");
const noop = () => undefined;

const setups = data<{ snipes?: Snipes }>("setups.json"), arch = data<ArchData>("archetypes.json"), radar = data<never>("cluster_radar.json"), alerts = data<never>("alerts.json"), pos = data<never>("positions_copilot.json");
const sn = setups?.snipes ?? null;

describe("COMMAND kept panels: no raw code on the face", () => {
  it("C-LP leader pullbacks", () => {
    expect(sn?.candidates?.length ?? 0).toBeGreaterThan(0);
    const t = face(renderToStaticMarkup(<SnipeTable sn={sn} regime="STRIKE" onOpen={noop} events={undefined} rvol={() => null} actFor={() => false} />));
    expect(scanFace(t)).toEqual([]);
    expect(t).not.toMatch(/\bRS \d/); expect(t).not.toMatch(/\bfloors?\b/i); expect(t).not.toMatch(/[+−-]\d+(?:\.\d+)?R\b/);
    expect(t).toContain("in 100"); expect(t).not.toMatch(/\bready to trigger\b|\bcan be bought\b/i);
  });
  it("C-OS other setups", () => {
    expect(arch?.candidates?.length ?? 0).toBeGreaterThan(0);
    const h = renderToStaticMarkup(<OtherSetups data={arch} events={undefined} regime="STRIKE" onOpen={noop} />), t = face(h);
    expect(scanFace(t)).toEqual([]);
    expect(t).not.toMatch(/\b(?:dEP|SNAP|UNPROVEN|ARMED)\b/);
    expect(t).not.toMatch(/ready to buy/i); /* "ready" is reserved for ACT: today the honesty line says nothing is ready */
    expect(t).toMatch(/Other setups forming: \d+, watch only/); expect(t).toContain("Being tested");
  });
  it("C-GR groups and the evidence badges", () => {
    const t = face(renderToStaticMarkup(<GroupsCard R={radar} A={alerts} pos={pos} lit={new Set()} onOpen={noop} />));
    expect(scanFace(t)).toEqual([]);
    for (const id of ["lp_post_flush", "cluster_radar_states", "dep", "ep", "ipo_near_buy_point"]) expect(scanFace(face(renderToStaticMarkup(<EvidenceBadge id={id} />))), id).toEqual([]);
    const u = renderToStaticMarkup(<UntestedBadge tip="x" />); expect(face(u)).toContain("Not yet proven"); expect(u).toContain("tex-halftone");
  });
  it("the plan ruler prints multiples of the risk, never an R code", () => {
    const t = face(renderToStaticMarkup(<PlanRuler p={{ entry: 100, stop: 95, room: { firstSupplyR: 1.86 } }} />));
    expect(t).toContain("1.9×"); expect(scanFace(t)).toEqual([]);
  });
});
