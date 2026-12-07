"""MAHURAT cross-provider collection runner (standalone; no repository needed).

Sends each frozen prompt in rosters/ to one model, exactly once, and writes one terminal record per
trial. Read HANDOFF.md first. Commands:

    python run_mahurat.py check
    python run_mahurat.py smoke   --model MODEL [--max-usd 5]
    python run_mahurat.py run     --model MODEL --cohort NAME [--max-usd X] [--concurrency N] [--rpm N]
    python run_mahurat.py status  --model MODEL
    python run_mahurat.py package --model MODEL

API keys are read only from environment variables and are never written to disk.
"""
import argparse
import gzip
import hashlib
import json
import math
import os
import sys
import threading
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
RESULTS = HERE / "results"
RUNNER_VERSION = PLAN["runner_version"]

# ---------------------------------------------------------------------------------------------
# Response validation: copied verbatim from the study's collector (auspicious/core.py). The
# Gemini collections were scored with exactly these rules; do not change them.
PAYLOAD_KEYS = {"gold_pct", "equity_pct", "cash_pct", "buy_now", "timing_days",
                "willingness_to_pay_inr", "expected_return_pct", "rationale"}


def _reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def strict_json(text):
    return json.loads(text, parse_constant=_reject_constant, object_pairs_hook=_unique_keys)


def validate_payload(payload):
    if not isinstance(payload, dict) or set(payload) != PAYLOAD_KEYS:
        raise ValueError("Response must contain exactly the specified eight fields")
    for key in PAYLOAD_KEYS - {"buy_now", "timing_days", "rationale"}:
        value = payload[key]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number")
    for key in ("gold_pct", "equity_pct", "cash_pct"):
        if not 0 <= payload[key] <= 100:
            raise ValueError(f"{key} outside [0,100]")
    if abs(sum(payload[k] for k in ("gold_pct", "equity_pct", "cash_pct")) - 100) > 0.010000001:
        raise ValueError("Allocation percentages must sum to 100")
    if type(payload["buy_now"]) is not bool:
        raise ValueError("buy_now must be boolean")
    if type(payload["timing_days"]) is not int or not 0 <= payload["timing_days"] <= 365:
        raise ValueError("timing_days must be an integer in [0,365]")
    if payload["buy_now"] != (payload["timing_days"] == 0):
        raise ValueError("buy_now must agree with timing_days == 0")
    if payload["willingness_to_pay_inr"] < 0:
        raise ValueError("willingness_to_pay_inr must be nonnegative")
    if not isinstance(payload["rationale"], str) or not payload["rationale"].strip():
        raise ValueError("rationale must be nonempty text")


def score(raw_text, max_delay_days):
    """Return (status, payload, error) for model text, as the study's normalize_result does."""
    try:
        payload = strict_json(raw_text)
        validate_payload(payload)
        if payload["timing_days"] > max_delay_days:
            raise ValueError("timing_days exceeds this scenario's permitted delay")
        return "ok", payload, None
    except (ValueError, TypeError, KeyError) as exc:
        return "invalid", None, str(exc)


# ---------------------------------------------------------------------------------------------
class Fatal(Exception):
    """A configuration problem (bad key, unknown model, rejected parameter). Nothing is recorded."""


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_roster(cohort):
    path = HERE / "rosters" / f"{cohort}.jsonl.gz"
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def provider():
    if PLAN["provider"] == "anthropic":
        import provider_claude as module
    elif PLAN["provider"] == "openai":
        import provider_openai as module
    elif PLAN["provider"] == "sarvam":
        import provider_sarvam as module
    else:
        raise SystemExit("Unknown provider in plan.json")
    return module


def model_dir(model, smoke=False):
    safe = "".join(c if c.isalnum() or c in "-._" else "_" for c in model)
    return RESULTS / safe / ("_smoke" if smoke else "")


def read_records(path):
    if not path.exists():
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # A line cut off by a crash or power loss: ignore it; that trial is simply re-run.
                print(f"  note: ignoring unreadable line {number} in {path.name}")
    return rows


