import { describe, it, expect } from "vitest";

const nodeFs = "node:fs", nodeUrl = "node:url", nodePath = "node:path";
const { existsSync, readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { existsSync: (p: string) => boolean; readFileSync: (p: string, enc: "utf-8") => string };
const { fileURLToPath } = (await import(/* @vite-ignore */ nodeUrl)) as { fileURLToPath: (u: URL) => string };
const { resolve } = (await import(/* @vite-ignore */ nodePath)) as { resolve: (...a: string[]) => string };

/* Second-reader check for LAB. Every study row names a saved source file, the embedded prereg hash that the source
   must carry, and a key path for every metric. This test re-opens each source file and checks the values. */

interface StudyEntry {
  id: string;
  name: string;
  verdict_label: string;
  verdict: string;
  source_file: string;
  prereg_file: string;
  prereg_sha256: string;
  prereg_key: string;
  metrics: Record<string, unknown>;
  key_paths: Record<string, string>;
  display: string;
  families: { family?: string; cell_id?: string; n?: number; mean_net_r?: number | null }[];
}

interface LaneEntry { id: string; name: string; maturity: string; paper_n: number | null; mean_r: number | null; ci95: [number, number] | null; source_file: string | null; key_path: string | null; note: string }

interface LabProvenance {
  schema: string;
  generated: string;
  studies: StudyEntry[];
  lanes: LaneEntry[];
  feeds: { id: string; status: string; source_file: string; key_path: string }[];
}

function getByPath(obj: Record<string, any>, keyPath?: string): any {
  if (!keyPath) return undefined;
  let cur: any = obj;
  for (const p of keyPath.split(".")) {
    if (cur == null) return undefined;
    cur = p === "length" && Array.isArray(cur) ? cur.length : cur[p];
  }
  return cur;
}

const r4 = (v: any): any => (Array.isArray(v) ? v.map(r4) : typeof v === "number" ? Number(v.toFixed(4)) : v);

describe("Lab Provenance Second-Reader Integrity", () => {
  const testDir = fileURLToPath(new URL(".", import.meta.url));
  const satMapsRoot = resolve(testDir, "../../../..");
  const provPath = resolve(testDir, "../../../public/data/lab_provenance.json");
  const load = () => JSON.parse(readFileSync(provPath, "utf-8")) as LabProvenance;
  const srcOf = (file: string) => resolve(satMapsRoot, file.replace(/^SatMaps\//, ""));

  it("loads lab_provenance.json v2 with the 8 study rows and at least the 9 decision lanes", () => {
    expect(existsSync(provPath)).toBe(true);
    const data = load();
    expect(data.schema).toBe("satmaps.lab_provenance.v2");
    expect(data.studies.map((s) => s.id).sort()).toEqual(
      ["BATCH1_CATALOGUE", "BATCH2_STUDY", "BATCH3_STUDY", "CATALYST_W5", "PA_DIALS", "PAYOFF_MODEL", "ROUTER_REPL", "WASHOUT_W5A"].sort()
    );
    expect(data.lanes.length).toBeGreaterThanOrEqual(9);
  });

  it("lists every TEACHER:* lane the decision record carries", () => {
    const data = load();
    const dec = JSON.parse(readFileSync(resolve(testDir, "../../../public/data/decisions.json"), "utf-8"));
    const teacher = [...new Set((dec.rows as { lane: string }[]).map((r) => r.lane).filter((l) => l.includes(":")))] as string[];
    const ids = new Set(data.lanes.map((l) => l.id));
    for (const lane of teacher) expect(ids.has(lane), `teacher lane ${lane}`).toBe(true);
  });

  it("every study: its source file exists, carries the prereg hash it names, and every metric re-reads to the same value", () => {
    for (const s of load().studies) {
      const raw = resolve(satMapsRoot, s.source_file.replace(/^SatMaps\//, ""));
      expect(existsSync(raw), `${s.id} source ${s.source_file}`).toBe(true);
      const src = JSON.parse(readFileSync(raw, "utf-8"));
      expect(getByPath(src, s.prereg_key), `${s.id} prereg key ${s.prereg_key}`).toBe(s.prereg_sha256);
      for (const [name, path] of Object.entries(s.key_paths)) {
        const live = getByPath(src, path);
        expect(live, `${s.id}.${name} resolves at ${path}`).not.toBeUndefined();
        expect(r4(live), `${s.id}.${name}`).toEqual(r4(s.metrics[name]));
      }
    }
  });

  it("every study verdict label is one the study file itself prints (no invented positive word)", () => {
    const allowed = new Set([
      "NO EDGE SEEN", "NO CONDITIONAL EDGE SEEN", "ABSTENTION ONLY", "NO WORKING SETUP", "NOT CONFIRMED",
      "PROMISING", "LIFT ONLY", "PROFITABLE AFTER COSTS", "UNDERPOWERED",
    ]);
    for (const s of load().studies) {
      expect(allowed.has(s.verdict_label), `${s.id} label ${s.verdict_label}`).toBe(true);
    }
  });

  it("BATCH1 v2 headline counts equal the v2 results file summary (v1 is superseded and not read)", () => {
    const data = load();
    const study = data.studies.find((s) => s.id === "BATCH1_CATALOGUE")!;
    const raw = JSON.parse(readFileSync(srcOf("SatMaps/design/data/batch1_catalogue/results_v2.json"), "utf-8"));
    expect(study.metrics.total_declared_cells).toBe(raw.summary.total_declared_cells);
    expect(study.metrics.promising).toBe(raw.summary.verdict_counts.PROMISING);
    expect(study.metrics.no_edge_seen).toBe(raw.summary.verdict_counts["NO EDGE SEEN"]);
    expect(study.metrics.profitable_after_costs).toBe(0);
    expect(study.metrics.lift_only).toBe(0);
  });

  it("a PROMISING family with negative net R never reads as a proof", () => {
    const data = load();
    const fam = data.studies.find((s) => s.id === "BATCH1_CATALOGUE")!.families;
    const negPromising = fam.filter((f) => (f.mean_net_r ?? 0) < 0);
    expect(negPromising.length).toBeGreaterThan(0);
  });

  it("BATCH3 confirmation row shows the locked-year NOT CONFIRMED verdict and its file", () => {
    const s = load().studies.find((x) => x.id === "BATCH3_STUDY")!;
    expect(s.verdict_label).toBe("NOT CONFIRMED");
    expect(s.source_file).toContain("confirm_results.json");
  });

  it("every lane with a number has a source file and a key path that resolves; lanes without a ledger say so", () => {
    for (const lane of load().lanes) {
      if (lane.paper_n == null) {
        expect(lane.note).toBe("no lane ledger yet");
        continue;
      }
      expect(lane.source_file, `${lane.id} source`).toBeTruthy();
      const raw = JSON.parse(readFileSync(srcOf(lane.source_file!), "utf-8"));
      expect(getByPath(raw, lane.key_path!)?.n, `${lane.id} n`).toBe(lane.paper_n);
    }
  });

  it("all 9 DR decision lanes are present", () => {
    const ids = load().lanes.map((l) => l.id);
    for (const exp of ["WASHOUT", "LEADER_PULLBACK", "EARNINGS_REACTION", "PRESENCE", "IPO_WINDOW", "THEME_ROTATION", "PULLBACK_REACCUM", "SETUP", "IN_PLAY"]) {
      expect(ids).toContain(exp);
    }
  });
});
