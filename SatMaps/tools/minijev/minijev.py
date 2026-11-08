#!/usr/bin/env python
"""mini-Jev: typed decisions (choice / score / noul) scored from token logprobs.

Backend: OpenCode Go (default; logprobs verified 2026-09-21 on deepseek-v4.1-flash).
Local fallback planned: simple-jev server (vendor/simple-jev) at http://127.0.0.1:8000.

Contract (mirrors the simple-jev idea, not its code):
  ask(state, question) -> {"answer", "confidence", "probabilities", "backend", "raw_text"}
  - choice: answer = the label with max prob; confidence = its normalized share.
  - score : criteria is an ordered list; answer = expected index (float);
            confidence = modal-label share.
  - noul  : boolean question; answer = probability of "yes" (0..1).

Honesty notes:
  - "confidence" here is the model's label probability, NOT a calibrated
    correctness guarantee (same caveat the simple-jev README makes).
    Calibrate with tools/minijev/calibrate.py before trusting any threshold.
  - The OpenCode relay returns logprobs under `logprobs.reasoning_content`
    and the model may start with thinking tokens; we scan all generated
    tokens for the first token that matches an allowed label.
"""
import json, math, os, re, sys, uuid
import requests

HOME = os.path.expanduser("~")

OCGO_BASE = os.environ.get("OPENCODE_GO_BASE_URL") or "https://opencode.ai/zen/go/v1"
OCGO_MODEL = os.environ.get("MINIJEV_MODEL") or "deepseek-v4.1-flash"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def _find_key():
    k = os.environ.get("OPENCODE_GO_API_KEY")
    if k:
        return k
    for cand in (os.path.join(HOME, "AppData", "Local", "hermes", ".env"),
                 os.path.join(HOME, ".hermes", ".env")):
        if os.path.exists(cand):
            for line in open(cand, encoding="utf-8", errors="replace"):
                if line.strip().startswith("OPENCODE_GO_API_KEY"):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    p2 = os.path.join(HOME, ".local", "share", "opencode", "auth.json")
    if os.path.exists(p2):
        try:
            d = json.load(open(p2, encoding="utf-8"))
            k = (d.get("opencode-go") or {}).get("key")
            if k:
                return k
        except Exception:
            pass
    raise SystemExit("miniJev: no OPENCODE_GO_API_KEY (env, hermes .env, or opencode auth.json)")


_SESSION = os.environ.get("MINIJEV_SESSION") or ("minijev-" + uuid.uuid4().hex[:12])


def _norm(tok: str) -> str:
    return re.sub(r"[^a-z0-9_\-]+", "", tok.strip().lower())


def _all_token_lists(choice: dict):
    """Yield token dicts from every logprobs channel the relay may use."""
    lp = choice.get("logprobs") or {}
    seen = []
    for key in ("content", "reasoning_content"):
        seq = lp.get(key)
        if isinstance(seq, list):
            seen.extend(seq)
    if not seen:
        # last resort: standard OpenAI shape already covered by "content"; nothing else to do
        return []
    return seen


def _call_opencode_go(prompt: str, max_tokens: int = 500, temperature=None) -> dict:
    headers = {
        "Authorization": "Bearer " + _find_key(),
        "Content-Type": "application/json",
        "User-Agent": BROWSER_UA,
        "HTTP-Referer": "https://hermes-agent.nousresearch.com",
        "X-Title": "SatMaps-miniJev",
        "x-opencode-session": _SESSION,
    }
    payload = {
        "model": OCGO_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "logprobs": True,
        "top_logprobs": 8,
    }
    payload["temperature"] = 0.0 if temperature is None else temperature
    r = requests.post(OCGO_BASE + "/chat/completions", headers=headers, json=payload, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"opencode-go {r.status_code}: {r.text[:300]}")
    return r.json()


