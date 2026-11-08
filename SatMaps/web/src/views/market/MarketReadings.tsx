import { HoverTerm } from "@/components/HoverTerm";
import { stateVector } from "@/lib/polyEngine";
import { plain } from "@/lib/plain";

export function Band({ value, label }: { value: number | null; label: string }) {
  return <span className="mk-band" role="img" aria-label={label}><span /><span /><span />{value != null && <i style={{ left: `${Math.max(0, Math.min(100, value))}%` }} />}</span>;
}

export function MarketGauges({ ms }: { ms: unknown }) {
  const cells = stateVector(ms).filter(c => c.k !== "router" && c.k !== "phase");
  return <div className="mk-gauges">{cells.map(c => {
    const word = c.pct == null ? "not read yet" : c.k === "fii" ? c.pct > 50 ? "buying" : "selling" : c.k === "thrust" ? c.pct === 100 ? "strong buying day" : "no strong buying day" : c.k === "hurst" ? Number(c.value).toFixed(2) === "0.50" ? "near random" : Number(c.value) < .5 ? "reversing" : "persistent" : c.pct < 33 ? c.k === "vix" ? "calm" : "low" : c.pct > 67 ? "high" : "normal";
    const label = c.k === "vix" ? "Market nerves" : c.k === "corr" ? "Stocks moving together" : c.k === "fii" ? "Foreign cash: today only (1 session)" : c.k === "thrust" ? "Strong buying / washout" : c.label;
    return <div key={c.k}><HoverTerm term={c.label} detail={`${c.value}. ${c.tip}. Band position: ${c.pct ?? "not read"}${c.mark != null ? `; reference ${c.mark}` : ""}. Display zones are descriptive only.`}><b>{label}: {word}</b></HoverTerm><Band value={c.pct} label={`${label}: ${c.value}`} /><span>{c.value.replace(/ · .*pct.*/, "").replace(/ sd/, "").replace(/no thrust/g,"no strong buying").replace(/thrust/g,"strong buying")}</span></div>;
  })}</div>;
}

/** Only exact sensor keys qualify; Hurst and ordinary correlation are never substitutes. */
export function sensor(docs: unknown[], keys: string[]): unknown {
  for (const doc of docs) {
    if (!doc || typeof doc !== "object" || Array.isArray(doc)) continue;
    const obj = doc as Record<string, unknown>;
    for (const key of keys) if (obj[key] != null) {
      const raw = obj[key];
      const value = raw && typeof raw === "object" && "value" in raw ? (raw as { value: unknown }).value : raw;
      if (value != null && (typeof value === "boolean" || typeof value === "number" && Number.isFinite(value))) return value;
    }
    const found = sensor(Object.values(obj), keys);
    if (found != null) return found;
  }
  return null;
}

export function StockBehaviour({ docs }: { docs: unknown[] }) {
  const pca = sensor(docs, ["pc1_share", "pc1", "pca_absorption", "absorption_ratio"]);
  const vol = sensor(docs, ["garch", "garch_vol", "cond_vol", "conditional_volatility"]);
  const volPct = sensor(docs, ["garch_pctile_1y", "cond_vol_pctile_1y"]);
  const stop = sensor(docs, ["stop_trust", "stops_reliable"]);
  return <section className="mk-behaviour" aria-label="How stocks are behaving"><h2>How stocks are behaving</h2><div>
    <article><h3>Moving as a herd or on their own</h3>{typeof pca === "number" ? <HoverTerm term="PC1 share" detail={`${plain("PC1 share").hover} Value: ${pca}`}><Band value={100-(pca <= 1 ? pca*100 : pca)} label="herd ← mixed → independent" />herd ← mixed → independent</HoverTerm> : <p>Herd behaviour: not computed nightly yet</p>}</article>
    <article><h3>How jumpy prices are</h3>{typeof vol === "number" ? <HoverTerm term="GARCH vol" detail={`${plain("GARCH vol").hover} Value: ${vol}; annual percentile ${volPct ?? "not available"}`}><Band value={typeof volPct === "number" ? volPct : null} label="calm ← usual → jumpy" />{typeof volPct === "number" ? "calm ← usual → jumpy" : "Yearly comparison not available yet"}</HoverTerm> : <p>Price jumps: not computed nightly yet</p>}</article>
    <article><h3>How reliable stops are today</h3>{typeof stop === "boolean" ? <HoverTerm term="stop_trust" detail={plain("stop_trust").hover}>{stop ? "Stops are reliable today" : "Stops are getting hit by noise"}</HoverTerm> : <p>Stop reliability: not computed nightly yet</p>}</article>
  </div></section>;
}
