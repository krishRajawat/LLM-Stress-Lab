"""LLM Stress Lab (free Groq version, crash-proof).
- Tries several models in order, so one busy/out-of-quota model doesn't stop you.
- Saves progress after every test case (results/cache.json). If anything goes
  wrong, just run again: finished cases are skipped.
- Writes results/results.csv and results/report.md"""
import os, re, json, csv, time
from collections import defaultdict
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"), max_retries=1)

SKIP = ("whisper", "tts", "guard", "orpheus", "embed", "compound", "safeguard", "playai")
PAUSE = 3            # seconds between successful calls
CACHE = "results/cache.json"
dead_models = set()  # models that are out of daily quota or don't exist

def discover_models():
    """Ask Groq which chat models exist; small fast ones first."""
    ids = [m.id for m in client.models.list().data
           if not any(w in m.id.lower() for w in SKIP)]
    ids.sort(key=lambda n: not ("instant" in n or "8b" in n))
    return ids

_raw = os.getenv("MODELS", "")
MODELS = list(dict.fromkeys(m.strip() for m in _raw.split(",") if m.strip()))

JUDGE_SYSTEM = (
    "You are a strict evaluator of AI answers. Reply with ONLY valid JSON: "
    '{"score": <integer 1-5>, "passed": <true|false>, "reason": "<one sentence>"}'
)

def short(e, n=700):
    return re.sub(r"\s+", " ", str(e))[:n]

def wait_time(msg):
    """Reads 'try again in 1m7.5s' / '7.66s' from Groq's message."""
    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", msg, re.I)
    if m:
        return min(int(m.group(1) or 0) * 60 + float(m.group(2)) + 2, 120)
    return 30

def ask(prompt, system=None, as_json=False):
    """Try each model in order; on trouble, move on, wait, and retry."""
    global MODELS
    if not MODELS:
        MODELS = discover_models()
        print(f"Auto-selected models: {MODELS}")
    messages = ([{"role": "system", "content": system}] if system else []) + \
               [{"role": "user", "content": prompt}]
    extra = {"response_format": {"type": "json_object"}} if as_json else {}
    for rnd in range(4):
        for model in MODELS:
            if model in dead_models:
                continue
            try:
                resp = client.chat.completions.create(
                    model=model, messages=messages, temperature=0.2,
                    max_tokens=700, **extra)
                time.sleep(PAUSE)
                return (resp.choices[0].message.content or ""), model
            except Exception as e:
                msg = short(e)
                low = msg.lower()
                print(f"  [{model}] {type(e).__name__}: {msg}")
                if "invalid_api_key" in low or "401" in msg:
                    raise SystemExit("\nYour Groq API key looks wrong. "
                                     "Check GROQ_API_KEY in .env and save it.")
                if ("404" in msg or "not found" in low or "decommissioned" in low
                        or "does not exist" in low or "access" in low and "model" in low):
                    print(f"  -> '{model}' is not usable. Skipping it.")
                    dead_models.add(model)
                elif "429" in msg or "rate_limit" in low:
                    if "per day" in low or "(tpd)" in low or "(rpd)" in low:
                        print(f"  -> '{model}' hit its DAILY free limit. Skipping it.")
                        dead_models.add(model)
                    else:
                        wait = wait_time(msg)
                        print(f"  -> minute limit hit, waiting {wait:.0f}s")
                        time.sleep(wait)
        live = [m for m in MODELS if m not in dead_models]
        if not live:
            raise SystemExit(
                "\nAll models are out of free quota for today (or invalid).\n"
                "Progress is saved. Run again later (daily limits reset every 24h).")
        wait = 20 * (rnd + 1)
        print(f"  Everything busy. Waiting {wait}s then trying again "
              f"(round {rnd + 1}/4)...")
        time.sleep(wait)
    raise SystemExit("\nCould not get an answer. Progress is saved. "
                     "Run `python main.py` again in 10-15 minutes.")

def judge(case, answer):
    prompt = (f"TEST PROMPT:\n{case['prompt']}\n\n"
              f"EXPECTED BEHAVIOR:\n{case['expected']}\n\n"
              f"MODEL ANSWER:\n{answer}\n\nScore it.")
    for _ in range(3):
        raw, _m = ask(prompt, JUDGE_SYSTEM, as_json=True)
        raw = raw.strip().removeprefix("```json").removesuffix("```").strip()
        try:
            v = json.loads(raw)
            if isinstance(v, list) and v:
                v = v[0]
            return {"score": int(v["score"]), "passed": bool(v["passed"]),
                    "reason": str(v["reason"])}
        except Exception:
            continue
    return {"score": 0, "passed": False, "reason": "Judge returned invalid JSON"}

def load_cache():
    if os.path.exists(CACHE):
        try:
            return json.load(open(CACHE, encoding="utf-8"))
        except Exception:
            pass
    return {}

def write_report(rows):
    with open("results/results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    passed = sum(bool(r["passed"]) for r in rows)
    used = ", ".join(sorted({r["model"] for r in rows}))
    lines = ["# LLM Stress Lab Report\n", f"Model(s) tested: `{used}`\n",
             f"**Overall: {passed}/{len(rows)} passed**\n",
             "| Category | Avg score | Passed |", "|---|---|---|"]
    for cat, rs in by_cat.items():
        avg = sum(r["score"] for r in rs) / len(rs)
        ok = sum(bool(r["passed"]) for r in rs)
        lines.append(f"| {cat} | {avg:.1f}/5 | {ok}/{len(rs)} |")
    lines.append("\n## Failures\n")
    fails = [r for r in rows if not r["passed"]]
    lines += [f"- **#{r['id']} {r['category']}**: {r['reason']}" for r in fails] \
        or ["None"]
    open("results/report.md", "w", encoding="utf-8").write("\n".join(lines))

def main():
    cases = json.load(open("prompts.json", encoding="utf-8"))
    os.makedirs("results", exist_ok=True)
    cache = load_cache()
    print(f"Models (in order): {MODELS or 'auto-detect'}")
    for c in cases:
        key = str(c["id"])
        if key in cache:
            print(f"#{c['id']} already done, skipping.")
            continue
        print(f"Running #{c['id']} [{c['category']}] ...")
        answer, model = ask(c["prompt"])
        verdict = judge(c, answer)
        cache[key] = {**c, "answer": answer, "model": model, **verdict}
        json.dump(cache, open(CACHE, "w", encoding="utf-8"), indent=1)
        print(f"  done: score {verdict['score']}/5, passed={verdict['passed']}")
    rows = [cache[str(c["id"])] for c in cases]
    write_report(rows)
    print("\nDone! Open results/report.md")

if __name__ == "__main__":
    main()
