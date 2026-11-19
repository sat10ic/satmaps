/* Honest dates on every clean card (15 Nov 2026, owner: "Why are you still working with 8 Nov data on the UI/tool").
   data_dates.json (web/tools/build_cloud_daily.py) holds the data date of every payload in web/public/data. Every clean card
   prints the date of the payload it reads (CARD_SRC below: card element id -> payloads, the first one is the card's own date);
   a date older than the newest price session is amber with "older than prices". The masthead pill reads the same file:
   "prices <day> · nightly <day>", with filings, index feed and studies in its hover. Display only: nothing is recomputed. */
import { useEffect, useState } from "react";
import { loadJson, peekJson } from "@/lib/fileMeta";
import { dateIn, freshKey, pickData, staleIn, type StaleInput } from "@/lib/freshData";

export interface DataDates {
  prices?: string; studies?: string; nightly?: string; index_feed?: string;
  other_feeds?: Record<string, string | null>; filings?: Record<string, string | null>; files?: Record<string, string | null>;
}
/** data_dates.json, fetched once per page load and shared (undefined = loading, null = missing) */
export function useDataDates(): DataDates | null | undefined {
  const [v, setV] = useState<DataDates | null | undefined>(undefined);
  useEffect(() => { if (typeof fetch !== "function") return; let live = true; void loadJson<DataDates>("data_dates.json").then((j) => { if (live) setV(j && typeof j === "object" && typeof j.prices === "string" ? j : null); }); return () => { live = false; }; }, []);
  return v;
}
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "2026-11-13" -> "13 Nov" */
export const dShort = (iso?: string | null) => (iso && /^\d{4}-\d{2}-\d{2}/.test(iso) ? `${Number(iso.slice(8, 10))} ${MON[Number(iso.slice(5, 7)) - 1]}` : "no date");

/* card element id -> the payloads it draws (first = the card's own date). Read from the code of each clean screen (15 Nov 2026);
   tools/ux_overhaul/verify_fresh_clean.cjs parses this map and checks every chip against data_dates.json. */
