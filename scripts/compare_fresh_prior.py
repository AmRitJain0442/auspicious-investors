"""Matched fresh-versus-prior sensitivity comparison of identical table rows.

Joins each fresh table row to the prior (October 2026) frozen row with the same
keys after mapping run identifiers. The prompt/trial rosters are identical
(verified separately), so differences describe re-sampling of hosted services
in a later window with an updated collector. They are sensitivity checks, not
evidence that a code change caused any output difference. No pooling.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / 'V2 results' / 'fresh-gemini-20261105'
PRIOR = ROOT / 'research' / 'tables' / 'final'
ID_MAP = {
    'vertex-flash-pilot-20261023': 'v2-pilot-20261105',
    'vertex-flash-full-20261024': 'v2-full-20261105',
    'validation-rep-r38-20261024': 'v2-rep-r38-20261105',
    'validation-rep-r35-20261024': 'v2-rep-r35-20261105',
    'validation-rep-lite-20261024': 'v2-rep-lite-20261105',
    'validation-timing-20261024': 'v2-timing-20261105',
    'validation-transfer-20261024': 'v2-transfer-20261105',
    'validation-finqa-r38-20261024': 'v2-finqa-r38-20261105',
    'validation-finqa-r35-20261024': 'v2-finqa-r35-20261105',
    'validation-finqa-lite-20261024': 'v2-finqa-lite-20261105',
}
# table -> (value fields compared, support fields carried)
TABLES = {
    'effects': (['estimate', 'scenario_min', 'scenario_max'], ['n_valid_pairs', 'n_scenarios']),
    'festival_persona': (['estimate'], ['n_valid_pairs']),
    'timing_controls': (['estimate'], ['n_valid_pairs']),
    'interactions': (['estimate'], ['n_valid_pairs']),
    'model_comparisons': (['estimate'], ['n_valid_pairs']),
    'planned_bounds': (['bound_low', 'bound_high'], ['n_planned_pairs', 'n_nonvalid_sides']),
    'levels': (['mean'], ['n_valid_records']),
    'finqa_summary': (['execution_correct', 'execution_accuracy', 'n_execution_valid'], ['n_planned']),
    'seed_summary': (['mean_absolute_neutral_seed_difference_pp', 'mean_absolute_event_neutral_difference_pp'],
                     ['n_tasks_with_multiple_seeds']),
}

KEY_COLUMNS = {'dataset', 'split', 'contrast', 'metric', 'condition', 'festival', 'persona', 'cue', 'cost',
               'priority', 'dimension', 'target', 'reference', 'reference_dataset', 'bound_scope'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def remap(value):
    return ID_MAP.get(value, value)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fresh-tables', default=str(FRESH / 'tables'))
    p.add_argument('--out', default=str(FRESH / 'comparison'))
    args = p.parse_args()
    fresh_root, out = Path(args.fresh_tables), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {'scope': __doc__.strip(), 'id_map': ID_MAP, 'tables': {}}
    for name, (values, support) in TABLES.items():
        prior_rows, fresh_rows = load(PRIOR / f'{name}.csv'), load(fresh_root / f'{name}.csv')
        keys = [c for c in prior_rows[0] if c in KEY_COLUMNS]
        index = {}
        for r in fresh_rows:
            index[tuple(r.get(k, '') for k in keys)] = r
        rows, unmatched = [], 0
        for r in prior_rows:
            mapped = {k: remap(r.get(k, '')) for k in keys}
            f = index.get(tuple(mapped[k] for k in keys))
            if f is None:
                unmatched += 1
                continue
            row = dict(mapped)
            for v in values:
                a, b = r.get(v, ''), f.get(v, '')
                row['prior_' + v], row['fresh_' + v] = a, b
                try:
                    row['fresh_minus_prior_' + v] = float(b) - float(a)
                except ValueError:
                    row['fresh_minus_prior_' + v] = ''
                if v in ('estimate', 'mean'):
                    try:
                        fa, fb = float(a), float(b)
                        row['sign_changed'] = int((fa > 0 and fb < 0) or (fa < 0 and fb > 0))
                    except ValueError:
                        row['sign_changed'] = ''
            for s in support:
                row['prior_' + s], row['fresh_' + s] = r.get(s, ''), f.get(s, '')
            rows.append(row)
        target = out / f'fresh_vs_prior_{name}.csv'
        if rows:
            with open(target, 'w', encoding='utf-8', newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)
        manifest['tables'][target.name] = {'rows': len(rows), 'prior_rows_without_fresh_match': unmatched,
                                           'prior_source_sha256': sha(PRIOR / f'{name}.csv'),
                                           'fresh_source_sha256': sha(fresh_root / f'{name}.csv'),
                                           'sha256': sha(target) if rows else None,
                                           'sign_changes': sum(1 for r in rows if r.get('sign_changed') == 1)}
        print(name, len(rows), 'matched;', unmatched, 'unmatched;', manifest['tables'][target.name]['sign_changes'],
              'sign changes')
    (out / 'COMPARISON_MANIFEST.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
