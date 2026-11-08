/* Footprint strip, rebuilt on lieflat L3 "Barcode Lollipop" (lupi-gallery.html, card "Ninety days as a barcode", block `// ════ 2 · barcode lollipop ════`).
   Input is snipes.py `footprint.strip` = [{ d, cls, dvz, tz, ls } x 20].
   Encoding (2 pre-attentive attributes in the main row): lollipop HEIGHT = delivery-value z (dvz), FILL = class collapsed to three: accumulation-ish (accumulation, absorption) = Electric Blue,
   neutral (quiet, churn) = grey, distribution-ish = ink. Late strength is NOT a third attribute on the same mark: it is a separate thin row of up / down triangles under the strip.
   A missing day is a hollow dashed dot (a missing read is never drawn as "quiet"). Every day has a hover title with the class in words, dvz and late strength. */
import { L3BarcodeLollipop, type L3Day } from "@/components/lieflat/L3BarcodeLollipop";
import { MUTED } from "@/components/lieflat/core";

export interface FpDay { d: string; cls: string | null; dvz: number | null; tz?: number | null; ls: number | null }
export interface Footprint { session?: string; latest?: string | null; dvz?: number | null; ls?: number | null; strip: FpDay[]; source?: string }

const CLS_WORD: Record<string, string> = { ACCUMULATION: "big buyers adding", HEAVY_DELIVERY_UP: "heavy delivery up", ABSORPTION: "big buyers soaking up supply", DISTRIBUTION: "big sellers", CHURN: "busy, no side winning", QUIET: "nothing unusual" };
export const footprintWord = (c: string | null | undefined) => (c ? CLS_WORD[c] ?? c.toLowerCase() : "not measured");
/* three classes max: 0 accumulation-ish, 1 neutral, 2 distribution-ish */
export const fpClass = (c: string | null | undefined): 0 | 1 | 2 | null => (c == null ? null : c === "ACCUMULATION" || c === "HEAVY_DELIVERY_UP" || c === "ABSORPTION" ? 0 : c === "DISTRIBUTION" ? 2 : 1);
export const FP_CLASS_LEGEND: [string, string][] = [["buyers adding", "ACCUMULATION / HEAVY_DELIVERY_UP / ABSORPTION"], ["quiet or churning", "QUIET / CHURN"], ["sellers", "DISTRIBUTION"]];
export const fpDay = (x: FpDay): L3Day => ({ d: x.d, v: x.dvz, cls: fpClass(x.cls), late: x.ls, title: `${x.d}: ${footprintWord(x.cls)}${x.dvz != null ? `, delivery value z ${x.dvz.toFixed(1)}` : ""}${x.ls != null ? `, late strength ${x.ls >= 0 ? "▲ +" : "▼ "}${x.ls.toFixed(2)} ADR` : ""}` });

export function FootprintStrip({ fp, w = 120, h = 26 }: { fp?: Footprint | null; w?: number; h?: number }) {
  if (!fp?.strip?.length) {
    return (
      <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="fps is-empty" role="img" aria-label="Footprint not measured yet">
        <title>Footprint strip appears when the snipe engine's footprint hook runs (W4b). Until then nothing is shown, not even "quiet".</title>
        <line x1="0" x2={w} y1={h - 3} y2={h - 3} stroke={MUTED} strokeDasharray="2 3" />
      </svg>
    );
  }
  const S = fp.strip.slice(-20);
  return <L3BarcodeLollipop days={S.map(fpDay)} domain={[-1.5, 4]} h={h} fixedW={w} marginL={3} marginR={3} slots={20} idx={S.map((_, i) => i + 20 - S.length)} compact withLate ariaLabel={`Footprint, last ${S.length} sessions. Latest: ${footprintWord(fp.latest)}`} />;
}
