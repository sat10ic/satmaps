import { useEffect, useMemo, useState } from "react";
import { computeFlow, emergingThemes, type Flow, type Slice, type Row, type Group } from "@/lib/todaySlice";
import { useSetups, LeadersByTheme } from "../setups/focus";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { EmergingClassic, ThemeRow, Rail, LEADERS_H } from "./TodayScreen";

/* LAB › Retired for TODAY (UX overhaul 8 Nov): the CLASSIC emerging cards, the CLASSIC tick rows, the legacy rail blocks and the
   v1 leaders board, moved out of TODAY and rendered unchanged (same components, same data, same hovers). */
export function RetiredTodayViews() {
  const [open, setOpen] = useState(false);
  return <details className="cm-card lb-retired" onToggle={(e) => setOpen(e.currentTarget.open)}>
    <summary>Retired TODAY views · moved 8 Nov 2026</summary>
    {open && <RetiredTodayContent />}
  </details>;
}

function RetiredTodayContent() {
  const [slice, setSlice] = useState<Slice | null>(null);
  const FZ = useSetups();
  useEffect(() => {
    fetch("/data/today_slice.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setSlice).catch(() => setSlice(null));
  }, []);
  const themeFlow = useMemo(() => (slice ? computeFlow(slice.groups.theme) : new Map<string, Flow>()), [slice]);
  const emerging = useMemo(() => (slice ? emergingThemes(slice.groups.theme, themeFlow) : []), [slice, themeFlow]);
  const rowsBy = useMemo(() => new Map((slice?.rows ?? []).map((r: Row) => [r.s, r])), [slice]);
  const classicTop: Group[] = useMemo(() => (slice ? slice.groups.theme.filter((g) => g.count >= 5 && g.name !== "(unmapped)")
    .sort((a, b) => (b.win["1D"]?.tw ?? -Infinity) - (a.win["1D"]?.tw ?? -Infinity)).slice(0, 6) : []), [slice]);
  if (!slice) return <p>Loading the retired TODAY views…</p>;
  const noop = () => {};
  return <>
    <p>CLASSIC emerging cards (reactor dial), CLASSIC tick rows (one tick per stock, 20-session barcode), the legacy rail blocks, and the v1 leaders board. Data and hovers unchanged.</p>
    <EmergingClassic list={emerging} flow={themeFlow} period="1D" onOpen={noop} mode="classic" setMode={noop} />
    <div className="td-trows">{classicTop.map((g, i) => <ThemeRow key={g.name} g={g} rank={i + 1} period="1D" flow={themeFlow.get(g.name)} onOpen={noop} mode="classic" />)}</div>
    {FZ && <details className="td-v1" open>
      <summary>Older leaders list (v1) · retired: no edge on pooled tests <EvidenceBadge id="theme_leader" /></summary>
      <section className="lt-board td-board" aria-label="Leaders by theme">
        <div className="lt-head"><h2>Leaders by theme</h2><p title="Plans are in the side panel; all lists in Setups.">{FZ.leaders.lol.length} leaders of leaders (8/8 trend checks, RS 90+, top-3 in a top-20 theme)</p></div>
        <LeadersByTheme rows={FZ.leaders.lol} height={LEADERS_H} onStock={noop} onTheme={noop} />
      </section>
    </details>}
    <Rail FZ={FZ} slice={slice} onStock={noop} onGroup={noop} onMarket={noop} rowsBy={rowsBy} />
  </>;
}
