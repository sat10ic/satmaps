import { useMemo, useState } from "react";
import { MetricCard } from "@/components/arc/metric-card/metric-card";
import SegmentedControl from "@/components/arc/segmented-control/segmented-control";
import { territoryMetric, orderRows, fmtNum, type Pack, type Dir, type MetricKey } from "@/lib/pack";
import type { Territory } from "@/lib/pack";

const ORDERABLES: { key: MetricKey; label: string }[] = [
  { key: "median_rs63_pp", label: "3-mo strength" },
  { key: "median_rs20_pp", label: "3-wk strength" },
  { key: "turnover_cr", label: "Traded value" },
  { key: "member_count", label: "Cohort size" },
  { key: "richness", label: "Richness" },
];

/* Derived membership exactly as the pack declares it — ordering never redefines
   who is top or emerging (owner constraint; display order only). */
function topAndEmerging(territories: Territory[]) {
  const sorted = orderRows(territories, (t) => t.median_rs63_pp, "desc", (t) => t.name);
  const top = sorted.filter((t) => t.richness >= 2).slice(0, 5);
  const emerging = sorted.filter((t) => t.richness < 2).slice(0, 5);
  return { top, emerging, sorted };
}

export function TodayView({ pack, onOpenIndustry }: { pack: Pack; onOpenIndustry: (id: string) => void }) {
  const [metric, setMetric] = useState<MetricKey>("median_rs63_pp");
  const [dir, setDir] = useState<Dir>("desc");
  const { top, emerging } = useMemo(() => topAndEmerging(pack.territories), [pack]);

  const orderList = useMemo(
    () => orderRows(pack.territories, territoryMetric[metric].value, dir, (t) => t.name),
    [pack, metric, dir],
  );

  const breadth = pack.regime.breadth_above50;
  const adv = 0, dec = 0; // pack does not declare net advances; cards only show declared values

  return (
    <section className="satmaps-view" aria-label="Today">
      <div className="satmaps-cards">
        <MetricCard label="Market state" value={breadth} suffix="%" context={`shares above 50-day average · regime ${pack.regime.regime} (${pack.regime.substate})`} />
        <MetricCard label="Industries in cohort" value={pack.territories.length} context={`${pack.universe.symbols_in_cohort} names · basis: ${pack.universe.basis}`} />
        <MetricCard label="Strongest industry (3-mo)" value={top[0]?.median_rs63_pp ?? 0} suffix=" pp" context={top[0]?.name ?? "no declared industry"} />
        {adv + dec > 0 ? null : null}
      </div>

      <div className="satmaps-panel">
        <h2>Top &amp; emerging industries — sorted by your choice</h2>
        <p className="satmaps-hint">Ordering changes only the display order below. Membership and all values stay as the pack declares.</p>
        <div className="satmaps-controls">
          <SegmentedControl
            label="Order by"
            options={ORDERABLES.map((o) => ({ value: o.key, label: o.label }))}
            value={metric}
            onValueChange={(v: string) => setMetric(v as MetricKey)}
          />
          <SegmentedControl
            label="Direction"
            options={[{ value: "desc", label: "Descending" }, { value: "asc", label: "Ascending" }]}
            value={dir}
            onValueChange={(v: string) => setDir(v as Dir)}
          />
        </div>
        <ol className="satmaps-order-list">
          {orderList.map((t, i) => {
            const m = territoryMetric[metric];
            const v = m.value(t);
            const inTop = top.some((x) => x.id === t.id);
            const inEmerging = emerging.some((x) => x.id === t.id);
            return (
              <li key={t.id}>
                <button type="button" className="satmaps-row" onClick={() => onOpenIndustry(t.id)}>
                  <span className="satmaps-rank">{i + 1}</span>
                  <span className="satmaps-name">{t.name}</span>
                  {inTop ? <span className="satmaps-tag satmaps-tag-top">Top</span> : null}
                  {inEmerging ? <span className="satmaps-tag satmaps-tag-emerging">Emerging</span> : null}
                  <span className="satmaps-val satmaps-num">
                    {fmtNum(v, metric === "member_count" || metric === "richness" ? 0 : 2)}
                    {m.unit ? ` ${m.unit}` : ""}
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
        <details className="satmaps-raw">
          <summary>Top 5 by declared 3-mo strength</summary>
          <ul>
            {top.map((t) => (
              <li key={t.id}>{t.name} — {fmtNum(t.median_rs63_pp)} pp · tier {t.richness}</li>
            ))}
          </ul>
          <ul>
            {emerging.map((t) => (
              <li key={t.id}>{t.name} — {fmtNum(t.median_rs63_pp)} pp · tier {t.richness}</li>
            ))}
          </ul>
        </details>
      </div>
    </section>
  );
}