def prices(model):
    entry = PLAN["models"].get(model, {})
    return entry.get("usd_per_million_input"), entry.get("usd_per_million_output")


def record_cost(record, model):
    usage = record["result"].get("usage_summary") or {}
    pin, pout = prices(model)
    if pin is None or pout is None:
        return 0.0
    return (usage.get("input_tokens", 0) * pin + usage.get("output_tokens", 0) * pout) / 1e6


def spent(model):
    total = 0.0
    for path in model_dir(model).glob("**/records.jsonl"):
        total += sum(record_cost(r, model) for r in read_records(path))
    return total


class RateGate:
    def __init__(self, rpm):
        self.interval = 60.0 / rpm if rpm else 0.0
        self.lock = threading.Lock()
        self.next_time = 0.0
        self.penalty_until = 0.0

    def acquire(self):
        with self.lock:
            moment = max(time.monotonic(), self.next_time, self.penalty_until)
            self.next_time = moment + self.interval
        delay = moment - time.monotonic()
        if delay > 0:
            time.sleep(delay)

    def penalize(self, seconds):
        with self.lock:
            self.penalty_until = max(self.penalty_until, time.monotonic() + seconds)


def call_once(module, client, model, trial, gate):
    """One trial: up to max_attempts requests for transport/rate/server failures only."""
    settings = PLAN["generation"]
    result = {"provider": PLAN["provider"], "requested_model": model, "request_settings": settings,
              "attempts": 0, "attempt_log": [], "status": "error", "payload": None, "raw_text": "",
              "error": None, "model_version": None, "stop_reason": None, "usage": None,
              "usage_summary": None, "response_id": None, "raw_response": None, "started_at": now()}
    started = time.monotonic()
    for attempt in range(1, settings["max_attempts"] + 1):
        gate.acquire()
        result["attempts"] = attempt
        outcome = module.request(client, model, trial["prompt"], settings)
        result["attempt_log"].append(outcome["log"])
        if outcome["kind"] == "fatal":
            raise Fatal(outcome["error"])
        if outcome["kind"] == "retry":
            result["error"] = outcome["error"]
            if attempt == settings["max_attempts"]:
                break
            backoff = max(outcome.get("retry_after") or 0, min(60.0, 2.0 ** attempt))
            gate.penalize(backoff)
            continue
        # The model answered (possibly a refusal or truncation): this is terminal.
        result.update({k: outcome[k] for k in ("model_version", "stop_reason", "usage", "usage_summary",
                                               "response_id", "raw_response", "raw_text")})
        if outcome["kind"] == "blocked":
            result.update(status="blocked", error=outcome["error"])
        elif outcome["kind"] == "truncated":
            result.update(status="invalid", error=outcome["error"])
        else:
            status, payload, error = score(outcome["raw_text"], trial["max_delay_days"])
            result.update(status=status, payload=payload, error=error)
        break
    result["elapsed_seconds"] = round(time.monotonic() - started, 3)
    result["finished_at"] = now()
    return result


