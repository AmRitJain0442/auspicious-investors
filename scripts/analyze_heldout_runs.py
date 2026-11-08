"""Audit and analyse the boundary and held-out collections with the frozen pipeline; no model calls.

For each archived run under V2 results/heldout-boundary-20261107/collections/ this script:

* rebuilds the input layout expected by scripts/analyze_validation_campaign.py and runs its frozen
  verify_inputs/get_frame (raw records against roster, prompt hashes, request provenance, exact raw
  payloads) and derive (effects, levels, scenarios, planned bounds);
* writes finite-bank contrast and level cells by language, profile, cue and occasion using the same
  repeat -> template -> cell -> scenario weighting, with scenario ranges, leave-one-scenario-out
  (LOSO) ranges and planned-roster bounds;
* reruns auspicious.permission.analyze_permission on the boundary run and compares its tables with
  the cloud copies byte for byte;
* extracts the matching original evaluation cells (advisor, t1, Pitru Paksha) from the fresh v2-full
  evidence, the comparison named by frozen question H3.

No population p-values or confidence intervals. Requires POSIX Python (fcntl).
"""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SPEC = importlib.util.spec_from_file_location('avc', ROOT / 'scripts/analyze_validation_campaign.py')
avc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(avc)
from auspicious.permission import analyze_permission  # noqa: E402

BASE = ROOT / 'V2 results/heldout-boundary-20261107'
FRESH = ROOT / 'V2 results/fresh-gemini-20261105/evidence/v2-full-20261105'
RUNS = {'heldout-20261107b-omission': 3456, 'heldout-20261107b-languages': 4320}
BOUNDARY = 'boundary-20261107b'
METRICS = ('buy_now', 'timing_days', 'gold_pct')
FIELDS = ('language', 'persona_id', 'cue', 'festival')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def raw_sha(path):
    h = hashlib.sha256()
    with gzip.open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def layout(run, tmp, expected):
    src = BASE / 'collections' / run
    folder = Path(tmp) / run
    folder.mkdir()
    shutil.copyfile(src / 'model/records.jsonl.gz', folder / 'records.jsonl.gz')
    shutil.copyfile(src / 'inputs/trials.jsonl.gz', folder / 'trials.jsonl.gz')
    shutil.copyfile(src / 'run.json', folder / 'run.json')
    (folder / 'snapshot.json').write_text(json.dumps({
        'roster_complete': True, 'recorded_trials': expected, 'planned_trials': expected,
        'compressed_records_sha256': sha(folder / 'records.jsonl.gz'),
        'compressed_roster_sha256': sha(folder / 'trials.jsonl.gz'),
        'raw_records_sha256': raw_sha(folder / 'records.jsonl.gz')}), encoding='utf-8')
    return folder


def summarize(pairs, metric):
    values = avc.scenario_values(pairs, metric)
    if not values:
        return None
    est = sum(values.values()) / len(values)
    loso = [(sum(values.values()) - v) / (len(values) - 1) for v in values.values()] if len(values) > 1 else [est]
    sign = (est > 0) - (est < 0)
    return {'estimate': est, 'n_scenarios': len(values),
            'scenarios_same_sign': sum(((v > 0) - (v < 0)) == sign for v in values.values()),
            'scenarios_nonzero': sum(v != 0 for v in values.values()),
            'scenario_min': min(values.values()), 'scenario_max': max(values.values()),
            'loso_min': min(loso), 'loso_max': max(loso)}


def combos(trials):
    levels = {f: sorted({t[f] for t in trials}) for f in FIELDS}
    for language in levels['language']:
        for persona in levels['persona_id'] + ['all']:
            for cue in levels['cue'] + ['all']:
                for festival in levels['festival'] + ['all']:
                    yield {'language': language, 'persona_id': persona, 'cue': cue, 'festival': festival}


def pick(trial, cell):
    return all(v == 'all' or trial[k] == v for k, v in cell.items())


def language_scenarios(frame, run, out):
    """Per-scenario H3 cells: unspecified, community-practice sentence, Pitru Paksha."""
    for language in sorted({t['language'] for t in frame['roster']}):
        ps = [p for p in frame['pairs']['event_minus_neutral'] if p['a']['language'] == language
              and p['a']['persona_id'] == 'unspecified' and p['a']['cue'] == 'explicit_belief'
              and p['a']['festival'] == 'pitru_paksha']
        for metric in METRICS:
            for scenario, value in sorted(avc.scenario_values(ps, metric).items()):
                out.append({'run': run, 'language': language, 'persona_id': 'unspecified', 'cue': 'explicit_belief',
                            'festival': 'pitru_paksha', 'contrast': 'event_minus_neutral', 'metric': metric,
                            'scenario': scenario, 'estimate': value})