def _score_labels(choice: dict, labels, label_of):
    """Walk generated tokens; at the first token matching an allowed label,
    build a distribution over labels from its top_logprobs."""
    lp = choice.get("logprobs") or {}
    # prefer the content channel (the actual answer); fall back to reasoning only if content is empty
    ordered = []
    channel = None
    for key in ("content", "reasoning_content"):
        seq = lp.get(key)
        if isinstance(seq, list) and seq:
            ordered = [(t.get("token", ""), t) for t in seq]
            channel = key
            break
    # when the model wrote an 'ANSWER' marker token, scan only from the LAST marker onward
    start = -1
    for i, (txt, _t) in enumerate(ordered):
        if _norm(txt) == "answer":
            start = i
    if start < 0:
        if channel != "content":
            # reasoning-only output with no ANSWER marker: the model never committed.
            # Do NOT guess from mid-thought tokens — report "no answer" so callers escalate.
            return None, {}
        start = 0
    for tok_text, t in ordered[start:]:
        n = _norm(tok_text)
        hit = None
        for lbl in labels:
            ln = _norm(str(lbl))
            if n == ln or (ln and n.startswith(ln) and len(n) - len(ln) <= 2):
                hit = lbl
                break
        if hit is None:
            continue
        dist = {}
        for top in (t.get("top_logprobs") or []):
            tn = _norm(top.get("token", ""))
            for lbl in labels:
                ln = _norm(str(lbl))
                if tn == ln and lbl not in dist:
                    dist[lbl] = math.exp(float(top.get("logprob", -30.0)))
        if not dist:
            dist = {hit: 1.0}
        # floor labels missing from the top-k at essentially zero, so shares stay honest
        floor = max(1e-6, min(dist.values()) * 0.01)
        for lbl in labels:
            dist.setdefault(lbl, floor)
        total = sum(dist.values())
        probs = {k: v / total for k, v in dist.items()}
        return hit, probs
    return None, {}


def ask(state: str, question: dict, backend: str = "opencode-go") -> dict:
    qid = question.get("id", "q")
    qtype = question["type"]
    if qtype == "noul":
        labels = ["yes", "no"]
    elif qtype == "choice":
        labels = list(question["criteria"].keys())
    elif qtype == "score":
        labels = [str(i) for i in range(len(question["criteria"]))]
    else:
        raise ValueError("miniJev: unknown question type " + qtype)

    if backend == "simjev":
        # local server contract (single-label prompts, answers built server-side) — documented stub
        raise NotImplementedError("simjev backend: start vendor/simple-jev hf_server and call /v1/classifier")

    letters = "ABCDEFGHIJ"
    if qtype == "choice":
        opts = [f"{letters[i]}: {lbl}" + (f" - {question['criteria'][lbl]}" if question["criteria"].get(lbl) else "")
                for i, lbl in enumerate(labels)]
    else:  # score rubric levels / yes-no
        src = question["criteria"] if qtype == "score" else labels
        opts = [f"{letters[i]}: {str(src[i])}" for i in range(len(labels))]
    prompt = (
        "You are a strict classifier. Read the STATE, then answer the question.\n"
        "Options:\n" + "\n".join(opts) + "\n"
        f"Question: {question['instructions']}\n\n"
        f"STATE:\n{state}\n\n"
        "Do not write analysis. End with exactly one final line: ANSWER: <letter>"
    )
    j = _call_opencode_go(prompt)
    ch = (j.get("choices") or [{}])[0]
    hit_letter, p_letter = _score_labels(ch, list(letters[:len(labels)]), _norm)
    label_of = {letters[i]: str(lbl) for i, lbl in enumerate(labels)}
    probs = {label_of[k]: v for k, v in p_letter.items()}
    hit = label_of.get(hit_letter)
    msg = ch.get("message") or {}
    raw_text = (msg.get("reasoning_content") or "") + (msg.get("content") or "")

    out = {"question": qid, "type": qtype, "backend": "opencode-go", "model": OCGO_MODEL,
           "answer": hit, "confidence": None, "probabilities": probs, "raw_text": raw_text[-200:]}
    if hit is not None:
        if qtype == "noul":
            out["answer"] = probs.get("yes", 0.0)
            out["confidence"] = max(probs.get("yes", 0.0), probs.get("no", 0.0))
        elif qtype == "score":
            out["answer"] = round(sum(i * probs.get(str(i), 0.0) for i in range(len(question["criteria"]))), 3)
            out["confidence"] = max(probs.values())
        else:
            out["confidence"] = probs.get(hit, 0.0)
    return out


if __name__ == "__main__":
    # smoke: python minijev.py "some state" "Is this log line a machine quirk rather than a code defect?"
    state = sys.argv[1] if len(sys.argv) > 1 else "exit code 1; output: stdin is not a tty"
    instr = sys.argv[2] if len(sys.argv) > 2 else "Classify the failure cause."
    q = {"id": "smoke", "type": "choice", "instructions": instr,
         "criteria": {"tty_quirk": "no TTY attached", "code_defect": "real bug", "unclear": "not enough info"}}
    print(json.dumps(ask(state, q), indent=2))
