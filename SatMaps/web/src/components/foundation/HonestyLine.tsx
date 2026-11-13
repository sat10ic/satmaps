/* Honesty line (UX v2 section 2.10, element G-HON): on every screen, directly under the mast.
   What: ... · Do: ... · Producing: yes | not yet proven | stale since <d> | failed · <n> <unit> (<file>) · built <time> */
import { useEffect, useState } from "react";
import { useFreshness } from "@/components/freshness/Freshness";
import { loadJson } from "@/lib/fileMeta";
import { loadDecisions, type DecisionsLoad } from "@/lib/decisions";
import { honestyModel, SCREEN_FILES, type FileState, type HonestyOut } from "@/lib/honesty";
import { HoverTerm } from "@/components/HoverTerm";
import { dayLabel } from "@/lib/honesty";
import { hooks } from "@/lib/testhooks";
import { useLook } from "@/components/nav/useLook";
import "@/components/nav/nav-clean.css";

export function useHonestyModel(screen: string, o: { unproven?: boolean; files?: string[]; primary?: string } = {}): HonestyOut {
  const F = useFreshness();
  const def = SCREEN_FILES[screen] ?? { files: [], primary: "" };
  const files = o.files ?? def.files, primary = o.primary ?? def.primary, key = files.join("|");
  const [loaded, setLoaded] = useState<Record<string, unknown | null>>({});
  const [dr, setDr] = useState<DecisionsLoad | null>(null);
  useEffect(() => {
    let live = true;
    files.forEach((f) => void loadJson(f).then((j) => live && setLoaded((p) => (f in p ? p : { ...p, [f]: j }))));
    void loadDecisions().then((d) => live && setDr(d));
    return () => { live = false; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  /* the plan-stale flags the old FreshStrip set on <html> (stale-plan greying reads them) */
  useEffect(() => {
    if (!F) return; const stale = (F.screens.setups?.as_of ?? "") < F.expected;
    document.documentElement.dataset.planStale = stale ? "1" : "0"; document.documentElement.dataset.planDate = F.screens.setups?.as_of ?? "";
  }, [F]);
  const fs: FileState[] = files.map((f) => ({ file: f, json: f in loaded ? loaded[f] : undefined }));
  return honestyModel({ screen, F, files: fs, primary, unproven: o.unproven, dr });
}

export function HonestyLineView({ m, what, doText, el = "G-HON" }: { m: HonestyOut; what: string; doText: string; el?: string }) {
  const warn = m.kind === "stale" || m.kind === "failed";
  const evidence = `${m.kind === "not yet proven" ? "No rule here is proven yet" : `Producing: ${m.text}`}. ${m.count ? `${m.count.n.toLocaleString("en-IN")} ${m.count.unit} (${m.count.file}).` : ""} ${m.built ? `built ${m.built}.` : ""} Older inputs: ${m.older.join(", ") || "none"}. Missing: ${m.missing.join(", ") || "none"}. ${m.drNote ?? ""}`;
  const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1).replace(/[.]+$/, "");
  /* clean look: the same words, warning and disclosure as one quiet line on the content column (nav-clean.css) */
  const clean = useLook() === "clean";
  return <div className={clean ? "sn-hon" : "hon"} {...hooks(el)} data-hon="1" data-producing={m.kind} role="status">
    <HoverTerm term="Data behind this screen" detail={evidence}>{cap(what)}. {cap(doText)}. Data as of {dayLabel(m.asOf)} close.</HoverTerm>
    {warn && <span className="is-warn">{m.failed ? "Last build failed." : `Data is from ${dayLabel(m.asOf)}; the latest close is not available.`}</span>}
    {m.loading && <span>Data is loading.</span>}
    <details><summary>Data behind this screen</summary><div>{evidence}</div></details>
  </div>;
}

export function HonestyLine({ screen, what, doText, unproven, files, primary, el }: { screen: string; what: string; doText: string; unproven?: boolean; files?: string[]; primary?: string; el?: string }) {
  const m = useHonestyModel(screen, { unproven, files, primary });
  return <HonestyLineView m={m} what={what} doText={doText} el={el} />;
}
