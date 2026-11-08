/* C1 (V1_MASTER §3, 2026-09-22) - live-mode WebSocket retry cap.
 *
 * Slices the live-streaming block out of ui/js/app.js (same slice-by-marker
 * convention the card harnesses use), runs it in a vm sandbox with a fake
 * WebSocket + fake timers, and proves:
 *   - the attempt count is CAPPED (3) and the backoff is short,
 *   - the live status flips to 'live offline' when the budget is spent,
 *   - NO further timer / attempt is scheduled after that, and a later
 *     initLiveWebSocket() / scheduleLiveReconnect() call stays put,
 *   - a live socket resets the retry budget,
 *   - the offline EOD path (file://) never opens a socket.
 *
 * Lives in the repo tools/ dir; run: node tools/c1_ws_retry_test.cjs < /dev/null
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = "C:/Users/satta/Downloads/koreanguy/SatMaps";
const APP = path.join(REPO, "ui/js/app.js");

let pass = 0, fail = 0;
function ok(cond, label, extra) {
  if (cond) { pass++; console.log("PASS  " + label); }
  else { fail++; console.log("FAIL  " + label + (extra !== undefined ? "  :: " + JSON.stringify(extra) : "")); }
}
function eq(a, b, label) { ok(JSON.stringify(a) === JSON.stringify(b), label, { got: a, want: b }); }

const src = fs.readFileSync(APP, "utf8");
const START = "let LIVE_SOCKET = null;";
const END = "function sendDynamicSubscribe(sym) {";
const i0 = src.indexOf(START), i1 = src.indexOf(END);
ok(i0 >= 0 && i1 > i0, "live-WS block located in app.js", { i0, i1 });
const BLOCK = i0 >= 0 && i1 > i0 ? src.slice(i0, i1) : "";

// source-level pins (a behavioural pass cannot hide a changed constant)
ok(/const LIVE_WS_MAX_ATTEMPTS = 3;/.test(BLOCK), "source: cap constant is 3 attempts");
ok(BLOCK.indexOf("live offline") !== -1, "source: status text 'live offline' present");
ok(!/setTimeout\([\s\S]{0,120}?4000\)/.test(BLOCK), "source: the old unbounded 4000ms retry is gone");
ok(/LIVE_WS_STOPPED/.test(BLOCK), "source: a stopped flag guards further scheduling");

function makeEl(id) {
  const cls = {};
  return {
    id: id, textContent: "", innerHTML: "", title: "",
    _cls: cls,
    classList: {
      add(c) { cls[c] = true; },
      remove(c) { delete cls[c]; },
      contains(c) { return !!cls[c]; },
    },
  };
}

function run(protocol) {
  const sockets = [];
  const timers = [];
  let seq = 0;
  const pill = makeEl("live-status-pill"), txt = makeEl("live-status-text");
  function FakeWS(url) {
    this.url = url;
    this.readyState = 0;
    this.closeCalls = 0;
    sockets.push(this);
  }
  FakeWS.prototype.close = function () { this.closeCalls += 1; this.readyState = 3; };
  FakeWS.OPEN = 1;

  const sandbox = {
    console,
    location: { protocol: protocol },
    document: {
      getElementById: (id) => (id === "live-status-pill" ? pill : id === "live-status-text" ? txt : null),
    },
    WebSocket: FakeWS,
    setTimeout: (fn, ms) => { const id = ++seq; timers.push({ id: id, fn: fn, ms: ms, fired: false }); return id; },
    clearTimeout: (id) => { const t = timers.filter((t) => t.id === id)[0]; if (t) t.cancelled = true; },
    Math: Math, Number: Number, JSON: JSON, Date: Date, Object: Object, String: String,
    Array: Array, isFinite: isFinite, Infinity: Infinity, NaN: NaN,
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(BLOCK + "\n;globalThis.__probe = function () { return { attempts: LIVE_WS_ATTEMPTS, stopped: LIVE_WS_STOPPED, timer: LIVE_RECONNECT_TIMER, socket: !!LIVE_SOCKET, max: LIVE_WS_MAX_ATTEMPTS }; };",
    sandbox, { filename: APP });

  return {
    sandbox: sandbox,
    sockets: sockets,
    timers: timers,
    pill: pill,
    txt: txt,
    probe: () => sandbox.__probe(),
    pending: () => timers.filter((t) => !t.fired && !t.cancelled),
    fireNext() {
      const t = timers.filter((t) => !t.fired && !t.cancelled)[0];
      if (!t) return null;
      t.fired = true;
      t.fn();
      return t;
    },
  };
}

// ---------------------------------------------------------------- (1) http, daemon absent
console.log("\n=== (1) http: no daemon -> 3 attempts, then 'live offline' and stop ===");
{
  const env = run("http:");
  eq(env.probe().max, 3, "1.1 the cap is 3 attempts");
  eq(env.txt.textContent, "", "1.2 the shipped pill text is untouched before the first attempt");
  env.sandbox.initLiveWebSocket();
  eq(env.sockets.length, 1, "1.3 attempt 1 opens a socket");
  eq(env.sockets[0].url, "ws://127.0.0.1:8765/ws/live", "1.4 the socket url is unchanged");

  // fail attempt 1 (error then close, as a real browser does)
  env.sockets[0].onerror();
  env.sockets[0].onclose();
  eq(env.txt.textContent, "\u25cf OFFLINE (EOD)", "1.5 a failed attempt shows the plain OFFLINE (EOD) state");
  eq(env.pending().length, 1, "1.6 one backoff timer scheduled after attempt 1");
  eq(env.pending()[0].ms, 1200, "1.7 backoff is short (1200ms), not the old 4000ms");

  env.fireNext();
  eq(env.sockets.length, 2, "1.8 attempt 2 fires from the timer");
  env.sockets[1].onerror();
  env.sockets[1].onclose();
  eq(env.pending().length, 1, "1.9 attempt 2 schedules its own backoff");
  eq(env.pending()[0].ms, 2400, "1.10 backoff grows with the attempt count");

  env.fireNext();
  eq(env.sockets.length, 3, "1.11 attempt 3 fires from the timer");
  env.sockets[2].onerror();
  env.sockets[2].onclose();

  // ---- the cap: no timer, no 4th socket, honest status
  eq(env.sockets.length, 3, "1.12 attempt count is CAPPED at 3 (no 4th socket)");
  eq(env.pending().length, 0, "1.13 no further timer is scheduled");
  eq(env.probe().stopped, true, "1.14 the client is marked stopped");
  eq(env.probe().timer, null, "1.15 no pending reconnect timer is held");
  eq(env.probe().socket, false, "1.16 the dead socket is dropped");
  eq(env.txt.textContent, "\u25cf live offline (EOD)", "1.17 status text is 'live offline'");
  ok(/live offline/i.test(env.txt.textContent), "1.18 the literal phrase 'live offline' is on the pill");
  ok(env.pill.classList.contains("offline") && !env.pill.classList.contains("live"),
    "1.19 the pill keeps the offline class, never the live one");
  ok(/capped at 3 attempts/.test(env.pill.title), "1.20 the pill title explains the cap", env.pill.title);

  // ---- nothing re-arms after the cap
  env.sandbox.initLiveWebSocket();
  env.sandbox.scheduleLiveReconnect();
  eq(env.sockets.length, 3, "1.21 an explicit initLiveWebSocket() after the cap opens no socket");
  eq(env.pending().length, 0, "1.22 an explicit scheduleLiveReconnect() after the cap schedules nothing");
}

// ---------------------------------------------------------------- (2) a live socket resets the budget
console.log("\n=== (2) http: a live socket resets the retry budget ===");
{
  const env = run("http:");
  env.sandbox.initLiveWebSocket();
  env.sockets[0].onopen();
  eq(env.probe().attempts, 0, "2.1 onopen resets the attempt counter");
  eq(env.txt.textContent, "\u25cf LIVE (FYERS)", "2.2 a live socket shows the LIVE state");
  env.sockets[0].onclose();
  eq(env.pending().length, 1, "2.3 a dropped live socket still retries");
  env.fireNext();
  eq(env.sockets.length, 2, "2.4 the retry opens a fresh socket");
  eq(env.probe().attempts, 1, "2.5 the post-open budget counts from 0 again");
}

// ---------------------------------------------------------------- (3) offline EOD path untouched
console.log("\n=== (3) file:// (the shipped offline EOD artifact): zero network attempts ===");
{
  const env = run("file:");
  env.sandbox.initLiveWebSocket();
  eq(env.sockets.length, 0, "3.1 file:// opens no socket");
  eq(env.timers.length, 0, "3.2 file:// schedules no timer");
  eq(env.txt.textContent, "", "3.3 the shipped pill text is untouched on the offline path");
}

console.log("\nRECEIPT: " + pass + " passed, " + fail + " failed  (app.js=" + APP + ")");
process.exit(fail ? 1 : 0);
