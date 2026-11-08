"use strict";
/**
 * views/overlay.js - Desk v2 overlay ("pop-up") fabric.
 * design/DESIGN_OVERLAYS_20260921.md is THE LAW for this file: the ten overlay rules and the
 * open/close API contract. Every rule below cites the law number it serves.
 *
 * What this file is
 *   - the PRIMITIVE only: a fixed backdrop plus ONE paper-slip dialog card, opened and closed inside
 *     the same screen. It renders a title, a Close control and whatever DOM the caller hands it, and
 *     nothing else. There is no boot wiring here and no surface conversion: the caller (the pin /
 *     compare tray first, then the other P1-P5 surfaces) builds the body DOM and owns its content.
 *
 * API (verbatim from the law's contract)
 *   window.DeskV2Overlay.open({ title, body (Node), labelledBy?, modal (default true), onOpen?, onClose? })
 *   window.DeskV2Overlay.close(reason) / .isOpen()
 *   open() and close() return nothing; the caller keeps ownership of the body node.
 *
 * The ten laws, as implemented here
 *   1. Both transitions happen in place: this module never navigates, never renders a fixed section
 *      and never touches window.location.
 *   2. Opening is always a deliberate open(...) call. The module opens nothing at load, never
 *      re-opens itself, and never stacks: there is exactly ONE layer (one host element, one dialog),
 *      so a second open() CLOSES the first surface with its own reason ("replace") before it shows
 *      the new one. No listener, timer or observer in this file ever calls open().
 *   3. Three close paths ship: the visible Close control ("close-control"), Escape ("escape") and a
 *      click on the backdrop ("backdrop"); close(reason) carries any caller reason through verbatim.
 *      Closing never loses state: the caller's body node is only DETACHED (never rewritten, never
 *      cleared of values) and can be handed back to the next open(...).
 *   4. Focus moves to the first meaningful control on open (the body's first control, else the Close
 *      control, else the panel itself), Tab and Shift-Tab are trapped inside the panel while open,
 *      and focus RETURNS to the element that was active when open() was called.
 *   5. The card is role="dialog", aria-modal="true" for modal overlays (omitted for a non-modal
 *      surface), aria-labelledby the visible title (the caller's own labelledBy element wins when it
 *      resolves), and its Close control is a >= 44x44px button with the plain-text label "Close".
 *   6. Motion is the panel budget at most and state-carrying only (the open/close state drives one
 *      opacity transition, declared in styles/overlay.css); under `prefers-reduced-motion: reduce`
 *      the transition is removed entirely and the content still appears/disappears - instantly. The
 *      open state itself is applied on the next frame (a painted start state, law 6) with a bounded,
 *      idempotent fallback for a frame that never arrives - the F20 note in the design law's
 *      robustness section.
 *   7. Display-only by definition: this module shows or groups declared information. It decides
 *      nothing, ranks nothing, sizes nothing, records nothing and exposes no such surface (the whole
 *      global is open / close / isOpen).
 *   8. Styling lives in styles/overlay.css and consumes desk tokens only (raised paper panel, 4px
 *      border, offset shadow, radius 0, 16px body floor). This module sets structural classes and
 *      data attributes only - no colour, no size, no inline style of any kind.
 *   9. A modal overlay freezes background scroll (documentElement overflow hidden) and restores the
 *      EXACT inline value on close; tall content scrolls inside the panel; the layer sits above the
 *      sticky chrome (z-index 40 against the shell row's 2).
 *  10. tests/test_overlay.cjs is this fabric's own suite and covers each law: the open/close cycle,
 *      Escape, the Close control, the backdrop, the focus trap and return, the aria attributes, the
 *      reduced-motion parity, state survival and never-auto-open.
 *
 * One deliberate deviation from "the caller's title is the caller's problem": the visible title is a
 * heading the fabric renders (id "dv2-overlay-title") so aria-labelledby can never dangle; a caller
 * that wants its own heading to label the dialog passes labelledBy and that element is used instead.
 *
 * Attribution-ID: attr-satmaps-desk-v2-overlay-fabric-20260921
 * (No VERSION/ATTRIBUTION_ID member is exported: the contract fixes the global to exactly
 * open/close/isOpen, so the fabric's provenance rides the build manifest instead.)
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) { module.exports = api; }
  else { root.DeskV2Overlay = api; }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  /* structural hooks (every DOM query and every attribute this file touches is v2-scoped) */
  var TITLE_ID = "dv2-overlay-title";
  var CLASS_HOST = "dv2-overlay-host";
  var CLASS_BACKDROP = "dv2-overlay-backdrop";
  var CLASS_CARD = "dv2-overlay-panel";
  var CLASS_HEAD = "dv2-overlay-head";
  var CLASS_TITLE = "dv2-overlay-title";
  var CLASS_CLOSE = "dv2-overlay-close";
  var CLASS_BODY = "dv2-overlay-body";
  var ATTR_HOST = "data-desk-v2-overlay-host";
  var ATTR_PART = "data-desk-v2-overlay";
  var ATTR_STATE = "data-dv2-state";
  var STATE_OPEN = "open";
  var STATE_CLOSED = "closed";
  var STOP_SELECTOR = "button, a[href], input, select, textarea, summary, [tabindex]";

  /* the declared reasons the three close paths report (law 3) */
  var REASON_CLOSE_CONTROL = "close-control";
  var REASON_ESCAPE = "escape";
  var REASON_BACKDROP = "backdrop";
  var REASON_REPLACE = "replace";
  var REASON_OPEN = "open";
  var REASON_DEFAULT = "closed";

  /* the panel budget (styles/overlay.css owns the transition itself): the safety timer only exists
     so the layer can never be left painted if a transitionend never arrives - it never shortens the
     transition and it is skipped entirely under `prefers-reduced-motion: reduce`. */
  var TEARDOWN_MS = 300;

  /* F20 (design/DESIGN_OVERLAYS_20260921.md, robustness notes 2026-09-21): the open-state flip rides
     a frame so the transition has a painted start state. A frame that never arrives - a throttled or
     background context, an embedded webview, a headless run - must not leave the panel painted with
     no scrim and no backdrop interactivity, so the same flip is ALSO armed on this bounded timer.
     The flip is idempotent (it only ever sets the open state, and only while the same surface is the
     one on the layer), so whichever of the two runs first wins and the other is a no-op. */
  var OPEN_GUARD_MS = 32;

  var CLOSE_LABEL = "Close";

  /* the single layer. There is exactly one host element per document, created on the first open and
     reused for every later surface - which is what makes law 2 ("one at a time, never a stack")
     structural rather than a rule someone has to remember. */
  var state = {
    doc: null,            /* the document that owns the layer */
    host: null,
    backdrop: null,
    card: null,
    titleNode: null,
    closeControl: null,
    bodyRegion: null,
    options: null,        /* the open() options of the surface that is open */
    invoker: null,        /* what was focused when open() was called (focus returns here) */
    open: false,
    frozenOverflow: null, /* the exact inline overflow we replaced, or null when nothing is frozen */
    reducedMotion: false,
    keysBound: false
  };

  /* ---------------------------------------------------------------- small DOM helpers */
  function element(doc, tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function isNode(value) {
    return !!value && typeof value === "object" && typeof value.nodeType === "number";
  }
  function scopeOf() {
    return typeof globalThis !== "undefined" ? globalThis : null;
  }
  function documentOf() {
    var scope = scopeOf();
    return scope && scope.document ? scope.document : null;
  }
  function prefersReducedMotion() {
    var scope = scopeOf();
    if (!scope || typeof scope.matchMedia !== "function") return false;
    var query = scope.matchMedia("(prefers-reduced-motion: reduce)");
    return !!(query && query.matches === true);
  }
  function nextFrame(fn) {
    var scope = scopeOf();
    if (scope && typeof scope.requestAnimationFrame === "function") { scope.requestAnimationFrame(fn); return; }
    if (scope && typeof scope.setTimeout === "function") { scope.setTimeout(fn, 0); return; }
    fn();
  }
  /* law 6 + F20: the ONE open-state flip, shared by the painted-start frame and its bounded fallback.
     Idempotent by construction: it sets the open state only while THIS surface is still the one open
     on the layer, so running it twice (or after a close) changes nothing. */
  function flipOpen(host) {
    if (state.open === true && state.host === host) host.setAttribute(ATTR_STATE, STATE_OPEN);
  }
  function armOpenGuard(host) {
    var scope = scopeOf();
    if (!scope || typeof scope.setTimeout !== "function") { flipOpen(host); return; }
    scope.setTimeout(function () { flipOpen(host); }, OPEN_GUARD_MS);
  }

  /* ---------------------------------------------------------------- the one layer */
  function buildLayer(doc) {
    var host = element(doc, "div", CLASS_HOST);
    host.setAttribute(ATTR_HOST, "");
    host.setAttribute(ATTR_STATE, STATE_CLOSED);
    host.hidden = true;

    var backdrop = element(doc, "div", CLASS_BACKDROP);
    backdrop.setAttribute(ATTR_PART, "backdrop");
    backdrop.setAttribute("aria-hidden", "true");

    var card = element(doc, "div", CLASS_CARD);
    card.setAttribute(ATTR_PART, "panel");
    card.setAttribute("role", "dialog");
    card.setAttribute("tabindex", "-1");

    var head = element(doc, "div", CLASS_HEAD);
    var title = element(doc, "h2", CLASS_TITLE);
    title.id = TITLE_ID;
    title.setAttribute(ATTR_PART, "title");
    var closeControl = element(doc, "button", CLASS_CLOSE, CLOSE_LABEL);
    closeControl.type = "button";
    closeControl.setAttribute(ATTR_PART, "close");
    head.appendChild(title);
    head.appendChild(closeControl);

    var bodyRegion = element(doc, "div", CLASS_BODY);
    bodyRegion.setAttribute(ATTR_PART, "body");

    card.appendChild(head);
    card.appendChild(bodyRegion);
    host.appendChild(backdrop);
    host.appendChild(card);
    doc.body.appendChild(host);

    state.host = host;
    state.backdrop = backdrop;
    state.card = card;
    state.titleNode = title;
    state.closeControl = closeControl;
    state.bodyRegion = bodyRegion;

    /* the three pointer paths (law 3). They only ever close: nothing in this file opens a surface. */
    backdrop.addEventListener("click", function (event) {
      if (event && event.target !== state.backdrop) return;   /* a click that started on the card */
      closeSurface(REASON_BACKDROP, true);
    });
    closeControl.addEventListener("click", function () { closeSurface(REASON_CLOSE_CONTROL, true); });
    return host;
  }
  function layerOf(doc) {
    if (state.host && state.doc === doc) return state.host;
    /* the module only ever lives in one document; if a caller hands it another one, move cleanly */
    if (state.host && state.doc && state.doc.body && state.doc.body.contains(state.host)) {
      state.doc.body.removeChild(state.host);
    }
    state.host = null;
    return buildLayer(doc);
  }

  /* ---------------------------------------------------------------- focus discipline (law 4) */
  function stops() {
    var card = state.card;
    if (!card) return [];
    var found = card.querySelectorAll(STOP_SELECTOR);
    var out = [];
    var i, node, declared;
    for (i = 0; i < found.length; i++) {
      node = found[i];
      if (node.disabled === true) continue;
      declared = node.getAttribute("tabindex");
      if (declared !== null && node.tabIndex < 0) continue;      /* programmatic-only stops stay out */
      if (node.getClientRects().length === 0) continue;          /* not laid out: not a stop */
      out.push(node);
    }
    return out;
  }
  function firstMeaningfulControl() {
    var list = stops();
    var i;
    for (i = 0; i < list.length; i++) {
      if (state.bodyRegion && state.bodyRegion.contains(list[i])) return list[i];
    }
    if (state.closeControl) return state.closeControl;
    return list.length > 0 ? list[0] : state.card;
  }
  function focusInto() {
    var target = firstMeaningfulControl();
    if (target && typeof target.focus === "function") target.focus();
  }
  function focusBack(invoker) {
    if (!invoker) return;
    if (typeof invoker.focus !== "function") return;
    if (state.doc && state.doc.contains(invoker) !== true) return;   /* it left the page: nowhere to go */
    invoker.focus();
  }

  /* ---------------------------------------------------------------- keys: Escape + the trap */
  function swallow(event) {
    if (event.preventDefault) event.preventDefault();
    if (event.stopPropagation) event.stopPropagation();
  }
  function onKeydown(event) {
    if (state.open !== true || !event) return;
    var key = event.key;
    if (key === "Escape") {
      swallow(event);                                  /* a dismissal key, not a shortcut letter */
      closeSurface(REASON_ESCAPE, true);
      return;
    }
    if (key !== "Tab") return;
    var list = stops();
    if (list.length === 0) {
      swallow(event);
      if (state.card && typeof state.card.focus === "function") state.card.focus();
      return;
    }
    var active = state.doc ? state.doc.activeElement : null;
    var index = list.indexOf(active);
    if (event.shiftKey === true) {
      if (index <= 0) { swallow(event); list[list.length - 1].focus(); }
      return;
    }
    if (index === -1 || index === list.length - 1) { swallow(event); list[0].focus(); }
  }
  function bindKeys(doc) {
    if (state.keysBound === true || !doc) return;
    doc.addEventListener("keydown", onKeydown, true);
    state.keysBound = true;
  }
  function unbindKeys(doc) {
    if (state.keysBound !== true || !doc) return;
    doc.removeEventListener("keydown", onKeydown, true);
    state.keysBound = false;
  }

  /* ---------------------------------------------------------------- law 9: scroll + teardown */
  function freezeScroll(doc) {
    if (!doc || !doc.documentElement) return;
    state.frozenOverflow = doc.documentElement.style.overflow;
    doc.documentElement.style.overflow = "hidden";
  }
  function restoreScroll(doc) {
    if (state.frozenOverflow === null) return;
    var exact = state.frozenOverflow;
    state.frozenOverflow = null;
    if (!doc || !doc.documentElement) return;
    if (exact === "") doc.documentElement.style.removeProperty("overflow");
    else doc.documentElement.style.overflow = exact;
  }
  function detachBody() {
    var region = state.bodyRegion;
    if (!region) return;
    while (region.firstChild) region.removeChild(region.firstChild);   /* detach, never destroy */
  }
  function scheduleTeardown(doc, host, card) {
    if (!host) return;
    var scope = scopeOf();
    var timer = null;
    var done = false;
    function finish() {
      if (done === true) return;
      done = true;
      if (card) card.removeEventListener("transitionend", onEnd);
      if (timer !== null && scope && typeof scope.clearTimeout === "function") scope.clearTimeout(timer);
      if (state.open === true) return;         /* a new surface claimed the layer in the meantime */
      detachBody();
      host.hidden = true;
    }
    function onEnd(event) {
      if (event && event.target !== card) return;
      if (event && event.propertyName && event.propertyName !== "opacity") return;
      finish();
    }
    if (state.reducedMotion === true) {        /* law 6: no movement, so no waiting either */
      finish();
      return;
    }
    if (card) card.addEventListener("transitionend", onEnd);
    if (scope && typeof scope.setTimeout === "function") timer = scope.setTimeout(finish, TEARDOWN_MS);
  }

  /* ---------------------------------------------------------------- the API */
  function open(options) {
    var opts = options && typeof options === "object" ? options : {};
    var doc = documentOf();
    if (!doc || !doc.body) throw new Error("DeskV2Overlay.open(options): a document with a body is required");
    state.doc = doc;

    /* law 4: the invoking element is what the reader had focused when they asked for the surface */
    var invoker = doc.activeElement;

    /* law 2: one at a time - opening replaces the previous surface (which closes with its reason) */
    if (state.open === true) closeSurface(REASON_REPLACE, false);

    var host = layerOf(doc);
    var modal = opts.modal === false ? false : true;
    var titleText = opts.title === undefined || opts.title === null ? "" : String(opts.title);

    state.titleNode.textContent = titleText;
    if (modal) state.card.setAttribute("aria-modal", "true");
    else state.card.removeAttribute("aria-modal");
    state.card.setAttribute("aria-labelledby", labelOf(opts, doc));

    /* law 7/3: the caller owns the body DOM; a previous surface's node is detached, never rewritten */
    detachBody();
    if (isNode(opts.body)) state.bodyRegion.appendChild(opts.body);

    state.options = opts;
    state.invoker = invoker && invoker !== doc.body ? invoker : null;
    state.open = true;
    state.reducedMotion = prefersReducedMotion();

    /* law 9: a modal overlay freezes background scroll, restored exactly on close */
    if (modal) freezeScroll(doc);

    host.hidden = false;
    bindKeys(doc);
    /* law 6: the state flips in the next frame so the transition has a painted start state; under
       reduce the state flips immediately and the transition is not declared at all. F20: the same
       flip is also armed on the bounded guard, so a frame that never fires cannot leave the panel
       painted with no scrim (both paths call the one idempotent flip). */
    if (state.reducedMotion === true) {
      flipOpen(host);
    } else {
      nextFrame(function () { flipOpen(host); });
      armOpenGuard(host);
    }

    focusInto();
    if (typeof opts.onOpen === "function") opts.onOpen(REASON_OPEN);
  }

  function close(reason) {
    closeSurface(reason, true);
  }

  function closeSurface(rawReason, returnFocus) {
    if (state.open !== true) return;
    var doc = state.doc;
    var opts = state.options || {};
    var reason = rawReason === undefined || rawReason === null || rawReason === ""
      ? REASON_DEFAULT
      : String(rawReason);
    var invoker = state.invoker;

    /* the surface is closed the moment the caller is told so: the state never lags the report */
    state.open = false;
    state.options = null;
    state.invoker = null;

    unbindKeys(doc);
    restoreScroll(doc);
    if (state.host) state.host.setAttribute(ATTR_STATE, STATE_CLOSED);
    scheduleTeardown(doc, state.host, state.card);

    /* law 3: the caller hears the reason, the click control never guesses one */
    if (typeof opts.onClose === "function") opts.onClose(reason);

    /* law 4: focus returns to the invoking element */
    if (returnFocus === true) focusBack(invoker);
  }

  function isOpen() {
    return state.open === true;
  }

  function labelOf(opts, doc) {
    var given = opts.labelledBy;
    var id = null;
    if (typeof given === "string" && given.length > 0) id = given;
    else if (isNode(given) && given.id) id = given.id;
    if (id !== null && doc.getElementById(id)) return id;   /* the caller's own visible title */
    return TITLE_ID;                                        /* else the visible title we render */
  }

  return {
    open: open,
    close: close,
    isOpen: isOpen
  };
});
