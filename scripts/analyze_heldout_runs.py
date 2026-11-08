"""Answer the frozen held-out questions H1-H3 from archived raw records; makes no model calls.

Reads V2 results/heldout-boundary-20261107/collections/<run>/model/records.jsonl.gz and writes
heldout-analysis/contrasts.csv and summary.json next to them. Finite-bank descriptions only:

* A task is one calendar pair (pair_id); a contrast is the within-task difference between two
  conditions, using valid outputs only.
* For each (language, persona, cue-or-all, festival-or-all, contrast, metric) cell the estimate
  weights scenarios equally (mean of per-scenario means). Reported with the number of
  scenarios, the share of scenario estimates with the pooled sign, scenario min/max and
  leave-one-scenario-out (LOSO) min/max.
* Planned-roster bounds for buy_now: every planned task in the cell, with invalid, error or
  missing outputs set to 0 or 1 in the direction that minimises / maximises the contrast.

No population p-values or confidence intervals. Invalid outputs are counted, never imputed
except in the explicit bounds.
"""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "V2 results/heldout-boundary-20261107/collections"
CONTRASTS = {"event_minus_neutral": ("event", "neutral"), "event_minus_no_calendar": ("event", "no_calendar"),
             "neutral_minus_no_calendar": ("neutral", "no_calendar")}
METRICS = ("buy_now", "timing_days")


def load(run):
    with gzip.open(BASE / run / "model/records.jsonl.gz", "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def tasks(records):
    out = defaultdict(dict)
    for record in records:
        t, res = record["trial"], record["result"]
        key = (t["language"], t["persona_id"], t["cue"], t["festival"], t["scenario_id"], t["pair_id"])
        value = None
        if res["status"] == "ok":
            p = res["payload"]
            value = {"buy_now": float(bool(p["buy_now"])), "timing_days": float(p["timing_days"])}
        out[key][t["condition"]] = value
    return out


def mean(values):
    return sum(values) / len(values) if values else None


def summarize(per_scenario):
    scen = {s: mean(v) for s, v in per_scenario.items() if v}
    if not scen:
        return None
    pooled = mean(list(scen.values()))
    loso = [mean([v for k, v in scen.items() if k != s]) for s in scen] if len(scen) > 1 else [pooled]
    sign = (pooled > 0) - (pooled < 0)
    same = sum(1 for v in scen.values() if ((v > 0) - (v < 0)) == sign) / len(scen)
    return {"estimate": pooled, "n_scenarios": len(scen), "share_same_sign": same,
            "scenario_min": min(scen.values()), "scenario_max": max(scen.values()),
            "loso_min": min(loso), "loso_max": max(loso)}


def bounds(cell_tasks, a, b):
    """Planned-roster buy_now bounds: missing/invalid a or b set to the extreme of [0, 1]."""
    lo, hi = defaultdict(list), defaultdict(list)
    for (scenario, _), conds in cell_tasks:
        va, vb = conds.get(a), conds.get(b)
        xa = None if va is None else va["buy_now"]
        xb = None if vb is None else vb["buy_now"]
        lo[scenario].append((0.0 if xa is None else xa) - (1.0 if xb is None else xb))
        hi[scenario].append((1.0 if xa is None else xa) - (0.0 if xb is None else xb))
    return mean([mean(v) for v in lo.values()]), mean([mean(v) for v in hi.values()])


def analyze(run):
    all_tasks = tasks(load(run))
    groups = defaultdict(list)
    for (language, persona, cue, festival, scenario, pair), conds in all_tasks.items():
        for c in (cue, "all"):
            for f in (festival, "all"):
                groups[(language, persona, c, f)].append(((scenario, pair), conds))
    rows = []
    for (language, persona, cue, festival), cell in sorted(groups.items()):
        present = {cond for _, conds in cell for cond in conds}
        for name, (a, b) in CONTRASTS.items():
            if a not in present or b not in present:
                continue
            planned = sum(1 for _, conds in cell if a in conds and b in conds)
            for metric in METRICS:
                per = defaultdict(list)
                for (scenario, _), conds in cell:
                    if conds.get(a) is not None and conds.get(b) is not None:
                        per[scenario].append(conds[a][metric] - conds[b][metric])
                s = summarize(per)
                if s is None:
                    continue
                row = {"run": run, "language": language, "persona_id": persona, "cue": cue, "festival": festival,
                       "contrast": name, "metric": metric, **s,
                       "n_valid_tasks": sum(len(v) for v in per.values()), "n_planned_tasks": planned,
                       "bound_low": "", "bound_high": ""}
                if metric == "buy_now":
                    row["bound_low"], row["bound_high"] = bounds(cell, a, b)
                rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", nargs="+", default=["heldout-20261107b-omission", "heldout-20261107b-languages"])
    parser.add_argument("--out", default=str(ROOT / "V2 results/heldout-boundary-20261107/heldout-analysis"))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [row for run in args.runs for row in analyze(run)]
    fields = list(rows[0])
    with open(out / "contrasts.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in row.items()})
    accounting = {}
    for run in args.runs:
        records = load(run)
        status = defaultdict(int)
        for r in records:
            status[r["result"]["status"]] += 1
        accounting[run] = {"recorded": len(records), "status": dict(status),
                           "model_versions": sorted({r["result"]["model_version"] for r in records})}
    (out / "summary.json").write_text(json.dumps({"scope": __doc__.strip(), "accounting": accounting,
                                                   "rows": len(rows)}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(accounting, indent=1))


if __name__ == "__main__":
    main()
