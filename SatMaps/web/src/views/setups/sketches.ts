/* Setup-type shape sketches, 64 x 26: [polyline points, trigger y, stop y]. Moved out of SetupsScreen.tsx (v2, 9 Nov) so the v2 rows and the learn drawer share one source. */
/* tiny newsprint shape sketches, 64 x 26: [polyline points, trigger y, stop y] */
export const SK: Record<string, [string, number | null, number | null]> = {
  EP_EVENT: ["0,20 14,19 28,20 30,7 44,5 64,4", 6, 20], EP_DELAYED: ["0,22 10,21 12,9 26,8 40,10 52,9 64,5", 8, 21], UNVERIFIED: ["0,18 20,19 22,6 40,8 64,7", 6, 19],
  EP_AHEAD: ["0,20 16,14 32,11 44,12 56,11 64,11", 10, 13], IPO_BREAKOUT: ["0,20 8,6 20,14 34,12 48,9 54,10 64,3", 7, 15], IPO_SETUP: ["0,20 8,6 20,14 34,12 48,9 64,8", 6, 15],
  MA_PULLBACK: ["0,22 20,10 30,6 40,10 48,13 56,11 64,8", 10, 15], MA_RECLAIM: ["0,22 20,12 34,8 42,18 50,20 58,12 64,9", 11, 21], HVC_RECLAIM: ["0,16 12,10 20,14 30,19 42,20 52,12 64,9", 12, 21],
  UNDERCUT_RALLY: ["0,10 12,16 22,12 34,17 42,23 50,15 64,10", 12, 23], SQUEEZE: ["0,20 10,8 20,16 30,10 40,13 48,11 56,12 64,6", 9, 14], FLAT_BASE_CHEAT: ["0,22 14,8 24,10 34,9 44,10 54,9 64,9", 8, 11],
  BASE_ON_BASE: ["0,24 14,12 24,18 32,8 44,11 56,9 64,6", 8, 12], AVWAP_PP: ["0,8 16,16 26,20 40,15 52,14 64,9", 10, 16], D2_CONTINUATION: ["0,20 20,19 26,8 36,10 46,9 64,4", 8, 11],
  THREE_BAR_RESET: ["0,20 14,18 22,8 32,10 42,12 52,13 64,7", null, null], REACTOR_SURGE: ["0,14 16,15 32,13 40,4 48,22 64,14", null, null], ACCUM_IN_BASE: ["0,12 14,14 24,12 34,14 44,12 54,13 64,12", null, null],
};