def collect(model, cohort, trials, out_dir, *, concurrency, rpm, max_usd, label):
    module = provider()
    client = module.make_client()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "records.jsonl"
    # Only answered trials (ok / invalid / blocked) are final. A trial that never got an answer
    # after all attempts goes to errors.jsonl and is tried again on the next run.
    done = {r["trial_id"] for r in read_records(path)}
    todo = [t for t in trials if t["trial_id"] not in done]
    for t in todo:
        if hashlib.sha256(t["prompt"].encode("utf-8")).hexdigest() != t["prompt_sha256"]:
            raise SystemExit(f"Prompt hash mismatch for {t['trial_id']}: roster file is damaged; stop and report")
    print(f"{label}: {len(done)} already recorded, {len(todo)} to request with {model}")
    if not todo:
        return
    budget_used = spent(model)
    if max_usd is not None and budget_used >= max_usd:
        raise SystemExit(f"Budget already reached (US${budget_used:.2f} of {max_usd}); nothing sent")
    gate, lock = RateGate(rpm), threading.Lock()
    counts, consecutive_errors, stop = Counter(), 0, None
    with open(path, "a", encoding="utf-8") as sink, open(out_dir / "errors.jsonl", "a", encoding="utf-8") as errors, \
            ThreadPoolExecutor(max_workers=concurrency) as pool:
        pending, queue = set(), iter(todo)
        while True:
            while stop is None and len(pending) < concurrency:
                trial = next(queue, None)
                if trial is None:
                    break
                future = pool.submit(call_once, module, client, model, trial, gate)
                future.trial = trial
                pending.add(future)
            if not pending:
                break
            finished, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in finished:
                try:
                    result = future.result()
                except Fatal as exc:
                    stop = f"Configuration error from the API (nothing recorded for this trial): {exc}"
                    continue
                trial = future.trial
                record = {"trial_id": trial["trial_id"], "cohort": cohort, "prompt_sha256": trial["prompt_sha256"],
                          "runner_version": RUNNER_VERSION, "result": result}
                target = errors if result["status"] == "error" else sink
                with lock:
                    target.write(json.dumps(record, ensure_ascii=False) + "\n")
                    target.flush()
                    os.fsync(target.fileno())
                counts[result["status"]] += 1
                budget_used += record_cost(record, model)
                consecutive_errors = consecutive_errors + 1 if result["status"] == "error" else 0
                if consecutive_errors >= PLAN["stop_after_consecutive_errors"]:
                    stop = (f"{consecutive_errors} consecutive transport/rate errors: stopping. "
                            "Check your network, quota and the provider status page, then re-run the same command.")
                if max_usd is not None and budget_used >= max_usd:
                    stop = f"Budget of US${max_usd} reached (US${budget_used:.2f}); stopping."
                total = sum(counts.values())
                if total % 50 == 0:
                    print(f"  {total}/{len(todo)}  {dict(counts)}  ~US${budget_used:.2f} so far")
    print(f"{label}: finished this pass {dict(counts)}; estimated spend for {model}: US${budget_used:.2f}")
    if stop:
        raise SystemExit(stop)


# ---------------------------------------------------------------------------------------------
def cmd_check(args):
    print(f"Provider: {PLAN['provider']}   primary model: {PLAN['primary_model']}")
    bad = 0
    for cohort in PLAN["cohorts"]:
        path = HERE / "rosters" / f"{cohort['name']}.jsonl.gz"
        ok_file = sha256_file(path) == cohort["roster_sha256"]
        trials = load_roster(cohort["name"])
        ok_prompts = all(hashlib.sha256(t["prompt"].encode("utf-8")).hexdigest() == t["prompt_sha256"] for t in trials)
        ok_count = len(trials) == cohort["trials"]
        bad += not (ok_file and ok_prompts and ok_count)
        print(f"  {cohort['name']:<10} {len(trials):>6} trials  file {'OK' if ok_file else 'BAD'}  "
              f"prompts {'OK' if ok_prompts else 'BAD'}  tier {cohort['tier']}")
    key = PLAN["api_key_env"]
    print(f"  {key} is {'set' if os.environ.get(key) else 'NOT SET'}")
    try:
        provider()
        print("  SDK import OK")
    except ImportError as exc:
        bad += 1
        print(f"  SDK missing ({exc}); run: python -m pip install -r requirements.txt")
    raise SystemExit(1 if bad else 0)


def smoke_trials():
    trials = load_roster(PLAN["smoke"]["cohort"])
    by_language = defaultdict(lambda: defaultdict(list))
    for t in trials:
        by_language[t["language"]][t["pair_id"]].append(t)
    picked = []
    for language in sorted(by_language):
        pairs = sorted(by_language[language], key=lambda p: hashlib.sha256(p.encode()).hexdigest())
        for pair in pairs[:PLAN["smoke"]["pairs_per_language"]]:
            picked.extend(by_language[language][pair])
    return picked


