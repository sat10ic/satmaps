/* Evidence status per analytic. Source of truth: SatMaps/design/data/feature_registry.json (imported as text, so one file feeds the app and the engine docs). */
import raw from "../../../design/data/feature_registry.json?raw";

export type EvidenceStatus = "PROVEN" | "PROMISING" | "UNPROVEN" | "UNTESTED";
export interface Feature { id: string; name: string; status: EvidenceStatus; role?: string; evidence: string; n?: number; meanR?: number; ciLow?: number; canAct?: boolean; period?: string; caveat?: string; source?: string }
interface Registry { statusKey: Record<EvidenceStatus, string>; features: Feature[] }

let parsed: Registry | null = null;
function registry(): Registry {
  if (!parsed) { try { parsed = JSON.parse(raw) as Registry; } catch { parsed = { statusKey: {} as Registry["statusKey"], features: [] }; } }
  return parsed;
}
export const featureOf = (id: string): Feature | undefined => registry().features.find((f) => f.id === id);
export const statusMeaning = (s: EvidenceStatus): string => registry().statusKey[s] ?? "";
export const allFeatures = (): Feature[] => registry().features;

/* The face may say "Proven" only when the registry row clears all three bars: n >= 300, CI low > 0, and the machine gate (can_act). A PROVEN row that misses any bar is shown as "Not yet proven", with the failing bar in the hover. */
export const PROVEN_MIN_N = 300;
export function provenGate(f: Feature | undefined): { pass: boolean; why: string } {
  if (!f) return { pass: false, why: "no registry row" };
  if (f.status !== "PROVEN") return { pass: false, why: `registry status is ${f.status}` };
  if (typeof f.n !== "number" || f.n < PROVEN_MIN_N) return { pass: false, why: `n ${f.n ?? "missing"}, needs ${PROVEN_MIN_N}` };
  if (typeof f.ciLow !== "number" || !(f.ciLow > 0)) return { pass: false, why: `CI low ${f.ciLow ?? "missing"}, needs above 0` };
  if (f.canAct !== true) return { pass: false, why: "has not passed the machine gate (can_act)" };
  return { pass: true, why: "" };
}

/* true when none of the screen's registry rows clears the Proven gate: the honesty line then says "watch-only (not yet proven)" */
export const nothingProven = (ids: string[]): boolean => ids.every((id) => !provenGate(featureOf(id)).pass);