export const CARD_SRC: Record<string, string[]> = {
  /* MARKET */
  "MC-FRESH": ["cloud_market.json"], "MC-AXES": ["stock_axes.json"], "MC-MBI": ["tool_signals_daily.json", "cloud_market.json"],
  "MC-BREADTHC": ["monitor.json", "mood_calendar.json"], "MC-HOLDC": ["market_state.json"], "MC-READC": ["market_state.json"], "MC-BACKC": ["market_state.json"],
  "MC-SECC": ["monitor.json"], "MC-INDC": ["market_state.json"], "MC-MONEYC": ["flow_panel.json"], "MC-MORE": ["market_state.json", "monitor.json", "flow_panel.json"],
  /* TODAY */
  "TC-FRESH": ["cloud_movers.json", "poly_read.json"], "TC-SURGE": ["tool_signals_daily.json", "poly_read.json"],
  "TC-MOVESC": ["today_slice.json", "presence.json"], "TC-MARKETC": ["today_slice.json"], "TC-SCATTERC": ["today_slice.json"], "TC-CLIMBC": ["today_slice.json"], "TC-MORE": ["today_slice.json"],
  /* MAP */
  "PC-FRESH": ["cloud_groups.json"], "PC-TMC": ["today_slice.json"], "PC-ROTC": ["edge.json", "today_slice.json"], "PC-SLOPEC": ["today_slice.json"], "PC-PHC": ["edge.json"], "PC-MORE": ["today_slice.json", "edge.json"],
  /* RADAR */
  "RC-FRESH": ["cloud_groups.json"], "RC-ROTC": ["theme_tells.json", "cluster_radar.json"], "RC-TELLC": ["theme_tells.json"], "RC-TOGC": ["today_slice.json", "member_history.json@nightly"], "RC-ACTC": ["cluster_radar.json", "today_slice.json"],
  "RC-DETC": ["cluster_radar.json", "presence.json"], "RC-MORE": ["cluster_radar.json"],
  /* COMMAND */
  "CC-FRESH": ["cloud_buyers.json"], "CC-RANKED": ["presence.json", "stock_axes.json", "tool_signals_daily.json"], "CC-READYC": ["presence.json", "setups.json"], "CC-INDC": ["presence.json", "today_slice.json"],
  "CC-DIPC": ["snipe_ledger_summary.json"], "CC-COACHC": ["teachers.json"], "CC-MORE": ["presence.json"],
  /* TONIGHT */
  "TN-FRESH": ["cloud_buyers.json"], "TN-MARKET": ["market_state.json", "mood_calendar.json", "monitor.json"], "TN-WORKS": ["edge_book.json"], "TN-BUYERS": ["presence.json"],
  "TN-OPEN": ["edge_book.json", "decision_strip.json", "conviction.json", "stock_axes.json", "tool_signals_daily.json"], "TN-MORE": ["decision_strip.json"],
  /* IPO */
  "IC-FRESH": ["cloud_listings.json"], "IC-NEARC": ["ipo.json"], "IC-MAPC": ["ipo.json"], "IC-RECORDC": ["ipo.json"], "IC-WEEKC": ["ipo.json"], "IC-RESTC": ["ipo.json"], "IC-MORE": ["ipo.json"],
  /* EP */
  "EC-HOLDC": ["ep.json"], "EC-MULTC": ["ep.json"], "EC-BUYC": ["ep.json"], "EC-LISTC": ["ep.json"], "EC-D2C": ["ep.json"], "EC-MORE": ["ep.json"],
  /* FLOW */
  "FC-STACKC": ["setups.json"], "FC-ALLC": ["setups.json"], "FC-EDGEC": ["setups.json"], "FC-SHORTC": ["setups.json"], "FC-GROUPSC": ["setups.json", "today_slice.json"], "FC-MORE": ["setups.json"],
  /* SETUPS */
  "SC-MARKET": ["decision_strip.json", "market_state.json"], "SC-FUNNEL": ["setups.json"], "SC-CHECKS": ["setups.json"], "SC-DESK": ["setups.json", "stock_axes.json", "tool_signals_daily.json"], "SC-SWARM": ["setups.json"],
  "SC-WATCH": ["conviction.json"], "SC-COACH": ["teachers.json"], "SC-TRIGGERS": ["setups.json"], "SC-LEDGER": ["snipe_ledger_summary.json"], "SC-MORE": ["setups.json"],
  /* HOLDINGS */
  "HC-OPENC": ["positions_copilot.json"], "HC-ROOMC": ["positions_copilot.json"], "HC-EXITC": ["positions_copilot.json", "exit_versions.json"], "HC-WATCHC": ["conviction.json", "stock_axes.json", "tool_signals_daily.json"], "HC-MORE": ["positions_copilot.json"],
  /* LAB */
  "LC-LADDER": ["lab_provenance.json", "snipe_ledger_summary.json"], "LC-PAPER": ["lane_ledgers.json"], "LC-MOOD": ["snipe_ledger_summary.json"], "LC-STUDIES": ["lab_provenance.json"],
  "LC-LEDGER": ["snipe_ledger_summary.json"], "LC-MORE": ["lab_provenance.json", "edge_book.json"],
  "LC-F-HEAD": ["findings.json"], "LC-F-ZERO": ["findings.json"], "LC-F-TIGHT": ["findings.json"], "LC-F-TYPES": ["findings.json"], "LC-F-RULES": ["findings.json"], "LC-F-ONE": ["findings.json"],
  "LC-F-LEAD": ["findings.json"], "LC-F-EXPL": ["findings.json"], "LC-F-LISTS": ["findings.json"], "LC-F-COMBO": ["findings.json"], "LC-F-PAPER": ["findings.json"],
  /* LAB cards added by the findings task (they pass src={["findings.json"]} themselves); listed here so the date verifier knows them */
  "LL-ACCTS": ["findings.json"], "LL-MOM": ["findings.json"], "LL-SOFT": ["findings.json"], "LL-SETUPS": ["findings.json"],
  "LC-F-WAVE": ["findings.json"], "LC-F-GROUP": ["findings.json"], "LC-F-TOOLS": ["findings.json"], "LC-F-TRAP": ["findings.json"], "LC-F-REGIME": ["findings.json"],
  /* DESK */
  "DC-STALK": ["stalk.json"], "DC-THEMES": ["stalk.json"], "DC-FIRED": ["stalk.json"], "DC-FOLLOW": ["followup.json"], "DC-PAPER": ["paper_ledger.json"], "DC-PAPER-ASYM": ["paper_ledger_asym.json"],
  "DC-TONIGHT-LISTS": ["asym_board.json", "explosion_watch.json", "combo_pool.json"], "DC-ROUTER": ["teachers.json", "exit_versions.json"], "DC-EDGE": ["edge_book.json"],
  "DC-MARKET": ["market_state.json", "monitor.json"], "DC-TIMING": ["conviction.json"], "DC-WHY": ["conviction.json"], "DC-WATCHLIST": ["conviction.json", "bars/", "stock_axes.json", "tool_signals_daily.json"],
  "DC-SIZE": ["conviction.json", "setups.json"], "DC-DIP": ["edge_book.json"], "DC-ROOM": ["positions_copilot.json"],
  /* TONIGHT'S READ, STOCK, FORWARD PAPER */
  "RD-BOARD": ["poly_read.json"], "RD-TODO": ["poly_read.json"], "RD-LISTS": ["poly_read.json"], "RD-PAPER-CARD": ["paper_ledger_asym.json", "paper_ledger.json", "paper_ledger_who.json", "paper_ledger_wave.json"],
  "PP-CARD": ["paper_ledger_asym.json", "paper_ledger.json", "paper_ledger_who.json", "paper_ledger_wave.json"],
  "RD-PATTERNS": ["patterns_tonight.json"],
  "RD-ACCOUNTS": ["paper_portfolio_leaders.json", "paper_portfolio_dip.json", "paper_portfolio_core.json", "paper_portfolio_momentum.json", "paper_portfolio_momentum_soft.json"], "PP-ACCOUNTS": ["paper_portfolio_leaders.json", "paper_portfolio_dip.json", "paper_portfolio_core.json", "paper_portfolio_momentum.json", "paper_portfolio_momentum_soft.json"],
  "ST-AXES": ["stock_axes.json", "tool_signals_daily.json"], "ST-CARD": ["edge.json", "today_slice.json"],
};

