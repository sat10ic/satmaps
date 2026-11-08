/* Small chip components for the engine-chip kit (chips.ts). Ink and outline only: no data blue, no green or red for state words. */
import type { CSSProperties } from "react";
import type { K1ChipOut, K3FlowOut, K6StudyOut } from "@/lib/finetune";

const CHIP: CSSProperties = { display: "inline-block", border: "1px solid var(--ink)", padding: "0 4px", fontSize: 10, fontWeight: 600, lineHeight: "15px", whiteSpace: "nowrap" };
const QUIET: CSSProperties = { ...CHIP, borderStyle: "dashed", color: "var(--ink-muted)", fontWeight: 500 };

/** K1: lifecycle · maturity. */
export function K1Chip({ chip }: { chip: K1ChipOut }) {
  return <span className="kit-k1" style={CHIP} title={chip.hover}>{chip.face}</span>;
}
/** K2: evidence glyph + reason (■ disclosed, ◇ inferred). */
export function K2Glyph({ text, hover }: { text: string; hover: string }) {
  return <span className="kit-k2" style={{ fontSize: 10, color: "var(--ink-muted)" }} title={hover}>{text}</span>;
}
/** K3: flow word. */
export function K3Chip({ flow }: { flow: K3FlowOut }) {
  return <span className="kit-k3" style={flow.calm ? QUIET : CHIP} title={flow.hover}>{flow.face}</span>;
}
/** K6: study stamp (the study's own label is shown only in the hover; the face is the maturity word). */
export function K6Stamp({ stamp }: { stamp: K6StudyOut }) {
  return <span className="kit-k6" style={QUIET} title={stamp.hover}>{stamp.face}</span>;
}
/** Calm line for a kit chip whose data is not served or not built: named once per panel. */
export function KitCalm({ text }: { text: string }) {
  return <span className="kit-calm" style={{ fontSize: 10, color: "var(--ink-muted)", fontStyle: "italic" }}>{text}</span>;
}

import type { DecisionRow } from "@/lib/decisions";
import { k1For, k2For, k3For, type StructureDoc } from "@/lib/chips";

/** K1 chip and K2 glyph for one subject, from decisions.json. Renders nothing when the record has no row for it. */
export function KitRow({ rows, sym, lane }: { rows: DecisionRow[]; sym: string; lane?: string }) {
  const k = k1For(rows, sym, lane);
  if (!k) return null;
  const e = k2For(k.row);
  return (
    <span style={{ display: "inline-flex", gap: 4, alignItems: "center", flexWrap: "wrap" }}>
      <K1Chip chip={k.chip} />
      {e && <K2Glyph text={e.face} hover={e.hover} />}
    </span>
  );
}
/** K3 flow chip, or the calm line when structure.json is not served. Nothing when the stock has no flow block. */
export function FlowChip({ st, sym }: { st: StructureDoc | null | undefined; sym: string }) {
  if (st === null) return <KitCalm text="flow and shape reads: structure.json not served yet" />;
  const k = k3For(st, sym);
  return k ? <K3Chip flow={k} /> : null;
}