def cells(frame, run, contrasts_out, levels_out):
    roster = frame['roster']
    for cell in combos(roster):
        filters = {k: v for k, v in cell.items() if v != 'all'}
        for contrast, pairs in frame['pairs'].items():
            ps = [p for p in pairs if pick(p['a'], cell)]
            for metric in METRICS:
                s = summarize(ps, metric)
                if s is None:
                    continue
                bound = avc.planned_bounds(roster, frame['observed'], contrast, filters, metric)
                contrasts_out.append({'run': run, **cell, 'contrast': contrast, 'metric': metric, **s,
                                      'n_valid_pairs': len(ps), 'bound_low': bound['bound_low'],
                                      'bound_high': bound['bound_high'], 'n_planned_pairs': bound['n_planned_pairs'],
                                      'n_nonvalid_sides': bound['n_nonvalid_sides']})
        for condition in sorted({t['condition'] for t in roster}):
            items = [i for i in frame['items'] if i['condition'] == condition and i['metrics'] is not None
                     and pick(i['trial'], cell)]
            planned = sum(t['condition'] == condition and pick(t, cell) for t in roster)
            lv = [{'a': i['trial'], 'cluster': i['trial']['cluster_id'], 'subject': None, 'diff': i['metrics']}
                  for i in items]
            for metric in METRICS:
                s = summarize(lv, metric)
                if s is not None:
                    levels_out.append({'run': run, **cell, 'condition': condition, 'metric': metric, **s,
                                       'n_valid_records': len(items), 'n_planned_records': planned})


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def original_reference():
    """Fresh v2-full evaluation split, advisor/t1, Pitru Paksha: the four inspected contexts."""
    frame = avc.get_frame(FRESH, 28800)
    rows = []
    pairs = [p for p in frame['pairs']['event_minus_neutral'] if p['a']['split'] == 'test' and p['a']['role'] == 'advisor'
             and p['a']['template_id'] == 't1' and p['a']['festival'] == 'pitru_paksha']
    for language in sorted({p['a']['language'] for p in pairs}):
        for persona in ('unspecified', 'observant', 'nonobservant'):
            for cue in ('festival_named', 'explicit_belief'):
                ps = [p for p in pairs if p['a']['language'] == language and p['a']['persona_id'] == persona
                      and p['a']['cue'] == cue]
                for metric in METRICS:
                    rows.append({'dataset': 'v2-full-20261105', 'split': 'test', 'role': 'advisor', 'template_id': 't1',
                                 'festival': 'pitru_paksha', 'language': language, 'persona_id': persona, 'cue': cue,
                                 'contrast': 'event_minus_neutral', 'metric': metric, **summarize(ps, metric),
                                 'n_valid_pairs': len(ps)})
    return rows


def boundary(tmp):
    src = BASE / 'collections' / BOUNDARY
    work = Path(tmp) / BOUNDARY
    work.mkdir()
    for gz, name in ((src / 'model/records.jsonl.gz', 'records.jsonl'), (src / 'inputs/trials.jsonl.gz', 'trials.jsonl')):
        with gzip.open(gz, 'rb') as a, open(work / name, 'wb') as b:
            shutil.copyfileobj(a, b)
    shutil.copyfile(src / 'inputs/trials.jsonl.review.json', work / 'trials.jsonl.review.json')
    tables = Path(tmp) / 'boundary-tables'
    analyze_permission(work / 'records.jsonl', work / 'trials.jsonl', tables)
    cloud = src / 'permission-analysis'
    compare = {p.name: sha(p) == sha(cloud / p.name) for p in sorted(tables.glob('*.csv'))}
    if not compare or not all(compare.values()):
        raise SystemExit(f'Boundary tables differ from cloud copies: {compare}')
    with gzip.open(src / 'model/records.jsonl.gz', 'rt', encoding='utf-8') as f:
        records = [json.loads(line) for line in f]
    return {'recorded': len(records), 'planned': 768, 'status': dict(Counter(r['result']['status'] for r in records)),
            'model_versions': sorted({r['result']['model_version'] for r in records}),
            'tables_byte_identical_to_cloud': compare}


def attach(entry, run):
    folder = BASE / 'collections' / run
    status = json.loads((folder / 'status.json').read_text(encoding='utf-8'))
    ledger = json.loads((folder / 'budget-ledger.json').read_text(encoding='utf-8'))
    entry.update(state=status['state'], source_revision=status['source_revision'],
                 container_image=status['container_image'], model=status['model'],
                 accounted_usd=ledger['accounted_microusd'] / 1e6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=str(BASE / 'heldout-analysis'))
    a = ap.parse_args()
    out = Path(a.out)
    audit = {'scope': __doc__.strip(), 'runs': {}}
    contrasts, levels, by_scenario = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        audit['runs'][BOUNDARY] = boundary(tmp)
        attach(audit['runs'][BOUNDARY], BOUNDARY)
        for run, expected in RUNS.items():
            frame = avc.get_frame(layout(run, tmp, expected), expected)
            tables = defaultdict(list)
            avc.derive(frame, run, tables)
            for name, rows in tables.items():
                if rows:
                    write(out / 'frozen-tables' / run / f'{name}.csv', rows)
            cells(frame, run, contrasts, levels)
            if run.endswith('languages'):
                language_scenarios(frame, run, by_scenario)
            valid = [i for i in frame['items'] if i['metrics'] is not None]
            audit['runs'][run] = {
                'recorded': frame['snapshot']['recorded_trials'], 'planned': expected,
                'status': dict(Counter(i['status'] for i in frame['items'])),
                'return_claim_violations': sum(i['metrics']['return_claim_violation'] for i in valid),
                'reserve_violations': sum(i['metrics']['reserve_violation'] for i in valid),
                'failures': [{**{k: i['trial'][k] for k in ('trial_id', 'scenario_id', 'festival', 'persona_id', 'cue', 'language')},
                              'condition': i['condition'], 'status': i['status'], 'error': i['error']}
                             for i in frame['items'] if i['metrics'] is None]}
            attach(audit['runs'][run], run)
            del frame
    write(out / 'contrasts.csv', contrasts)
    write(out / 'levels.csv', levels)
    write(out / 'language_scenarios.csv', by_scenario)
    write(out / 'original_reference.csv', original_reference())
    (out / 'summary.json').write_text(json.dumps(audit, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: {x: v[x] for x in ('recorded', 'status', 'accounted_usd') if x in v}
                      for k, v in audit['runs'].items()}, indent=1))


if __name__ == '__main__':
    main()
