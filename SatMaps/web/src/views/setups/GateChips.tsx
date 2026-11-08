/* Three pass / fail chips for a SETUPS "watch next" card (W3 Move 5). They replace the 4-line prose paragraph that every card repeated:
   [✓ RS 92 Fresh]  [✗ Wicks 0.70 noisy]  [✓ Pullback vol 0.58x]
   RS = 3-month strength (>= 70) read with rs_quality.json (earned on buying days, "Fresh", or stretched / borrowed); Wicks = features.json wickNoise (< 0.70 is clean enough for a breakout stop);
   Pullback vol = features.json pullbackVdu (down days at 65% of normal volume or less = selling dried up). The glyph and the word carry the verdict, never the colour alone.
   The full plain-English paragraph (chart note, legacy note, stock character) is in the stock drawer, one click away. All three readings are UNTESTED and provisional: descriptive, never a gate.
   Sources: ~/.claude/skills/lieflat-charts (SKILL 2: the finding is in the words, tick-and-cross grammar, no chart junk) and ~/.claude/skills/visualization-builder (one message per mark, direct labels). */
import { useFeatures } from "../today/edge/StockCharacter";
import { rsQualityOf, useRsQuality } from "@/lib/edges";

type Tone = "pass" | "fail" | "na";
const Chip = ({ tone, text, tip }: { tone: Tone; text: string; tip: string }) => <span className={`gc-chip is-${tone}`} title={tip}><i aria-hidden="true">{tone === "pass" ? "✓" : tone === "fail" ? "✗" : "–"}</i> {text}</span>;

export function GateChips({ s, rs }: { s: string; rs?: number | null }) {
  const F = useFeatures(), f = F?.stocks[s], RSQ = useRsQuality(), q = rsQualityOf(undefined, RSQ?.get(s));
  const r = rs ?? RSQ?.get(s)?.rs63 ?? null;
  const rsOk = r != null && r >= 70 && !(q?.warn);
  const rsWord = q ? q.word.split("-")[0]! : "";
  const wick = f?.wickNoise ?? null, vdu = f?.pullbackVdu ?? null;
  return (
    <span className="gc-chips" aria-label={`${s}: three quick checks`}>
      <Chip tone={r == null ? "na" : rsOk ? "pass" : "fail"} text={r == null ? "RS n/a" : `RS ${Math.round(r)}${rsWord ? " " + rsWord : ""}`} tip={`3-month strength ${r == null ? "unknown" : Math.round(r) + " of 100"}; passes at 70 or more and not stretched or borrowed.${q ? " " + q.tip : ""}`} />
      <Chip tone={wick == null ? "na" : wick < 0.7 ? "pass" : "fail"} text={wick == null ? "Wicks n/a" : `Wicks ${wick.toFixed(2)} ${wick < 0.7 ? "clean" : "noisy"}`} tip={`Median of (upper wick + lower wick) over the full range, 20 bars. Under 0.70 is clean enough for a breakout stop; 0.70 or more means hair-trigger candles (buy pullbacks, not breakout stops). Untested.`} />
      <Chip tone={vdu == null ? "na" : f?.vduOk ? "pass" : "fail"} text={vdu == null ? "Pullback vol n/a" : `Pullback vol ${vdu.toFixed(2)}x`} tip={`Median volume of the down days in the current pullback against the 50-day median. 0.65x or less means selling dried up. Untested.`} />
    </span>
  );
}
