/* Cross-screen filter for the engine (design/PE_UI_INTERLINK_SPEC_2026-11-01.md section 2): one hash parameter, ?eng=<SETUP_ID>.
   The hash keeps the route name (#setups, #market, ...) and every other parameter; clearing removes only eng. */
import { useCallback, useEffect, useState } from "react";

/** The eng value in a hash such as "#setups?eng=MANAS_BOTTOM_REVERSAL", or null. */
export function engFromHash(hash: string): string | null {
  const q = hash.replace(/^#/, "").split("?")[1];
  if (!q) return null;
  const v = new URLSearchParams(q).get("eng");
  return v && /^[A-Z0-9_]+$/.test(v) ? v : null;
}

/** The same hash with eng set (or removed when id is null). The route part is kept as it is. */
export function hashWithEng(hash: string, id: string | null): string {
  const [route = "", q = ""] = hash.replace(/^#/, "").split("?");
  const p = new URLSearchParams(q);
  if (id) p.set("eng", id); else p.delete("eng");
  const s = p.toString();
  return `#${route}${s ? `?${s}` : ""}`;
}

/** [current eng, setEng]. setEng writes the hash with replaceState (no history spam) and notifies this hook. */
export function useEngineFilter(): [string | null, (id: string | null) => void] {
  const [eng, setEngState] = useState<string | null>(() => (typeof window === "undefined" ? null : engFromHash(window.location.hash)));
  useEffect(() => {
    const f = () => setEngState(engFromHash(window.location.hash));
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  const setEng = useCallback((id: string | null) => {
    if (typeof window === "undefined") return;
    try { window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}${hashWithEng(window.location.hash, id)}`); } catch { /* ignore */ }
    setEngState(id);
  }, []);
  return [eng, setEng];
}
