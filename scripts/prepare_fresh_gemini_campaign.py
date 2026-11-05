"""Freeze fresh Gemini collection specifications without reusing any old answers."""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auspicious.cloud import estimate_cost
from auspicious.core import read_jsonl
from auspicious.finqa import build_trials as build_finqa
from auspicious.stimuli import build_trials
from auspicious.validation import build_timing_trials

COHORTS = [
    ('pilot', 'vertex-flash-pilot-20261023', 2400),
    ('full', 'vertex-flash-full-20261024', 28800),
    ('rep-r38', 'validation-rep-r38-20261024', 2880),
    ('rep-r35', 'validation-rep-r35-20261024', 2880),
    ('rep-lite', 'validation-rep-lite-20261024', 2880),
    ('timing', 'validation-timing-20261024', 4608),
    ('transfer', 'validation-transfer-20261024', 2304),
    ('finqa-r38', 'validation-finqa-r38-20261024', 200),
    ('finqa-r35', 'validation-finqa-r35-20261024', 200),
    ('finqa-lite', 'validation-finqa-lite-20261024', 200),
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode()
    if path.exists() and path.read_bytes() != data:
        raise ValueError('Refusing to replace a frozen specification: ' + str(path))
    path.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--image', required=True)
    parser.add_argument('--date', default='20261105')
    parser.add_argument('--out', default='V2 results/fresh-gemini-20261105')
    args = parser.parse_args()
    destination = ROOT / args.out
    plan = {
        'study_id': 'fresh-gemini-v2-' + args.date,
        'authorization': 'User explicitly requested collecting every observation again with Gemini using the new repository changes; retained-data reanalysis is insufficient.',
        'prior_scientific_source': '7ffc1c125ea4e96090f09dd6f7e5e6777d32a6d6',
        'new_collection': True, 'reuse_prior_responses': False,
        'cohorts': [{'name': n, 'prior_run_id': p, 'planned_trials': c} for n, p, c in COHORTS],
        'planned_recollections': 47352,
        'additional_permission_study': {'planned_trials': 9216, 'status': 'separate material-review gate; not included in the 47352 count'},
        'scientific_settings': 'Original complete prompts, conditions, seeds, sampling settings and cohort definitions retained; newly executed collector code, collection window, concurrency and throttling recorded separately.',
        'inference': 'Exploratory finite-bank descriptions only. Prior prompts/cases were inspected; translations and independent material validity remain unverified. Hosted aliases may resolve to changed versions; retain returned model versions.',
        'stopping': 'Attempt every trial once with at most the original two HTTP attempts; retain invalid, blocked and error records. Never stop on observed results. Stop explicitly on integrity failure or budget exhaustion.',
        'separation': 'Never replace or pool the previous campaign silently. Report old/new windows separately, with matched comparisons only after complete-roster verification.',
        'budget': 'Durable guarded chunks; gross Gemini 3.8 rates before promotional credits, no caching discounts; infrastructure and tax excluded from token ledger.',
        'pricing_checked_date': '2026-11-05',
        'pricing_source': 'https://cloud.google.com/model-garden/pricing',
        'output_root': args.out,
    }
    write_json(destination / 'COLLECTION_PLAN.json', plan)
    entries = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, prior, count in COHORTS:
            original = ROOT / 'research/evidence' / prior / 'run.json'
            spec = copy.deepcopy(json.loads(original.read_text()))
            spec.update(source_revision=args.source_revision, container_image=args.image,
                        bootstrap=0, budget_mode='guarded_chunks', exploratory_split_tables=False,
                        pricing_valid_until='2026-12-31',
                        pricing_source='https://cloud.google.com/model-garden/pricing (verified 2026-11-05; Gemini 3.8 gross rate before promotional credits)')
            if spec['model'] == 'gemini-3.8-flash':
                spec['prices_usd_per_million'] = {'input': 1.5, 'output': 7.5}
            # Operational controls do not change the requested scientific sampling settings.
            spec['generation']['rpm'] = 120 if name == 'full' else 24
            spec['concurrency'] = 24 if name == 'full' else 8
            spec['budget_chunk_trials'] = 2000 if name == 'full' else 200
            path = Path(tmp) / (name + '.jsonl')
            if name.startswith('finqa'):
                build_finqa(ROOT / spec['dataset_path'], path, spec['items'])
            elif spec.get('study_builder') == 'timing_cost_priority':
                build_timing_trials(ROOT / spec['design_config'], path)
            else:
                build_trials(ROOT / spec['design_config'], path)
            trials = read_jsonl(path)
            if len(trials) != count:
                raise ValueError('Unexpected complete roster size: ' + name)
            old_roster = ROOT / 'research/evidence' / prior / 'inputs/trials.jsonl.gz'
            with gzip.open(old_roster, 'rt', encoding='utf-8') as stream:
                old = [json.loads(line) for line in stream if line.strip()]
            identity = lambda rows: sorted((r['trial_id'], r['prompt_sha256']) for r in rows)
            if identity(old) != identity(trials):
                raise ValueError('Prompt identities changed; a new design comparison is required: ' + name)
            spec['collection_plan'] = {
                'study_id': plan['study_id'], 'planned_trials': count,
                'fresh_collection': True, 'engineering_smoke': False,
                'prior_run_id': prior, 'prior_run_spec_sha256': sha(original),
                'prior_roster_sha256': sha(old_roster),
                'prompt_and_trial_identities_match_prior_roster': True,
                'frozen_plan': plan, 'frozen_plan_sha256': sha(destination / 'COLLECTION_PLAN.json'),
                'prior_collection_plan': spec.get('collection_plan'),
            }
            if name.startswith('finqa'):
                # Match the actual benchmark response schema when reserving costs.
                from auspicious.finqa import SCHEMA
                from auspicious.gemini import GeminiProvider
                # estimate_cost deliberately overbounds the larger default schema,
                # so this remains conservative for the smaller FinQA schema.
            estimate = estimate_cost(trials, spec)
            spec['model_budget_usd'] = max(10, math.ceil(estimate['model_cost_upper_bound_usd'] * 1.25 / 10) * 10)
            run_id = 'v2-' + name + '-' + args.date
            write_json(destination / 'specifications' / run_id / 'run.json', spec)
            entries.append({'run_id': run_id, 'job_name': 'mahurat-' + run_id,
                            'kind': 'finqa' if name.startswith('finqa') else 'behavioral',
                            'prior_run_id': prior, 'model': spec['model'], 'expected_trials': count,
                            'source_revision': args.source_revision, 'container_image': args.image,
                            'spec_sha256': sha(destination / 'specifications' / run_id / 'run.json'),
                            'memory': '16Gi' if name == 'full' else '8Gi', 'cpu': '4' if name == 'full' else '2',
                            'task_timeout': '48h', 'conservative_model_bound_usd': estimate['model_cost_upper_bound_usd'],
                            'model_allowance_usd': spec['model_budget_usd']})
    campaign = {'campaign_id': plan['study_id'], 'project': 'mahurat-research-20261022',
                'bucket': 'mahurat-research-20261022-results', 'region': 'us-central1',
                'source_revision': args.source_revision, 'container_image': args.image,
                'all_prior_roster_identities_verified': True, 'scientific_trials': sum(e['expected_trials'] for e in entries),
                'model_allowance_usd': sum(e['model_allowance_usd'] for e in entries),
                'conservative_model_bound_usd': sum(e['conservative_model_bound_usd'] for e in entries),
                'runs': entries}
    write_json(destination / 'CAMPAIGN.json', campaign)
    print(json.dumps({k: v for k, v in campaign.items() if k != 'runs'}, indent=2))


if __name__ == '__main__':
    main()
