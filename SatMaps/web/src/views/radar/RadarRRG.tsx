import { rrgQuadrantWord } from "@/lib/plain";
/* Relative Rotation Graph (RRG) - Wave F8.
 * 4 quadrants: Leading (top right), Weakening (bottom right), Lagging (bottom left), Improving (top left).
 * Fallback when rrg[] data is absent: "needs 30 sessions of group strength; has 0".
 */

export interface RrgItem {
  id: string;
  name: string;
  ratio: number; // RS-ratio (x-axis, benchmark 100)
  momentum: number; // RS-momentum (y-axis, benchmark 100)
  tail?: [number, number][];
}

export function RadarRRG({ rrg, sessions }: { rrg?: RrgItem[] | null; sessions?: number | null }) {
  if (!rrg || rrg.length === 0) {
    return (
      <section className="cm-card rd-card rd-rrg" aria-label="Relative Rotation Graph">
        <div className="cm-h">
          <h2 title="Relative Rotation Graph (RRG)">Rotation: which groups are moving in or out</h2>
          <span className="cm-sub">4-quadrant momentum vs ratio</span>
        </div>
        <div
          className="cm-empty"
          style={{
            padding: "24px 16px",
            textAlign: "center",
            color: "var(--text-muted)",
            font: "var(--fs-meta) var(--font-mono)",
          }}
        >
          {sessions != null && sessions >= 30 ? `${sessions} sessions of group history; the rrg[] builder is not built yet` : `needs 30 sessions of group strength; has ${sessions ?? "no count"}`}
        </div>
      </section>
    );
  }

  return (
    <section className="cm-card rd-card rd-rrg" aria-label="Relative Rotation Graph">
      <div className="cm-h">
        <h2 title="Relative Rotation Graph (RRG)">Rotation: which groups are moving in or out</h2>
        <span className="cm-sub" title="RRG = Relative Rotation Graph. Score-based vs the other groups; provisional (cluster_radar.py rrg[]).">right = stronger than the market · up = speeding up · provisional</span>
      </div>
      <div
        className="rd-rrg-plot"
        style={{
          position: "relative",
          height: 200,
          border: "1px solid var(--hair)",
          margin: "8px 0",
          background: "var(--paper)",
        }}
      >
        <div style={{ position: "absolute", top: 6, right: 8, fontSize: 10, fontWeight: 700, color: "var(--text-muted)" }}>{rrgQuadrantWord("LEADING")}</div>
        <div style={{ position: "absolute", bottom: 6, right: 8, fontSize: 10, fontWeight: 700, color: "var(--text-muted)" }}>{rrgQuadrantWord("WEAKENING")}</div>
        <div style={{ position: "absolute", bottom: 6, left: 8, fontSize: 10, fontWeight: 700, color: "var(--text-muted)" }}>{rrgQuadrantWord("LAGGING")}</div>
        <div style={{ position: "absolute", top: 6, left: 8, fontSize: 10, fontWeight: 700, color: "var(--text-muted)" }}>{rrgQuadrantWord("IMPROVING")}</div>
        <div style={{ position: "absolute", top: 0, bottom: 0, left: "50%", width: 1, borderLeft: "1px dashed var(--hair)" }} />
        <div style={{ position: "absolute", left: 0, right: 0, top: "50%", height: 1, borderTop: "1px dashed var(--hair)" }} />
        {rrg.map((pt) => {
          const leftPct = Math.max(8, Math.min(92, 50 + (pt.ratio - 100) * 4));
          const topPct = Math.max(8, Math.min(92, 50 - (pt.momentum - 100) * 4));
          return (
            <div
              key={pt.id}
              style={{
                position: "absolute",
                left: `${leftPct}%`,
                top: `${topPct}%`,
                transform: "translate(-50%, -50%)",
                cursor: "pointer",
              }}
              title={`${pt.name}: ratio ${pt.ratio.toFixed(1)}, momentum ${pt.momentum.toFixed(1)}`}
            >
              <div style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--ink)", margin: "0 auto" }} />
              <span style={{ fontSize: 9, whiteSpace: "nowrap", display: "block" }}>{pt.name}</span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
