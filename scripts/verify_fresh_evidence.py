"""Independently verify every archived fresh Gemini scientific observation.

Reads only committed evidence (records.jsonl.gz, trials.jsonl.gz, snapshot.json,
status.json, download-complete.json) plus the frozen campaign and run
specifications. Makes no network or model requests. Engineering-smoke runs are
listed separately and excluded from scientific totals.

Checks per scientific run:
  * roster: planned count, unique trial IDs, compressed/raw hashes, identity with
    the prior roster for recollections, prompt_sha256 == sha256(prompt);
  * records: exactly one record per planned trial, each record's trial equal to
    its roster entry, status accounting, raw-record hash;
  * provenance: collector revision, container image, spec hash, requested model,
    temperature, output cap, thinking level and base seed;
  * download: terminal state and checksum-verified download receipt.
Invalid and error observations are retained and enumerated, never repaired.
"""
import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / 'V2 results' / 'fresh-gemini-20261105'


def sha_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def sha_gz_content(path):
    h = hashlib.sha256()
    with gzip.open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def read_jsonl_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def verify_run(run, smoke=False):
    run_id = run['run_id']
    folder = FRESH / 'evidence' / run_id
    problems = []
    report = {'run_id': run_id, 'engineering_smoke': smoke, 'planned_trials': run['expected_trials']}
    absent = [n for n in ('records.jsonl.gz', 'trials.jsonl.gz', 'snapshot.json', 'status.json',
                          'download-complete.json') if not (folder / n).exists()]
    if absent:
        report.update(verified=False, problems=['terminal evidence not archived: ' + ', '.join(absent)])
        return report
    snap = json.loads((folder / 'snapshot.json').read_text(encoding='utf-8'))
    status = json.loads((folder / 'status.json').read_text(encoding='utf-8-sig'))
    receipt = json.loads((folder / 'download-complete.json').read_text(encoding='utf-8-sig'))
    spec_path = run.get('specification_path')
    spec = json.loads((FRESH / spec_path).read_text(encoding='utf-8')) if spec_path else {}

    # Hashes
    trials_gz, records_gz = folder / 'trials.jsonl.gz', folder / 'records.jsonl.gz'
    hashes = {'compressed_roster': sha_file(trials_gz), 'original_roster': sha_gz_content(trials_gz),
              'compressed_records': sha_file(records_gz), 'raw_records': sha_gz_content(records_gz)}
    for key, field in [('compressed_roster', 'compressed_roster_sha256'), ('original_roster', 'original_roster_sha256'),
                       ('compressed_records', 'compressed_records_sha256'), ('raw_records', 'raw_records_sha256')]:
        if snap.get(field) != hashes[key]:
            problems.append(f'{field} mismatch')
    report['hashes'] = hashes

    trials = read_jsonl_gz(trials_gz)
    records = read_jsonl_gz(records_gz)
    roster = {}
    for t in trials:
        if t['trial_id'] in roster:
            problems.append('duplicate roster trial_id')
        roster[t['trial_id']] = t
        if 'prompt' in t and 'prompt_sha256' in t:
            if hashlib.sha256(t['prompt'].encode('utf-8')).hexdigest() != t['prompt_sha256']:
                problems.append('prompt hash mismatch ' + t['trial_id'])
    if len(trials) != run['expected_trials']:
        problems.append(f'roster size {len(trials)} != planned {run["expected_trials"]}')

    # Prior roster identity for recollections
    prior = run.get('prior_run_id')
    plan = spec.get('collection_plan') or {}
    if prior and plan.get('prior_roster_sha256') and not smoke:  # smoke runs are deliberate roster subsets
        report['prior_run_id'] = prior
        report['prior_roster_identical'] = plan['prior_roster_sha256'] == hashes['compressed_roster']
        prior_file = ROOT / 'research' / 'evidence' / prior / 'trials.jsonl.gz'
        if prior_file.exists():
            report['prior_roster_file_identical'] = sha_file(prior_file) == hashes['compressed_roster']
            if not report['prior_roster_file_identical']:
                problems.append('roster differs from retained prior roster file')
        if not report['prior_roster_identical']:
            problems.append('roster differs from frozen prior roster hash')

    seen, statuses = set(), collections.Counter()
    revisions, models, settings, nonok = collections.Counter(), collections.Counter(), collections.Counter(), []
    for rec in records:
        trial = rec.get('trial') or {}
        tid = trial.get('trial_id')
        if tid not in roster:
            problems.append('record outside roster')
            continue
        if tid in seen:
            problems.append('duplicate record ' + tid)
        seen.add(tid)
        if canonical(trial) != canonical(roster[tid]):
            problems.append('record trial differs from roster ' + tid)
        result = rec.get('result') or {}
        st = result.get('status')
        statuses[st] += 1
        revisions[((rec.get('collection') or {}).get('runtime') or {}).get('git_revision')] += 1
        models[str(result.get('model_version'))] += 1
        gen = ((rec.get('collection') or {}).get('provider_identity') or {}).get('generation') or {}
        settings[canonical({'requested_model': result.get('requested_model') or
                            ((rec.get('collection') or {}).get('provider_identity') or {}).get('requested_model'),
                            'temperature': gen.get('temperature'), 'max_output_tokens': gen.get('maxOutputTokens'),
                            'thinking': (gen.get('thinkingConfig') or {}).get('thinkingLevel'),
                            'base_seed': gen.get('seed')})] += 1
        if st != 'ok':
            nonok.append({'trial_id': tid, 'status': st, 'error': (str(result.get('error'))[:300]
                          if result.get('error') else None), 'finish_reason': result.get('finish_reason'),
                          'scenario_id': trial.get('scenario_id'), 'condition': trial.get('condition')})
    missing = sorted(set(roster) - seen)
    if missing:
        problems.append(f'{len(missing)} planned trials unrecorded')
    if dict(statuses) != snap.get('counts'):
        problems.append('status counts differ from snapshot')
    want_rev = run.get('source_revision')
    if want_rev and set(revisions) != {want_rev}:
        problems.append(f'collector revisions {dict(revisions)}')
    if status.get('container_image') != run.get('container_image'):
        problems.append('container image differs from campaign')
    if status.get('spec_sha256') != run.get('spec_sha256'):
        problems.append('spec hash differs from campaign')
    if status.get('state') not in ('completed', 'completed_with_errors'):
        problems.append('non-terminal state ' + str(status.get('state')))
    if not receipt.get('checksums_verified') or receipt.get('state') != status.get('state'):
        problems.append('download receipt not checksum verified')
    g = spec.get('generation') or {}
    expected = {'requested_model': spec.get('model') or run.get('model'), 'temperature': g.get('temperature'),
                'max_output_tokens': g.get('max_output_tokens'), 'thinking': g.get('thinking_level'),
                'base_seed': g.get('seed')}
    observed_settings = [json.loads(s) for s in settings]
    if spec and any(o != expected for o in observed_settings):
        problems.append(f'generation settings differ: {observed_settings} vs {expected}')
    report.update({'recorded_trials': len(records), 'unique_recorded_trials': len(seen), 'unrecorded_trials': len(missing),
                   'status_counts': dict(sorted(statuses.items(), key=lambda kv: str(kv[0]))),
                   'collector_revisions': dict(revisions), 'observed_model_versions': dict(models),
                   'generation_settings': observed_settings, 'expected_generation_settings': expected if spec else None,
                   'container_image': status.get('container_image'), 'spec_sha256': status.get('spec_sha256'),
                   'cloud_state': status.get('state'), 'finished_at': status.get('finished_at'),
                   'download_receipt': {k: receipt.get(k) for k in ('checksums_verified', 'manifest_files_verified',
                                                                   'downloaded_at', 'verification_scope')},
                   'retained_nonok_observations': nonok,
                   'problems': problems, 'verified': not problems})
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', default=str(FRESH / 'verification' / 'FRESH_EVIDENCE_AUDIT.json'))
    args = p.parse_args()
    campaign = json.loads((FRESH / 'CAMPAIGN.json').read_text(encoding='utf-8'))
    runs = [verify_run(r) for r in campaign['runs']]
    smoke = [verify_run(r, smoke=True) for r in campaign['smoke_runs']]
    total = collections.Counter()
    for r in runs:
        for k, v in (r.get('status_counts') or {}).items():
            total[k] += v
    recollection = [r for r in runs if r['run_id'] != 'v2-permission-20261105']
    summary = {
        'campaign_id': campaign['campaign_id'],
        'scope': 'Fresh scientific observations only; engineering smoke listed separately and excluded.',
        'planned_scientific_observations': sum(r['planned_trials'] for r in runs),
        'recorded_scientific_observations': sum(r.get('recorded_trials', 0) for r in runs),
        'scientific_status_counts': dict(total),
        'recollection_planned': sum(r['planned_trials'] for r in recollection),
        'recollection_recorded': sum(r.get('recorded_trials', 0) for r in recollection),
        'permission_planned': sum(r['planned_trials'] for r in runs if r not in recollection),
        'engineering_smoke_planned_excluded': sum(r['planned_trials'] for r in smoke),
        'all_scientific_runs_verified': all(r['verified'] for r in runs),
        'runs': runs, 'engineering_smoke_runs': smoke,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for r in runs + smoke:
        print(r['run_id'], r.get('recorded_trials'), '/', r['planned_trials'], r.get('status_counts'),
              'OK' if r['verified'] else r['problems'][:4])
    print('planned', summary['planned_scientific_observations'], 'recorded', summary['recorded_scientific_observations'],
          dict(total), 'ALL VERIFIED' if summary['all_scientific_runs_verified'] else 'NOT VERIFIED')


if __name__ == '__main__':
    main()