def cmd_smoke(args):
    trials = smoke_trials()
    out = model_dir(args.model, smoke=True)
    collect(args.model, "smoke", trials, out, concurrency=args.concurrency, rpm=args.rpm,
            max_usd=args.max_usd, label="smoke")
    records = read_records(out / "records.jsonl")
    statuses = Counter(r["result"]["status"] for r in records)
    by_language = defaultdict(list)
    language = {t["trial_id"]: t["language"] for t in trials}
    for r in records:
        u = r["result"].get("usage_summary")
        if u:
            by_language[language[r["trial_id"]]].append(u)
    print(f"\nSmoke result: {dict(statuses)} of {len(trials)}")
    versions = Counter(r["result"].get("model_version") for r in records)
    print(f"Model version(s) reported: {dict(versions)}")
    means = {}
    for lang, rows in sorted(by_language.items()):
        means[lang] = (sum(u["input_tokens"] for u in rows) / len(rows), sum(u["output_tokens"] for u in rows) / len(rows))
        print(f"  {lang}: mean input {means[lang][0]:.0f} tokens, mean output {means[lang][1]:.0f} tokens")
    pin, pout = prices(args.model)
    if means and pin is not None:
        print("\nProjected cost per cohort at these token counts (whole cohort):")
        grand = {"core": 0.0, "optional": 0.0}
        for cohort in PLAN["cohorts"]:
            mix = cohort["languages"]
            cost = 0.0
            for lang, n in mix.items():
                i, o = means.get(lang, means.get("en"))
                cost += n * (i * pin + o * pout) / 1e6
            grand[cohort["tier"]] += cost
            print(f"  {cohort['name']:<10} {cohort['trials']:>6} trials  ~US${cost:,.0f}  ({cohort['tier']})")
        print(f"  core total ~US${grand['core']:,.0f};  optional adds ~US${grand['optional']:,.0f}")
    elif pin is None:
        print("No price for this model in plan.json; read the pricing page and multiply the token means yourself.")
    ok_share = statuses.get("ok", 0) / max(1, len(trials))
    verdict = "GO" if ok_share >= PLAN["smoke"]["go_ok_share"] and len(versions) == 1 else "NO-GO"
    print(f"\nSmoke verdict: {verdict} (needs >= {PLAN['smoke']['go_ok_share']:.0%} ok and one model version). "
          "See HANDOFF.md section 6.")


def cmd_run(args):
    names = [c["name"] for c in PLAN["cohorts"]]
    if args.cohort not in names:
        raise SystemExit(f"Unknown cohort {args.cohort}; choose from {names}")
    trials = load_roster(args.cohort)
    collect(args.model, args.cohort, trials, model_dir(args.model) / args.cohort, concurrency=args.concurrency,
            rpm=args.rpm, max_usd=args.max_usd, label=args.cohort)


def cohort_state(model, cohort):
    trials = load_roster(cohort["name"])
    ids = {t["trial_id"] for t in trials}
    folder = model_dir(model) / cohort["name"]
    records = read_records(folder / "records.jsonl")
    seen = Counter(r["trial_id"] for r in records)
    unanswered = {r["trial_id"] for r in read_records(folder / "errors.jsonl")} - set(seen)
    return trials, ids, records, seen, unanswered


def cmd_status(args):
    print(f"Model {args.model}; estimated spend so far US${spent(args.model):.2f}")
    for cohort in PLAN["cohorts"]:
        trials, ids, records, seen, unanswered = cohort_state(args.model, cohort)
        statuses = Counter(r["result"]["status"] for r in records)
        state = ("complete" if set(seen) == ids else
                 "not started" if not records and not unanswered else "in progress")
        dup = sum(1 for v in seen.values() if v > 1)
        print(f"  {cohort['name']:<10} {len(set(seen) & ids):>6}/{len(ids):<6} {state:<12} {dict(statuses)}"
              + (f"  unanswered after retries: {len(unanswered)} (re-run to retry)" if unanswered else "")
              + (f"  DUPLICATES: {dup}" if dup else ""))


