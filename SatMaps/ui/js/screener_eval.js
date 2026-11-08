/* S-38 reusable screener result mechanics — versioned rule-tree evaluator (source-only).
 *
 * Purpose: evaluate a versioned preset tree over rows with typed values, keeping MISSING data
 * separate from FALSE, and undefined computations (e.g. zero denominator) separate from both.
 * Fixture-tested mechanics only: this module does not admit data and must never be fed fixture
 * rows as if they were actual Quant results in the product.
 *
 * Outcomes (partition per row): "true" | "false" | "unavailable" | "error".
 * Child precedence (documented, provisional):
 *   ALL: false > error > unavailable > true   (a definite fail outranks weaker states)
 *   ANY: true  > error > unavailable > false
 */
"use strict";
(function () {
  const VERSION = "screener-eval/1.0";
  const TRUE = "true", FALSE = "false", UNAVAILABLE = "unavailable", ERROR = "error";

  function isNum(v) { return typeof v === "number" && Number.isFinite(v); }

  // expr: number | field-name string | { op: "mul"|"sub"|"div", l, r }
  // Returns number | null (missing) | "error" (undefined computation).
  function evalExpr(expr, row) {
    if (isNum(expr)) return expr;
    if (typeof expr === "string") {
      const v = row ? row[expr] : undefined;
      return isNum(v) ? v : null;
    }
    if (expr && typeof expr === "object") {
      const l = evalExpr(expr.l, row);
      if (l === null || l === "error") return l;
      const r = evalExpr(expr.r, row);
      if (r === null || r === "error") return r;
      if (expr.op === "mul") return l * r;
      if (expr.op === "sub") return l - r;
      if (expr.op === "div") return r === 0 ? "error" : l / r; // signed; zero denominator is undefined
      return "error";
    }
    return null;
  }

  function evalLeaf(node, row) {
    const l = evalExpr(node.lhs, row);
    if (l === null) return UNAVAILABLE;
    if (l === "error") return ERROR;
    const r = evalExpr(node.rhs, row);
    if (r === null) return UNAVAILABLE;
    if (r === "error") return ERROR;
    switch (node.op) {
      case "<=": return l <= r ? TRUE : FALSE;
      case ">=": return l >= r ? TRUE : FALSE;
      case ">":  return l > r ? TRUE : FALSE;
      case "<":  return l < r ? TRUE : FALSE;
      default:   return ERROR;
    }
  }

  function evalNode(node, row) {
    if (!node || typeof node !== "object") return ERROR;
    if (node.op === "ALL" || node.op === "ANY") {
      const kids = Array.isArray(node.children) ? node.children : [];
      if (!kids.length) return ERROR;
      const results = kids.map((k) => evalNode(k, row));
      if (node.op === "ALL") {
        if (results.indexOf(FALSE) !== -1) return FALSE;
        if (results.indexOf(ERROR) !== -1) return ERROR;
        if (results.indexOf(UNAVAILABLE) !== -1) return UNAVAILABLE;
        return TRUE;
      }
      if (results.indexOf(TRUE) !== -1) return TRUE;
      if (results.indexOf(ERROR) !== -1) return ERROR;
      if (results.indexOf(UNAVAILABLE) !== -1) return UNAVAILABLE;
      return FALSE;
    }
    return evalLeaf(node, row);
  }

  /**
   * evaluate(tree, rows) -> { version, outcomes, counts }
   * counts partition: matched + notMatched + unavailable + error === total.
   * "evaluated" = rows with a definite outcome (matched + notMatched); denominators shown.
   */
  function evaluate(tree, rows) {
    const list = Array.isArray(rows) ? rows : [];
    const outcomes = list.map((row) => evalNode(tree, row));
    const counts = {
      total: list.length,
      matched: outcomes.filter((o) => o === TRUE).length,
      notMatched: outcomes.filter((o) => o === FALSE).length,
      unavailable: outcomes.filter((o) => o === UNAVAILABLE).length,
      error: outcomes.filter((o) => o === ERROR).length,
    };
    counts.evaluated = counts.matched + counts.notMatched;
    return { version: VERSION, outcomes, counts };
  }

  /**
   * sortRows(rows, key, dir) -> NEW array. Typed comparison (numeric when every non-null value
   * under `key` is a finite number, else text localeCompare); null/undefined/"" ALWAYS last in
   * both directions; ties keep original order (stable); the input array is never mutated.
   */
  function sortRows(rows, key, dir) {
    const list = Array.isArray(rows) ? rows.slice() : [];
    const d = dir === "desc" ? -1 : 1;
    let numeric = true;
    for (const r of list) {
      const v = r ? r[key] : null;
      if (v === null || v === undefined || v === "") continue;
      if (typeof v !== "number" || !Number.isFinite(v)) { numeric = false; break; }
    }
    const isNull = (v) => v === null || v === undefined || v === "";
    const decorated = list.map((r, i) => ({ r, i }));
    decorated.sort((a, b) => {
      const va = a.r ? a.r[key] : null;
      const vb = b.r ? b.r[key] : null;
      const na = isNull(va), nb = isNull(vb);
      if (na && nb) return a.i - b.i;
      if (na) return 1;   // nulls last regardless of direction
      if (nb) return -1;
      const c = numeric ? va - vb : String(va).localeCompare(String(vb));
      if (c === 0) return a.i - b.i;
      return c * d;
    });
    return decorated.map((x) => x.r);
  }

  window.SATMAPS_SCREENER_EVAL = Object.freeze({ VERSION, evaluate, evalNode, evalExpr, sortRows });
})();
