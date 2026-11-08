import { useSelection } from "@/lib/store";
import { fmtNum, type Pack, type Unit } from "@/lib/pack";

/* Selected-name drawer: shared selection from any view fills this rail.
   Plain-language value first, exact field beneath (owner jargon rule). */
export function DetailView({ pack }: { pack: Pack }) {
  const sel = useSelection();
  const unit = sel.symbol ? pack.units.find((u) => u.symbol === sel.symbol) : null;
  if (!unit) return null;
  return <StockDetail unit={unit} pack={pack} />;
}

function StockDetail({ unit, pack }: { unit: Unit; pack: Pack }) {
  const rank = unit.industry_rank;
  return (
    <aside className="satmaps-panel satmaps-detail" aria-label={`Selected: ${unit.symbol}`}>
      <h2>{unit.symbol} <span className="satmaps-sub">{unit.sub_industry}</span></h2>
      <table className="satmaps-stat satmaps-num">
        <tbody>
          <tr><th scope="row">Price</th><td>{fmtNum(unit.px)}</td><td>{unit.c1 >= 0 ? "+" : ""}{fmtNum(unit.c1)}% today</td></tr>
          <tr><th scope="row">3-mo relative strength</th><td>{fmtNum(unit.rs63_pp, 1)} pp</td><td>top {fmtNum(100 - unit.rs63_pctile, 0)}% of market</td></tr>
          <tr><th scope="row">3-wk relative strength</th><td>{fmtNum(unit.rs20_pp, 1)} pp</td><td>top {fmtNum(100 - unit.rs20_pctile, 0)}%</td></tr>
          <tr><th scope="row">Activity (20-day)</th><td>{fmtNum(unit.rvol20, 2)}x</td><td>vs its own normal</td></tr>
          <tr><th scope="row">Traded value (20-day avg)</th><td>₹ {fmtNum(unit.adtv_cr, 1)} Cr</td></tr>
        </tbody>
      </table>
      {unit.pillars?.length ? (
        <ul className="satmaps-pillars">
          {unit.pillars.map((p) => (
            <li key={p.key}>
              <strong>{p.label}</strong> <span>{p.value}</span>
              {p.note ? <em className="satmaps-note">{p.note}</em> : null}
            </li>
          ))}
        </ul>
      ) : null}
      {unit.replay?.length ? (
        <details className="satmaps-raw">
          <summary>Session history ({unit.replay.length} rows)</summary>
          <table className="satmaps-stat satmaps-num">
            <thead>
              <tr><th>Session</th><th>Price</th><th>3-mo (pp)</th><th>Activity</th><th>Setups</th></tr>
            </thead>
            <tbody>
              {unit.replay.slice().reverse().map((r, i) => (
                <tr key={`${r.session}-${i}`}>
                  <td>{r.session}</td>
                  <td>{fmtNum(r.px)}</td>
                  <td>{fmtNum(r.rs63_pp, 1)}</td>
                  <td>{fmtNum(r.rvol20, 2)}x</td>
                  <td>{r.setups.length ? r.setups.join(", ") : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      ) : null}
      <p className="satmaps-hint">
        {pack.source_disclosure.length > 180 ? pack.source_disclosure.slice(0, 180) + "…" : pack.source_disclosure}
      </p>
      {rank ? (
        <p className="satmaps-hint">Rank {rank.rank_within_industry} of {rank.industry_universe_size} in {rank.industry}.</p>
      ) : null}
    </aside>
  );
}
