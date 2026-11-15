/* One fetch per data file per page load. A failed load is forgotten so the next mount retries. */
import { useEffect, useState } from "react";
import { freshKey, loadData } from "@/lib/freshData";

const cache = new Map<string, Promise<unknown>>();
export function loadJsonOnce<T>(url: string, nightlyOnly = false): Promise<T> {
  const key = nightlyOnly ? `${url}|nightly` : url;
  let p = cache.get(key) as Promise<T> | undefined;
  if (!p) {
    const rel = /^\/data\/(.+)$/.exec(url)?.[1];
    /* a payload with a fresh cloud copy: the one fresh-aware loader (lib/freshData); missing reads as an error, as before */
    p = rel && freshKey(rel) && !nightlyOnly ? loadData<T>(rel).then((d) => { if (d == null) throw new Error("missing"); return d; })
      : fetch(url).then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() as Promise<T>; });
    cache.set(key, p);
    p.catch(() => cache.delete(key));
  }
  return p;
}

/** nightlyOnly: read web/public/data even where a fresh cloud copy exists (a view whose other inputs are nightly) */
export function useJsonOnce<T>(url: string | null, nightlyOnly = false): { data: T | null; err: string | null } {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    setData(null); setErr(null);
    if (!url) return;
    let live = true;
    loadJsonOnce<T>(url, nightlyOnly).then((d) => { if (live) setData(d); }).catch((e: unknown) => { if (live) setErr(String(e)); });
    return () => { live = false; };
  }, [url, nightlyOnly]);
  return { data, err };
}
