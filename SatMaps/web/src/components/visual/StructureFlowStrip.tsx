import "./visual_primitives.css";

/* VG-07: the 10-sentence ChartNote becomes three measured cells.
   1) VCP contractions + dry-up   2) delivery / close range   3) accumulation vs distribution surge. */
export interface StructureFlow {
  depths?: number[] | null;
  shrinking?: boolean | null;
  vduRatio?: number | null;
  deliv?: number | null;
  dcr?: number | null;
  tightRun?: number | null;
  events?: string[] | null;      // ISO dates of the buying footprints the selection validated
  session?: string | null;
}

const dayGap = (a: string, b: string) => Math.max(0, Math.round((Date.parse(b) - Date.parse(a)) / 86400000));

export function StructureFlowStrip({ f }: { f: StructureFlow }) {
  const depths = (f.depths ?? []).slice(-4);
  const max = Math.max(...depths.map((d) => Math.abs(d)), 1);
  const deliv = f.deliv ?? null;
  const dcr = f.dcr ?? null;
  const dry = f.vduRatio;
  const events = f.events ?? [];
  const last = events.length ? events[events.length - 1] : null;
  const age = last && f.session ? dayGap(last, f.session) : null;

  return (
    <div className="vz-flow">
      <div>
        <h4>BASE</h4>
        <svg width="100%" height="20" viewBox="0 0 120 20" preserveAspectRatio="none" role="img"
          aria-label={depths.length ? `Pullback depths: ${depths.map((d) => d.toFixed(1)).join(", ")} percent.` : "Pullback depths not measured."}>
          {depths.length ? depths.map((d, i) => {
            const w = 120 / Math.max(depths.length, 3);
            const h = Math.max(2, (Math.abs(d) / max) * 18);
            return <rect key={i} x={i * w + 2} y={20 - h} width={w - 4} height={h}
              fill={i === depths.length - 1 ? "var(--up)" : "var(--ink)"} />;
          }) : <rect x="0" y="18" width="120" height="1.5" fill="var(--ink-muted)" />}
        </svg>
        <p title="Deepest pullback to the latest, then today's volume against its 50-day average">
          {depths.length ? depths.map((d) => `${Math.abs(d).toFixed(0)}`).join("→") + "%" : "no swings"}{dry != null && <span className={dry <= 0.65 ? "is-up" : ""}> {dry.toFixed(2)}×</span>}
        </p>
      </div>
      <div>
        <h4>DELIV</h4>
        <div className="vz-gauge" role="img" aria-label={deliv == null ? "Delivery share not measured" : `${Math.round(deliv)} percent of today's volume was delivered`}>
          <em style={{ width: `${Math.max(0, Math.min(100, deliv ?? 0))}%` }} />
          <u style={{ left: "50%" }} aria-hidden="true" />
        </div>
        <p>Deliv <b>{deliv == null ? "–" : `${Math.round(deliv)}%`}</b> · DCR <b>{dcr == null ? "–" : `${Math.round(dcr)}%`}</b></p>
      </div>
      <div>
        <h4>VOLUME</h4>
        <div className="vz-gauge" role="img" aria-label={age == null ? "No buying footprint in the last 60 sessions" : `Last buying footprint ${age} days ago`}>
          <em style={{ width: `${age == null ? 0 : Math.max(6, 100 - (age / 60) * 100)}%`, background: "var(--up)" }} />
        </div>
        <p>{age == null ? <b>none in 60d</b> : <><b className="is-up">{age}d ago</b> · {events.length} in 60d</>}</p>
      </div>
    </div>
  );
}
