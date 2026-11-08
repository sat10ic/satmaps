"use strict";

function installCanvasProbe(options) {
  const opts = options || {};
  const targetClass = opts.targetClass || "cr-spark";
  const cap = Number.isFinite(opts.maxRecords) ? Math.max(1, opts.maxRecords) : 50000;
  const proto = window.CanvasRenderingContext2D && window.CanvasRenderingContext2D.prototype;
  if (!proto || proto.__setupCanvasProbeInstalled) return;
  Object.defineProperty(proto, "__setupCanvasProbeInstalled", { value: true });
  const ids = new WeakMap();
  let nextId = 1;
  const records = [];
  const idFor = canvas => {
    if (!ids.has(canvas)) ids.set(canvas, `spark-${nextId++}`);
    return ids.get(canvas);
  };
  const ownerFor = canvas => {
    for (let node = canvas; node; node = node.parentElement) {
      const symbol = node.getAttribute && (node.getAttribute("data-symbol") || node.getAttribute("data-sym"));
      if (symbol) return String(symbol).trim().toUpperCase();
      const ticker = node.querySelector && node.querySelector(".chip-ticker,[data-symbol]");
      const value = ticker && (ticker.getAttribute("data-symbol") || ticker.title || ticker.textContent);
      if (value && String(value).trim()) return String(value).trim().toUpperCase();
    }
    return null;
  };
  window.__setupSparkRecords = records;
  window.__setupSparkIdFor = idFor;
  for (const method of ["fillRect", "stroke", "fill", "fillText", "strokeText"]) {
    const original = proto[method];
    if (typeof original !== "function") continue;
    proto[method] = function (...args) {
      const canvas = this.canvas;
      if (canvas && canvas.classList && canvas.classList.contains(targetClass) && records.length < cap) {
        let rect = null;
        try { const r = canvas.getBoundingClientRect(); rect = { x: r.x, y: r.y, w: r.width, h: r.height }; } catch (_) {}
        const paint = method === "fillText" || method === "fillRect" || method === "fill" ? this.fillStyle : this.strokeStyle;
        records.push({ canvasId: idFor(canvas), ownerSymbol: ownerFor(canvas), method,
          text: method === "fillText" || method === "strokeText" ? String(args[0]) : null,
          font: this.font || null, paint: typeof paint === "string" ? paint : "gradient/pattern",
          alpha: this.globalAlpha, rect,
          argCount: args.length, maxWidth: (method === "fillText" || method === "strokeText") && args.length > 3 ? args[3] : null });
      }
      return original.apply(this, args);
    };
  }
}

module.exports = installCanvasProbe;