/** parts of a card that come from a different day than its own payload, named on their own chip */
const FILE_WORD: Record<string, string> = { "stock_axes.json": "stock chips", "poly_read.json": "playbook tags", "tool_signals_daily.json": "tool readings",
  "member_history.json": "member dots", "features.json": "stock character", "rs_quality.json": "strength quality", "footprint/": "footprint", "kalman.json": "Kalman", "alerts.json": "alerts", "cluster_radar.json": "radar groups", "today_slice.json": "nightly slice" };
/* a payload data_dates.json does not list yet: its date is read from the payload's own _meta.session.
   fable: tool_signals_daily.json (web/tools/build_tool_signals_daily.py, 16 Nov) is not in data_dates.json; the dates builder
   (web/tools/build_cloud_daily.py) must add it — recorded in SatMaps/TASKS.md for the local machine. */
export const SELF_DATED = new Set(["tool_signals_daily.json", "paper_portfolio_leaders.json", "paper_portfolio_dip.json", "paper_portfolio_core.json", "paper_portfolio_momentum.json", "paper_portfolio_momentum_soft.json", "patterns_tonight.json"]);
interface CardDates { dates: Record<string, string | null>; fresh: Record<string, boolean>; stale: StaleInput[] }
/** the date of every payload a card reads: the fresh copy's date where the clean look reads one (lib/freshData), else data_dates.json,
 *  else (SELF_DATED) the payload's own date; plus every stale input those payloads name (_meta / _cloud inputs_stale) */
export function useCardDates(src: string[] | undefined, dd: DataDates | null | undefined): CardDates | undefined {
  const key = (src ?? []).join(",");
  const [v, setV] = useState<CardDates | undefined>(undefined);
  useEffect(() => {
    if (!src?.length || dd === undefined) return; let live = true;
    const files = dd?.files ?? {};
    void Promise.all(src.map(async (f): Promise<[string, string | null, boolean, StaleInput[]]> => {
      /* "<file>@nightly": the card reads the nightly file on purpose (a view whose other inputs are nightly) */
      if (f.endsWith("@nightly")) { const b = f.slice(0, -8); return [f, files[b] ?? null, false, []]; }
      if (freshKey(f)) { const pk = await pickData(f); return [f, pk.date ?? files[f] ?? null, pk.src === "fresh", pk.stale]; }
      if (f in files) { const doc = await peekJson(f); return [f, files[f] ?? null, false, doc ? staleIn(doc) : []]; }
      if (SELF_DATED.has(f)) { const doc = await loadJson(f); return [f, dateIn(doc), false, staleIn(doc)]; }
      const doc = await peekJson(f); return [f, null, false, doc ? staleIn(doc) : []];
    })).then((xs) => { if (!live) return; const stale: StaleInput[] = []; for (const x of xs) for (const s of x[3]) if (!stale.some((y) => y.id === s.id)) stale.push(s);
      setV({ dates: Object.fromEntries(xs.map((x) => [x[0], x[1]])), fresh: Object.fromEntries(xs.map((x) => [x[0], x[2]])), stale }); });
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, dd]);
  return v;
}
/** the small date chip of a card: the date of the payload it reads; amber "older than prices" when it is older than the newest price session;
 *  "+ older inputs" when a payload it reads names stale inputs (hover lists them with their dates) */