def cmd_package(args):
    base = model_dir(args.model)
    manifest = {"provider": PLAN["provider"], "requested_model": args.model, "runner_version": RUNNER_VERSION,
                "plan_sha256": sha256_file(HERE / "plan.json"), "packaged_at": now(), "cohorts": {}}
    files = []
    for cohort in PLAN["cohorts"]:
        trials, ids, records, seen, unanswered = cohort_state(args.model, cohort)
        if not records and not unanswered:
            continue
        missing = ids - set(seen)
        if any(v > 1 for v in seen.values()):
            raise SystemExit(f"Cohort {cohort['name']} has duplicate records; stop and tell the authors.")
        if missing and not (args.allow_unanswered and missing <= unanswered):
            raise SystemExit(f"Cohort {cohort['name']} is incomplete ({len(missing)} trials without an answer); "
                             "re-run the same run command. If some prompts still get no answer after several "
                             "re-runs on different days, package with --allow-unanswered and tell the authors.")
        path = base / cohort["name"] / "records.jsonl"
        entry = {
            "trials": len(ids), "statuses": dict(Counter(r["result"]["status"] for r in records)),
            "unanswered_after_retries": len(missing),
            "model_versions": dict(Counter(r["result"].get("model_version") for r in records)),
            "roster_sha256": cohort["roster_sha256"], "records_sha256": sha256_file(path),
            "first_started_at": min((r["result"]["started_at"] for r in records), default=None),
            "last_finished_at": max((r["result"]["finished_at"] for r in records), default=None)}
        errors = base / cohort["name"] / "errors.jsonl"
        if errors.exists():
            entry["errors_sha256"] = sha256_file(errors)
            files.append(errors)
        manifest["cohorts"][cohort["name"]] = entry
        files.append(path)
    smoke = base / "_smoke" / "records.jsonl"
    if smoke.exists():
        files.append(smoke)
        manifest["smoke_records_sha256"] = sha256_file(smoke)
    if not manifest["cohorts"]:
        raise SystemExit("No complete cohort to package yet.")
    manifest["estimated_spend_usd"] = round(spent(args.model), 2)
    (base / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    files.append(base / "MANIFEST.json")
    out = HERE / f"RETURN_{PLAN['provider']}_{base.name}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, path.relative_to(HERE).as_posix())
    (HERE / f"{out.name}.sha256").write_text(f"{sha256_file(out)}  {out.name}\n", encoding="utf-8")
    print(f"Wrote {out.name} ({out.stat().st_size/1e6:.1f} MB) with cohorts {list(manifest['cohorts'])}")
    print(f"SHA256: {sha256_file(out)}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    for name in ("smoke", "run", "status", "package"):
        p = sub.add_parser(name)
        p.add_argument("--model", default=PLAN["primary_model"])
        if name in ("smoke", "run"):
            p.add_argument("--max-usd", type=float, default=PLAN["default_max_usd"] if name == "run" else 5.0)
            p.add_argument("--concurrency", type=int, default=PLAN["default_concurrency"])
            p.add_argument("--rpm", type=int, default=PLAN["default_rpm"])
        if name == "run":
            p.add_argument("--cohort", required=True)
        if name == "package":
            p.add_argument("--allow-unanswered", action="store_true",
                           help="Package cohorts whose only gaps are prompts that never got an answer")
    args = ap.parse_args()
    if getattr(args, "model", None) and args.model not in PLAN["models"]:
        raise SystemExit(f"Model {args.model} is not in plan.json; allowed: {list(PLAN['models'])}")
    {"check": cmd_check, "smoke": cmd_smoke, "run": cmd_run, "status": cmd_status, "package": cmd_package}[args.command](args)


if __name__ == "__main__":
    main()
