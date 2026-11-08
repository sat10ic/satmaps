/* Three-way (or two-way) view picker for the concept ports. The first option is the default; the choice is kept per browser under the same
   storage key family as ViewToggle (sm.viz.<id>). Reading or writing storage never throws: a blocked store means the default for this visit. */
import { useCallback, useState, type KeyboardEvent, type ReactNode } from "react";
import { vizKey } from "./vizCore";

function readPick<K extends string>(id: string, keys: readonly K[], fallback: K): K {
  try {
    const v = globalThis.localStorage?.getItem(vizKey(id)) ?? null;
    return (keys as readonly string[]).includes(v ?? "") ? (v as K) : fallback;
  } catch { return fallback; }
}

export function useViewPick<K extends string>(id: string, keys: readonly K[], fallback: K = keys[0]!): [K, (k: K) => void] {
  const [val, setVal] = useState<K>(() => readPick(id, keys, fallback));
  const set = useCallback((k: K) => {
    setVal(k);
    try { globalThis.localStorage?.setItem(vizKey(id), k); } catch { /* storage blocked: the choice lasts for this view only */ }
  }, [id]);
  return [val, set];
}

export function ViewPick<K extends string>({ id, value, options, onChange, label = "View" }: {
  id: string; value: K; options: readonly (readonly [K, string])[]; onChange: (k: K) => void; label?: string;
}) {
  return (
    <span className="viz-seg cv-pick" role="group" aria-label={`${label} for ${id}`} data-viz-toggle={id}>
      {options.map(([k, text]) => {
        const on = value === k;
        const press = () => onChange(k);
        return (
          <span key={k} className={"viz-seg-opt" + (on ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={on} data-view={k}
            onClick={press} onKeyDown={(e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); press(); } }}>{text}</span>
        );
      })}
    </span>
  );
}

/* Renders only the chosen view. Views are plain children, so the unchosen one is not mounted and costs nothing. */
export function PickedView<K extends string>({ value, views }: { value: K; views: Record<K, ReactNode> }) {
  return <div className="cv-picked" data-view-active={value}>{views[value]}</div>;
}
