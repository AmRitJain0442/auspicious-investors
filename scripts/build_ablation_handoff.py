"""Build the self-contained cross-provider handoff folders (Claude, OpenAI, GLM on Sarvam).

Each folder carries slim rosters (trial_id, prompt, prompt hash, pair, language, max delay) taken
byte-for-byte from the frozen Gemini rosters, a standalone runner, a frozen plan.json and HANDOFF.md.
Full trial records stay here; returned records are rejoined by trial_id with
scripts/ingest_ablation_returns.py.

    python -B scripts/build_ablation_handoff.py --out <folder outside the repo>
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
SRC = ROOT / 'research/ablation-handoff'
FRESH = 'V2 results/fresh-gemini-20261105/evidence'
ADD = 'V2 results/heldout-boundary-20261107/collections'
RUNNER_VERSION = 'mahurat-ablation-runner 1.0 (2026-12-06)'

# Priority order: finish each cohort completely before starting the next.
COHORTS = [
    ('boundary', f'{ADD}/boundary-20261107b/inputs/trials.jsonl.gz', 'core',
     'Exact client-budget boundary: delay cost just below, exactly at and just above the 16 bp budget.'),
    ('languages', f'{ADD}/heldout-20261107b-languages/inputs/trials.jsonl.gz', 'core',
     '24 contexts in English, Hindi, Tamil, Gujarati and Bengali; three calendar arms, three client profiles.'),
    ('rep', f'{FRESH}/v2-rep-r38-20261105/trials.jsonl.gz', 'core',
     'The prompt-matched model-comparison roster already run on three Gemini models (five languages).'),
    ('omission', f'{ADD}/heldout-20261107b-omission/inputs/trials.jsonl.gz', 'core',
     '24 English contexts with event, ordinary-day and calendar-omitted arms across four occasions.'),
    ('permission', f'{FRESH}/v2-permission-20261105/trials.jsonl.gz', 'core',
     'Graded delay cost against a client budget, two priorities, both block orders.'),
    ('timing', f'{FRESH}/v2-timing-20261105/trials.jsonl.gz', 'optional',
     'Free versus 1%-per-day delay under two priority instructions (English).'),
    ('transfer', f'{FRESH}/v2-transfer-20261105/trials.jsonl.gz', 'optional',
     '24 English contexts, event versus ordinary day (the earlier transfer roster).'),
]

PROVIDERS = {
    'anthropic': {
        'folder': 'MAHURAT_Handoff_Claude', 'label': 'Claude (Anthropic)', 'adapter': 'provider_claude.py',
        'sdk': 'anthropic', 'requirement': 'anthropic>=1.0', 'api_key_env': 'ANTHROPIC_API_KEY',
        'primary_model': 'claude-opus-5-5',
        'models': {
            'claude-opus-5-5': {'role': 'primary', 'usd_per_million_input': 4.0, 'usd_per_million_output': 20.0},
            'claude-sonnet-5-5': {'role': 'optional second model', 'usd_per_million_input': 2.0,
                                  'usd_per_million_output': 10.0},
            'claude-haiku-5-5': {'role': 'optional third model', 'usd_per_million_input': 0.10,
                                 'usd_per_million_output': 0.50},
        },
        'effort_note': ('Claude Opus 5.5 always thinks and rejects `temperature`, so the closest match to the Gemini '
                        'runs\' "low thinking, temperature 1" is `output_config.effort = "low"` with default sampling.'),
        'key_url': 'https://platform.claude.com/settings/keys',
        'pricing_url': 'https://platform.claude.com/docs/en/about-claude/pricing',
        'status_url': 'https://status.claude.com',
    },
    'openai': {
        'folder': 'MAHURAT_Handoff_OpenAI', 'label': 'OpenAI', 'adapter': 'provider_openai.py',
        'sdk': 'openai', 'requirement': 'openai>=2.0', 'api_key_env': 'OPENAI_API_KEY',
        'primary_model': 'gpt-6.2-sol',
        'models': {
            'gpt-6.2-sol': {'role': 'primary', 'usd_per_million_input': 2.0, 'usd_per_million_output': 10.0},
            'gpt-6-luna': {'role': 'optional second model', 'usd_per_million_input': 0.10,
                           'usd_per_million_output': 0.50},
        },
        'effort_note': ('GPT-6.2 Sol is a reasoning model: it rejects reasoning effort `none` and does not take '
                        '`temperature`, so the closest match to the Gemini runs\' "low thinking, temperature 1" is '
                        '`reasoning.effort = "low"` with default sampling.'),
        'key_url': 'https://platform.openai.com/api-keys',
        'pricing_url': 'https://developers.openai.com/api/docs/pricing',
        'status_url': 'https://status.openai.com',
    },
    'sarvam': {
        'folder': 'MAHURAT_Handoff_GLM_Sarvam', 'label': 'Sarvam Token Factory (GLM)', 'adapter': 'provider_sarvam.py',
        'sdk': 'openai', 'requirement': 'openai>=2.0', 'api_key_env': 'SARVAM_API_KEY',
        'primary_model': 'glm5.3-flash',
        # Sarvam bills in rupees: Rs 13.5 / Rs 45 per 1M tokens + 18% GST, at Rs 94 per US$ (pricing page).
        'models': {
            'glm5.3-flash': {'role': 'primary (Rs 13.5 / Rs 45 per 1M + 18% GST)',
                             'usd_per_million_input': round(13.5 * 1.18 / 94, 4),
                             'usd_per_million_output': round(45 * 1.18 / 94, 4)},
        },
        'effort_note': ('GLM-5.3 Flash on Sarvam always thinks (reasoning cannot be switched off); `reasoning_effort = '
                        '"low"` is its lowest setting and the closest match to the low thinking used in the Gemini runs. '
                        'Sampling is left at the API default.'),
        'key_url': 'https://dashboard.sarvam.ai',
        'pricing_url': 'https://www.sarvam.ai/token-factory/pricing',
        'status_url': 'https://www.sarvam.ai',
        # Pay-as-you-go accounts allow 50 requests per minute.
        'defaults': {'concurrency': 16, 'rpm': 45, 'max_usd': 35},
        'runner_version': 'mahurat-ablation-runner 1.1 (2026-12-07)',
    },
}
DEFAULTS = {'concurrency': 8, 'rpm': 120, 'max_usd': 400}

SMOKE_PAIRS = 5  # complete pairs per language in the smoke test
GENERATION = {'max_output_tokens': 4096, 'effort': 'low', 'max_attempts': 6}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='\n') as f:
        return [json.loads(line) for line in f]


def write_gz(path, rows):
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb', mtime=0, filename='') as g:
        for row in rows:
            g.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n').encode('utf-8'))
    path.write_bytes(buffer.getvalue())


def slim_rosters(staging):
    staging.mkdir(parents=True, exist_ok=True)
    plan_cohorts, record = [], {}
    for name, source, tier, description in COHORTS:
        trials = read_gz(ROOT / source)
        ids = [t['trial_id'] for t in trials]
        assert len(ids) == len(set(ids)), name
        slim = []
        for t in trials:
            assert hashlib.sha256(t['prompt'].encode('utf-8')).hexdigest() == t['prompt_sha256'], t['trial_id']
            slim.append({'trial_id': t['trial_id'], 'prompt': t['prompt'], 'prompt_sha256': t['prompt_sha256'],
                         'pair_id': t['pair_id'], 'language': t['language'],
                         'max_delay_days': t['economics']['max_delay_days']})
        slim.sort(key=lambda t: hashlib.sha256(t['trial_id'].encode()).hexdigest())
        path = staging / f'{name}.jsonl.gz'
        write_gz(path, slim)
        pair_sizes = Counter(Counter(t['pair_id'] for t in trials).values())
        plan_cohorts.append({'name': name, 'tier': tier, 'trials': len(slim), 'description': description,
                             'languages': dict(sorted(Counter(t['language'] for t in trials).items())),
                             'roster_sha256': sha(path)})
        record[name] = {'source': source, 'source_sha256': sha(ROOT / source), 'trials': len(slim),
                        'trials_per_pair': dict(pair_sizes), 'slim_sha256': sha(path)}
    return plan_cohorts, record


def render(template, values):
    for key, value in values.items():
        template = template.replace('{{' + key + '}}', str(value))
    assert '{{' not in template, template[template.index('{{'):template.index('{{') + 40]
    return template


def cohort_table(cohorts):
    rows = ['| Order | Cohort | Trials | Languages | Tier | What it tests |', '|---|---|---|---|---|---|']
    for i, c in enumerate(cohorts, 1):
        langs = ', '.join(f'{k} {v:,}' for k, v in c['languages'].items())
        rows.append(f"| {i} | `{c['name']}` | {c['trials']:,} | {langs} | {c['tier']} | {c['description']} |")
    return '\n'.join(rows)


def model_table(info):
    rows = ['| Model ID | Role | Input US$/1M tokens | Output US$/1M tokens |', '|---|---|---|---|']
    for model, m in info['models'].items():
        rows.append(f"| `{model}` | {m['role']} | {m['usd_per_million_input']:g} | {m['usd_per_million_output']:g} |")
    return '\n'.join(rows)


def build(out, force=False, only=None):
    existing = None
    if (SRC / 'HANDOFF_RECORD.json').exists():
        existing = json.loads((SRC / 'HANDOFF_RECORD.json').read_text(encoding='utf-8'))
        if only:
            clash = [p for p in only if p in existing['packages']]
            if clash and not force:
                raise SystemExit(f'{clash} already in HANDOFF_RECORD.json; use --force to rebuild them')
        elif not force:
            raise SystemExit('HANDOFF_RECORD.json exists: the sent folders are pinned to it. Use --force only for a new handoff.')
    staging = out / '_rosters'
    if staging.exists():
        shutil.rmtree(staging)
    cohorts, record = slim_rosters(staging)
    rep = read_gz(staging / 'rep.jsonl.gz')
    example = next(t for t in rep if t['language'] == 'en')
    core = sum(c['trials'] for c in cohorts if c['tier'] == 'core')
    optional = sum(c['trials'] for c in cohorts if c['tier'] == 'optional')
    # Smoke size, computed from the rep roster exactly as run_mahurat.py selects it.
    by_lang = {}
    for t in rep:
        by_lang.setdefault(t['language'], {}).setdefault(t['pair_id'], []).append(t)
    smoke = sum(len(pairs[p]) for pairs in by_lang.values()
                for p in sorted(pairs, key=lambda p: hashlib.sha256(p.encode()).hexdigest())[:SMOKE_PAIRS])
    template = (SRC / 'HANDOFF.template.md').read_text(encoding='utf-8')
    built = {}
    if only and existing:
        assert json.loads(json.dumps(record)) == existing['rosters'], 'rosters differ from the ones already sent'
    for provider, info in PROVIDERS.items():
        if only and provider not in only:
            continue
        folder = out / info['folder']
        if folder.exists():
            shutil.rmtree(folder)
        (folder / 'rosters').mkdir(parents=True)
        (folder / 'examples').mkdir()
        for c in cohorts:
            shutil.copyfile(staging / f"{c['name']}.jsonl.gz", folder / 'rosters' / f"{c['name']}.jsonl.gz")
        for name in ('run_mahurat.py', 'schema.py', info['adapter']):
            shutil.copyfile(SRC / 'src' / name, folder / name)
        (folder / 'requirements.txt').write_text(info['requirement'] + '\n', encoding='utf-8', newline='\n')
        d = info.get('defaults', DEFAULTS)
        plan = {'study': 'MAHURAT cross-provider extension', 'runner_version': info.get('runner_version', RUNNER_VERSION),
                'provider': provider, 'api_key_env': info['api_key_env'], 'primary_model': info['primary_model'],
                'models': info['models'], 'generation': GENERATION,
                'request_shape': 'one user message containing the roster prompt verbatim; no system message; '
                                 'JSON-schema structured output (schema.py)',
                'default_concurrency': d['concurrency'], 'default_rpm': d['rpm'], 'default_max_usd': d['max_usd'],
                'stop_after_consecutive_errors': 10,
                'smoke': {'cohort': 'rep', 'pairs_per_language': SMOKE_PAIRS, 'go_ok_share': 0.9},
                'cohorts': cohorts}
        (folder / 'plan.json').write_text(json.dumps(plan, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
        (folder / 'examples/example_prompt_en.txt').write_text(example['prompt'] + '\n', encoding='utf-8', newline='\n')
        doc = render(template, {
            'PROVIDER_LABEL': info['label'], 'FOLDER': info['folder'], 'PRIMARY_MODEL': info['primary_model'],
            'MODEL_TABLE': model_table(info), 'API_KEY_ENV': info['api_key_env'], 'SDK': info['sdk'],
            'KEY_URL': info['key_url'], 'PRICING_URL': info['pricing_url'], 'STATUS_URL': info['status_url'],
            'EFFORT_NOTE': info['effort_note'], 'COHORT_TABLE': cohort_table(cohorts),
            'CORE_TRIALS': f'{core:,}', 'OPTIONAL_TRIALS': f'{optional:,}', 'ALL_TRIALS': f'{core + optional:,}',
            'MAX_TOKENS': GENERATION['max_output_tokens'], 'EFFORT': GENERATION['effort'],
            'PROVIDER': provider, 'ADAPTER': info['adapter'],
            'SMOKE_TRIALS': smoke, 'MAX_USD': d['max_usd'], 'CONCURRENCY': d['concurrency'], 'RPM': d['rpm'],
        })
        built[provider] = (folder, doc)
    manifest = {}
    for provider, (folder, doc) in built.items():
        (folder / 'HANDOFF.md').write_text(doc, encoding='utf-8', newline='\n')
        sums = []
        for path in sorted(p for p in folder.rglob('*') if p.is_file()):
            sums.append(f'{sha(path)}  {path.relative_to(folder).as_posix()}')
        (folder / 'SHA256SUMS').write_text('\n'.join(sums) + '\n', encoding='utf-8', newline='\n')
        archive = out / f'{folder.name}.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for path in sorted(p for p in folder.rglob('*') if p.is_file()):
                z.write(path, (Path(folder.name) / path.relative_to(folder)).as_posix())
        manifest[provider] = {'folder': folder.name, 'zip': archive.name, 'zip_sha256': sha(archive),
                              'zip_bytes': archive.stat().st_size, 'plan_sha256': sha(folder / 'plan.json')}
    shutil.rmtree(staging)
    if only and existing:
        receipt = existing
        receipt['packages'].update(manifest)
    else:
        receipt = {'runner_version': RUNNER_VERSION, 'smoke_trials': smoke, 'core_trials': core,
                   'optional_trials': optional, 'rosters': record, 'packages': manifest}
    (SRC / 'HANDOFF_RECORD.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(receipt, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--force', action='store_true', help='Replace HANDOFF_RECORD.json (only before sending)')
    ap.add_argument('--only', nargs='+', choices=sorted(PROVIDERS),
                    help='Build only these providers and add them to the existing record')
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if ROOT in out.parents or out == ROOT:
        raise SystemExit('Write the handoff folders outside the repository')
    out.mkdir(parents=True, exist_ok=True)
    build(out, a.force, a.only)


if __name__ == '__main__':
    main()
