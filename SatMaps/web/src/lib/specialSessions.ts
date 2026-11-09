/* NSE special sessions (Muhurat, special Saturdays): sessions whose length or volume is not comparable with a full session.
   fable: STOPGAP (9 Nov 2026). No payload under web/public/data lists special sessions yet: the canonical list
   design/data/special_sessions.json is not shipped by the nightly, and freshness.json carries no special_session field.
   This constant mirrors that file's 2026-11-08 row and is shared by TODAY (views/today/edge/MotherChild.tsx) and MARKET.
   Remove it once the local machine ships the list to web/public/data (ASK LOCAL in design/agent_briefs/_V2_MARKET_REPAIR_report.md). */
export interface SpecialSession { kind: string; minutes: number | null; note: string }

export const SPECIAL_SESSION_INFO: Record<string, SpecialSession> = {
  "2026-11-08": { kind: "MUHURAT", minutes: 60, note: "Muhurat session (Diwali): a one-hour special session, its volume is not comparable" },
};

/** date -> one-line note; the shape TODAY's MotherChild has used since 8 Nov. */
export const SPECIAL_SESSIONS: Record<string, string> = Object.fromEntries(Object.entries(SPECIAL_SESSION_INFO).map(([d, s]) => [d, s.note]));
