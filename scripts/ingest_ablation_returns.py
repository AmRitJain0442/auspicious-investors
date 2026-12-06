"""Verify a returned cross-provider ZIP and rebuild study-format records for the frozen analyses.

The handoff folders carry slim rosters; the friend's runner returns one record per trial_id. This
script checks the ZIP against its MANIFEST and the handoff record, requires every finished cohort to
be complete (exactly one record per planned trial, prompt hashes equal), rejoins each record to its
full frozen trial, and writes {trial, result, collection} records like the Gemini collections:

    <out>/<model>/<cohort>/records.jsonl.gz   (study format)
    <out>/<model>/<cohort>/trials.jsonl.gz    (the frozen full roster, copied byte for byte)
    <out>/<model>/INGEST.json                 (checks, counts, hashes)

    python -B scripts/ingest_ablation_returns.py --zip RETURN_openai_gpt-6.2-sol.zip --out <folder>
"""
import argparse
import gzip
import hashlib
import io
import json
import shutil
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = json.loads((ROOT / 'research/ablation-handoff/HANDOFF_RECORD.json').read_text(encoding='utf-8'))
STATUSES = {'ok', 'invalid', 'blocked', 'error'}


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def read_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f]


def write_gz(path, rows):
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb', mtime=0, filename='') as g:
        for row in rows:
            g.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n').encode('utf-8'))
    path.write_bytes(buffer.getvalue())


def parse_lines(raw):
    """Parse JSONL as the runner does: a line cut off by a crash is skipped (that trial was re-run)."""
    rows, torn = [], 0
    for line in raw.decode('utf-8').splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            torn += 1
    return rows, torn


def ingest(zip_path, out):
    z = zipfile.ZipFile(zip_path)
    names = z.namelist()
    manifest_name = next(n for n in names if n.endswith('/MANIFEST.json'))
    manifest = json.loads(z.read(manifest_name))
    base = manifest_name.rsplit('/', 1)[0]
    provider = manifest['provider']
    expected_plan = RECORD['packages'][provider]['plan_sha256']
    if manifest['plan_sha256'] != expected_plan:
        raise SystemExit(f'plan.json was changed: {manifest["plan_sha256"]} != {expected_plan}')
    model = manifest['requested_model']
    target = out / base.split('/')[-1]
    if target.exists():
        shutil.rmtree(target)
    report = {'zip': zip_path.name, 'zip_sha256': sha_bytes(zip_path.read_bytes()), 'provider': provider,
              'requested_model': model, 'runner_version': manifest['runner_version'], 'cohorts': {}}
    for cohort, info in manifest['cohorts'].items():
        source = RECORD['rosters'][cohort]
        if info['roster_sha256'] != source['slim_sha256']:
            raise SystemExit(f'{cohort}: roster checksum differs from the one shipped')
        raw = z.read(f'{base}/{cohort}/records.jsonl')
        if sha_bytes(raw) != info['records_sha256']:
            raise SystemExit(f'{cohort}: records file does not match MANIFEST')
        returned, torn = parse_lines(raw)
        trials = read_gz(ROOT / source['source'])
        roster = {t['trial_id']: t for t in trials}
        seen = Counter(r['trial_id'] for r in returned)
        if any(v != 1 for v in seen.values()) or not set(seen) <= set(roster):
            raise SystemExit(f'{cohort}: duplicate or unplanned records')
        missing = set(roster) - set(seen)
        if missing:
            # Allowed only for prompts that never got an answer: keep their last error as the terminal record.
            if 'errors_sha256' not in info:
                raise SystemExit(f'{cohort}: {len(missing)} planned trials have no record')
            errors_raw = z.read(f'{base}/{cohort}/errors.jsonl')
            if sha_bytes(errors_raw) != info['errors_sha256']:
                raise SystemExit(f'{cohort}: errors file does not match MANIFEST')
            last_error = {r['trial_id']: r for r in parse_lines(errors_raw)[0]}
            if not missing <= set(last_error):
                raise SystemExit(f'{cohort}: planned trials missing without any error record')
            returned += [last_error[t] for t in sorted(missing)]
        rows, versions = [], Counter()
        for r in returned:
            trial = roster[r['trial_id']]
            result = r['result']
            if r['prompt_sha256'] != trial['prompt_sha256'] or result['status'] not in STATUSES:
                raise SystemExit(f'{cohort}: bad record for {r["trial_id"]}')
            if result['requested_model'] != model or result['provider'] != provider:
                raise SystemExit(f'{cohort}: record from another model or provider')
            versions[result.get('model_version')] += 1
            settings = dict(result['request_settings'])
            settings.pop('max_attempts', None)
            study_result = {
                'provider': provider, 'requested_model': model, 'model_version': result.get('model_version'),
                'generation': settings, 'status': result['status'], 'payload': result.get('payload'),
                'raw_text': result.get('raw_text') or '', 'error': result.get('error'),
                'finish_reason': result.get('stop_reason'), 'usage': result.get('usage') or {},
                'attempts': result.get('attempts'), 'attempt_log': result.get('attempt_log'),
                'response_id': result.get('response_id'), 'raw_response': result.get('raw_response'),
                'started_at': result.get('started_at'), 'elapsed_seconds': result.get('elapsed_seconds')}
            collection = {'cross_provider': {'runner_version': r['runner_version'], 'zip': zip_path.name,
                                             'plan_sha256': manifest['plan_sha256']}}
            rows.append({'trial': trial, 'result': study_result, 'collection': collection})
        folder = target / cohort
        folder.mkdir(parents=True)
        write_gz(folder / 'records.jsonl.gz', rows)
        shutil.copyfile(ROOT / source['source'], folder / 'trials.jsonl.gz')
        review = (ROOT / source['source']).with_name('trials.jsonl.review.json')
        if review.exists():  # review context the permission analysis reads next to its roster
            shutil.copyfile(review, folder / 'trials.jsonl.review.json')
        report['cohorts'][cohort] = {'trials': len(rows), 'unreadable_lines_skipped': torn,
                                     'statuses': dict(Counter(x['result']['status'] for x in rows)),
                                     'model_versions': dict(versions), 'source_roster': source['source']}
    (target / 'INGEST.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=1))
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--zip', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ingest(Path(a.zip).resolve(), out)


if __name__ == '__main__':
    main()
