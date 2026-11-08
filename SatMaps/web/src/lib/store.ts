/* One selection store for the whole web dashboard — the same job the legacy
SELECTION_FABRIC does on the desk: click selects, other views read, no per-view state. */
import { useSyncExternalStore } from "react";

export type SelectionState = {
  symbol: string | null;
  industryId: string | null;
};

let state: SelectionState = { symbol: null, industryId: null };
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

export function selectSymbol(symbol: string | null) {
  state = { ...state, symbol: symbol && state.symbol === symbol ? state.symbol : symbol };
  if (state.symbol !== symbol) state = { ...state, symbol };
  else state = { ...state, symbol };
  emit();
}

export function selectIndustry(id: string | null) {
  state = { ...state, industryId: id };
  emit();
}

export function clearSelection() {
  state = { symbol: null, industryId: null };
  emit();
}

export function getSelection(): SelectionState {
  return state;
}

export function useSelection(): SelectionState {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    getSelection,
    getSelection,
  );
}
