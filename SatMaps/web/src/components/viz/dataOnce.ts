/* One fetch per data file per page load. A failed load is forgotten so the next mount retries. */
import { useEffect, useState } from "react";

const cache = new Map<string, Promise<unknown>>();
export function loadJsonOnce<T>(url: string): Promise<T> {
  let p = cache.get(url) as Promise<T> | undefined;
  if (!p) {
    p = fetch(url).then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() as Promise<T>; });
    cache.set(url, p);
    p.catch(() => cache.delete(url));
  }
  return p;
}

export function useJsonOnce<T>(url: string | null): { data: T | null; err: string | null } {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    setData(null); setErr(null);
    if (!url) return;
    let live = true;
    loadJsonOnce<T>(url).then((d) => { if (live) setData(d); }).catch((e: unknown) => { if (live) setErr(String(e)); });
    return () => { live = false; };
  }, [url]);
  return { data, err };
}
