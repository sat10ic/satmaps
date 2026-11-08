import "./visual_primitives.css";

/* VG-06: proportional R-multiple execution ruler. Replaces the 11-row plan <dl>.
   Geometry only: -1R risk segment, 0R blue divider, +nR reward segment, supply tick, last-price marker. */
export interface RulerGeometry {
  last?: number | null;
  stop?: number | null;
  trigger?: number | null;
  target?: number | null;
  supply?: number | null;
  supplyR?: number | null;
  openSky?: boolean | null;
  shares?: number | null;
  sharesHover?: number | null;
  riskRupees?: number | null;
  riskPct?: number | null;
  rewardR?: number | null;
}

const inr = (v: number) => `₹${v >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : v.toFixed(2)}`;
const pct = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;

export function TradePlanRuler({ g }: { g: RulerGeometry }) {
  const { last, stop, trigger, target, supply } = g;
  if (!stop || !trigger || stop >= trigger) return null;
  const risk = trigger - stop;
  const ceiling = Math.max(target ?? trigger + 3 * risk, supply ?? 0, last ?? trigger);
  const span = Math.max(ceiling - stop, risk * 1.2);
  const at = (v: number) => Math.max(0, Math.min(100, ((v - stop) / span) * 100));
  const riskFrac = (risk / span) * 100;
  const rewardR = g.rewardR ?? (target ? (target - trigger) / risk : null);
  const targetLabel = rewardR != null ? `+${rewardR.toFixed(1)}R REWARD` : "REWARD";
  const riskPct = g.riskPct ?? (stop / trigger - 1) * 100;
  const toTrig = last != null ? ((last / trigger - 1) * 100) : null;
  const supplyAt = supply ? at(supply) : null;
  const canShowSupplyTick = supplyAt != null && supplyAt > riskFrac + 3 && supplyAt < 99;

  return (
    <div className="vz-rr">
      <div className="vz-rr-head">
        <span>
          {last != null ? `▼ LAST ${inr(last)}` : "▼ LAST –"}
          {toTrig != null && <span className="is-muted"> ({pct(toTrig)} to trigger)</span>}
        </span>
        <span className="is-muted">
          <span title={!g.shares && g.sharesHover ? `${g.sharesHover} shares in the sized plan. Shown on READY cards only.` : undefined}>{g.shares ? `${g.shares} sh · ` : ""}</span>
          {g.riskRupees ? `${inr(g.riskRupees)} risk` : "risk n/a"}
        </span>
      </div>
      <div className="vz-rr-track" role="img"
        aria-label={`Risk one R is ${riskPct.toFixed(1)} percent down to ${inr(stop)}, reward ${rewardR?.toFixed(1) ?? "–"} R up to ${target ? inr(target) : "the target"}`}>
        <div className="vz-rr-risk" style={{ width: `${riskFrac}%` }}>−1R {riskPct.toFixed(1)}%</div>
        <div className="vz-rr-reward" style={{ width: `${100 - riskFrac}%` }}>{targetLabel}</div>
        <span className="vz-rr-zero" style={{ left: `calc(${riskFrac}% - 1.5px)` }} aria-hidden="true" />
        {canShowSupplyTick && <span className="vz-rr-supply" style={{ left: `${supplyAt}%` }} aria-hidden="true" />}
        {last != null && <span className="vz-rr-last" style={{ left: `${at(last)}%` }} aria-hidden="true">▼</span>}
      </div>
      <div className="vz-rr-foot">
        <span>STOP <b>{inr(stop)}</b></span>
        <span>TRIGGER <b>{inr(trigger)}</b></span>
        <span>{g.openSky ? "1ST SUPPLY clear" : g.supply ? <>1ST SUPPLY <b>{inr(g.supply)}</b>{g.supplyR != null ? ` (+${g.supplyR.toFixed(1)}R)` : ""}</> : "1ST SUPPLY n/a"}</span>
      </div>
    </div>
  );
}

/* VG-06b: past volume at price, 4 buckets from -1R to +4R. Overhead buckets stay red. */
export interface VosrProfile {
  supplyBins?: number[] | null;
  vosrRatio?: number | null;
  bandLow?: number | null;
  bandHigh?: number | null;
  openSky?: boolean | null;
}

export function VosrSupplyProfile({ room }: { room?: VosrProfile | null }) {
  const bins = room?.supplyBins;
  if (!bins?.length) {
    return <div className="vz-vosr-cap"><span>PAST VOLUME AT PRICE</span><span>{room?.openSky ? "no shelf above" : "not measured"}</span></div>;
  }
  const max = Math.max(...bins, 1);
  const share = room?.vosrRatio;
  return (
    <div>
      <div className="vz-vosr" role="img" aria-label={`Past volume by price. ${share == null ? "" : `${Math.round(share * 100)} percent sits above the trigger.`}`}>
        {bins.map((v, i) => (
          <i key={i} className={i < 1 ? "" : "is-over"}><em style={{ height: `${Math.max(3, (v / max) * 100)}%` }} /></i>
        ))}
      </div>
      <div className="vz-vosr-cap">
        <span>−1R</span><span>{share == null ? "share above n/a" : `${Math.round(share * 100)}% above trigger`}</span><span>+4R</span>
      </div>
    </div>
  );
}