export function DataDate({ src, el = "DATA-DATE" }: { src: string[] | undefined; el?: string }) {
  const dd = useDataDates(), cd = useCardDates(src, dd);
  if (!src?.length) return null;
  const files = dd?.files ?? {}, prices = dd?.prices ?? null;
  const dOf = (f: string) => (cd?.dates && f in cd.dates ? cd.dates[f] ?? null : files[f] ?? null);
  const own = dOf(src[0]!), fresh = !!cd?.fresh?.[src[0]!];
  const older = !!own && !!prices && own < prices;
  const title = dd ? `Data date of this card: ${src.map((f) => `${f}${cd?.fresh?.[f] ? " (fresh cloud copy, data_fresh/)" : ""} ${dShort(dOf(f))}`).join(" · ")}. Newest prices: ${dShort(prices)} (data_dates.json).` : "data_dates.json not read";
  /* a part of the card drawn from a different day (e.g. 13 Nov stock chips on an 8 Nov list) gets its own small chip */
  const extra = dd && cd ? src.slice(1).filter((f) => FILE_WORD[f] && dOf(f) && dOf(f) !== own) : [];
  const stale = Array.isArray(cd?.stale) ? cd!.stale : [];
  const loading = dd === undefined || (!!dd && !cd);
  const chip = (
    <span className={`dd-chip${older ? " is-older" : ""}${own ? "" : " is-none"}`} data-el={el} data-src={src.join(",")} data-date={own ?? ""} data-older={older ? 1 : 0} data-fresh={fresh ? 1 : 0} title={title}>
      {loading ? "…" : own ? dShort(own) : "no date"}{older && <em data-share="label"> · older than prices</em>}
    </span>);
  if (!extra.length && !stale.length) return chip;
  return <span className="dd-wrap">{chip}{extra.map((f) => <span key={f} className={`dd-chip is-part${dOf(f)! < (prices ?? "") ? " is-older" : ""}`} data-el="DATA-DATE-PART" data-share="label" data-src={f} data-date={dOf(f)!} data-fresh={cd?.fresh?.[f] ? 1 : 0} title={`${FILE_WORD[f]} on this card: ${f}${cd?.fresh?.[f] ? " (fresh cloud copy)" : ""}, ${dShort(dOf(f))}`}>{FILE_WORD[f]} {dShort(dOf(f))}</span>)}
    {stale.length > 0 && <span className="dd-chip is-stale" data-el="DATA-STALE" data-share="label" data-stale={stale.map((s) => `${s.id}:${s.as_of ?? ""}`).join("|")}
      title={`Older inputs inside this card's data: ${stale.map((s) => `${s.id} to ${dShort(s.as_of)}${s.part ? ` (${s.part})` : ""}`).join("; ")}.`}>+ older inputs</span>}</span>;
}

/** the masthead pill text and hover */
export function mastPill(dd: DataDates): { text: string; title: string } {
  const f = dd.filings ?? {}, o = dd.other_feeds ?? {};
  const fl = [["results", f.ep_earnings_merged], ["announcements", f.announcements], ["deals", f.deals], ["insider", f.insider], ["shareholding", f.shareholding], ["F&O open interest", f.fo_oi]]
    .filter(([, v]) => v).map(([k, v]) => `${k} ${dShort(v)}`).join(", ");
  return {
    text: `prices ${dShort(dd.prices)} · nightly ${dShort(dd.nightly)}`,
    title: `Prices (NSE daily file) to ${dShort(dd.prices)} · nightly run ${dShort(dd.nightly)} · studies ${dShort(dd.studies)} · index feed ${dShort(dd.index_feed)}${o.india_vix ? ` · VIX ${dShort(o.india_vix)}` : ""} · filings: ${fl || "not read"}. Each card shows the date of its own data.`,
  };
}

/** the one-line section header of a clean page (15 Nov 2026, coordinator gate): "Latest prices · 13 Nov" above the fresh cards,
 *  "Nightly view · 8 Nov (older than prices) · On these cards ‘today’ means 8 Nov" above the older nightly content. Visible, not hover. */
export function SecHead({ kind, el, label }: { kind: "fresh" | "nightly" | "studies"; el?: string; label?: string }) {
  const dd = useDataDates();
  const d = kind === "fresh" ? dd?.prices : kind === "studies" ? dd?.studies : dd?.nightly, older = kind === "nightly" && !!d && !!dd?.prices && d < dd.prices;
  const id = el ?? (kind === "fresh" ? "SEC-FRESH" : kind === "studies" ? "SEC-STUDIES" : "SEC-NIGHTLY");
  return (
    <p className={`dd-sec is-${kind}`} data-el={id} data-kind={kind} data-date={d ?? ""}>
      {kind === "fresh" ? <><b>{label ?? "Latest prices"} · {dShort(d)}</b><span> from NSE’s daily file</span></>
        : kind === "studies" ? <><b>{label ?? "Latest studies"} · {dShort(d)}</b></>
        : <><b>{label ?? "Nightly view"} · {dShort(d)}{older ? " (older than prices)" : ""}</b><span> · On these cards ‘today’ means {dShort(d)}</span></>}
    </p>);
}
