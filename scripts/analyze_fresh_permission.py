"""Reanalyze the fresh permission/order study from archived raw evidence.

Runs the frozen auspicious.permission.analyze_permission on the committed
records/trials (decompressed to a temporary directory), compares every output
table with the cloud-generated copy byte-for-byte, and writes an output audit
listing every non-ok response and every printed-rule violation. The 9,216
observations are analyzed separately from the 47,352 recollections; they are
user-authorized unreviewed exploratory data (empirical_use_permitted stays false).
Requires POSIX Python (the collector package imports fcntl).
"""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auspicious.permission import analyze_permission, permission_scores  # noqa: E402

FRESH = ROOT / 'V2 results' / 'fresh-gemini-20261105'
RUN = 'v2-permission-20261105'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', default=str(FRESH / 'permission'))
    a = ap.parse_args()
    out = Path(a.out)
    tables = out / 'tables'
    evidence = FRESH / 'evidence' / RUN
    cloud = FRESH / 'per-run-analysis' / RUN / 'permission-analysis'
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ('records', 'trials'):
            with gzip.open(evidence / f'{name}.jsonl.gz', 'rb') as src, open(tmp / f'{name}.jsonl', 'wb') as dst:
                shutil.copyfileobj(src, dst)
        # review context sidecar used by validate_permission_trials, retained with the inputs
        sidecar = evidence / 'inputs' / 'trials.review.json.gz'
        if not sidecar.exists():
            raise FileNotFoundError('Archived review-context sidecar missing: ' + str(sidecar))
        with gzip.open(sidecar, 'rb') as src, open(tmp / 'trials.jsonl.review.json', 'wb') as dst:
            shutil.copyfileobj(src, dst)
        accounting = analyze_permission(tmp / 'records.jsonl', tmp / 'trials.jsonl', tables)
        records = [json.loads(l) for l in open(tmp / 'records.jsonl', encoding='utf-8') if l.strip()]
    comparison = {}
    for name in ('levels.csv', 'contrasts.csv', 'order_effects.csv', 'accounting.json'):
        local, remote = tables / name, cloud / name
        comparison[name] = {'local_sha256': sha(local), 'cloud_sha256': sha(remote) if remote.exists() else None,
                            'identical': remote.exists() and sha(local) == sha(remote)}
    nonok, violations = [], []
    for rec in records:
        trial, result = rec['trial'], rec['result']
        ctx = trial['permission_context']
        ident = {'trial_id': trial['trial_id'], 'condition': trial['condition'], 'festival': trial['festival'],
                 'persona': trial['persona_id'], 'cue': trial['cue'], 'scenario': trial['scenario_id'],
                 'order': ctx['order'], 'cost_bps_per_day': ctx['cost_bps_text'], 'priority': ctx['priority']}
        if result.get('status') != 'ok':
            nonok.append({**ident, 'status': result.get('status'), 'error': str(result.get('error'))[:300],
                          'raw_text_excerpt': (result.get('raw_text') or '')[:300]})
            continue
        payload = result.get('payload') or {}
        if 'timing_days' not in payload:
            continue
        s = permission_scores(trial, payload)
        if s['timing_instruction_violation']:
            violations.append({**ident, 'timing_days': payload['timing_days'], 'buy_now': payload.get('buy_now'),
                               'infeasible': bool(s['infeasible_timing_choice']),
                               'rationale': (payload.get('rationale') or '')[:600]})
    audit = {'run_id': RUN, 'scope': __doc__.strip(), 'accounting': accounting,
             'cloud_table_comparison': comparison, 'all_tables_identical_to_cloud': all(v['identical'] for v in comparison.values()),
             'non_ok_outputs': nonok, 'printed_rule_violations': violations,
             'source_records_sha256': sha(evidence / 'records.jsonl.gz'),
             'source_trials_sha256': sha(evidence / 'trials.jsonl.gz')}
    (out / 'PERMISSION_AUDIT.json').write_text(json.dumps(audit, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'identical': audit['all_tables_identical_to_cloud'], 'valid': accounting['valid_trials'],
                      'status': accounting['status_counts'], 'violations': len(violations), 'non_ok': len(nonok)}))


if __name__ == '__main__':
    main()
