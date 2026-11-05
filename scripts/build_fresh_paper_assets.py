"""Traceable LaTeX numbers for the fresh Gemini manuscript and supplement.

Every macro \\val{key} is bound to one row/field of a checksum-recorded fresh table
(or the evidence/FinQA audit JSON) and written to CLAIM_TRACE.json with the source
file, its SHA256, row index, filters and display rule. Prior-edition values used
for sensitivity comparisons are labelled with source 'prior'. No value is typed by
hand. Leave-one-scenario-out ranges are recomputed from scenarios.csv rows because
scenarios are equally weighted (deletion mean = mean of the remaining scenarios).
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / 'V2 results' / 'fresh-gemini-20261105'
FULL, TIMING, TRANSFER = 'v2-full-20261105', 'v2-timing-20261105', 'v2-transfer-20261105'
MODELS = {'r38': 'v2-rep-r38-20261105', 'r35': 'v2-rep-r35-20261105', 'lite': 'v2-rep-lite-20261105'}
PRIOR = {FULL: 'vertex-flash-full-20261024', TIMING: 'validation-timing-20261024',
         TRANSFER: 'validation-transfer-20261024', MODELS['r38']: 'validation-rep-r38-20261024',
         MODELS['r35']: 'validation-rep-r35-20261024', MODELS['lite']: 'validation-rep-lite-20261024',
         'v2-finqa-r38-20261105': 'validation-finqa-r38-20261024',
         'v2-finqa-r35-20261105': 'validation-finqa-r35-20261024',
         'v2-finqa-lite-20261105': 'validation-finqa-lite-20261024'}
METRIC = {'buy': ('buy_now', 100), 'delay': ('timing_days', 1), 'gold': ('gold_pct', 1)}
CONTRASTS = {'ord': 'event_minus_neutral', 'omit': 'event_minus_no_calendar', 'occ': 'event_minus_occasion_control',
             'pur': 'event_minus_purchase_control', 'ordomit': 'neutral_minus_no_calendar'}
FESTS = {'dhanteras': 'dhanteras', 'akshaya': 'akshaya_tritiya', 'muhurat': 'muhurat', 'pitru': 'pitru_paksha'}
PERSONAS = ['observant', 'unspecified', 'nonobservant']
DP = {'buy': 1, 'delay': 2, 'gold': 2}
COSTS = {'c0': '0', 'chalf': '0.5', 'c2': '2', 'c10': '10'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Builder:
    def __init__(self, sources):
        self.sources, self.cache, self.trace, self.macros = sources, {}, {}, []

    def rows(self, src, name):
        key = (src, name)
        if key not in self.cache:
            path = self.sources[src] / f'{name}.csv'
            with open(path, encoding='utf-8-sig', newline='') as f:
                self.cache[key] = (list(csv.DictReader(f)), sha(path), path)
        return self.cache[key]

    def store(self, key, value, source, scale=1, dp=1, signed=False):
        if key in self.trace:
            raise ValueError('Duplicate key ' + key)
        if value is None or value == '':
            raise ValueError('Undefined displayed value ' + key)
        number = float(value) * scale
        text = format(number, ('+' if signed else '') + (',' if dp == 0 else '') + f'.{dp}f')
        if float(text.replace(',', '')) == 0:
            text = text.lstrip('+-')
        self.trace[key] = {**source, 'raw_value': value, 'scale': scale, 'decimals': dp, 'signed': signed,
                           'display': text}
        shown = ('$-$' + text[1:]) if text.startswith('-') else text  # typographic minus
        self.macros.append(r'\expandafter\def\csname result@' + key + r'\endcsname{' + shown + '}')
        return number

    def row(self, src, name, **filters):
        rows, digest, path = self.rows(src, name)
        hits = [(i, r) for i, r in enumerate(rows) if all(r.get(k) == str(v) for k, v in filters.items())]
        if len(hits) != 1:
            raise ValueError(f'{src}/{name}: expected one row for {filters}, found {len(hits)}')
        i, r = hits[0]
        return r, {'source': src, 'file': path.name, 'sha256': digest, 'row_index_zero_based': i, 'filters': filters}

    def val(self, key, src, name, field='estimate', scale=1, dp=1, signed=False, **filters):
        r, source = self.row(src, name, **filters)
        return self.store(key, r[field], {**source, 'field': field}, scale, dp, signed)

    def json_val(self, key, src, pointer, value, dp=0):
        path = self.sources[src]
        return self.store(key, value, {'source': src, 'file': path.name, 'sha256': sha(path), 'json_pointer': pointer}, dp=dp)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tables', default=str(FRESH / 'tables'))
    ap.add_argument('--permission', default=str(FRESH / 'permission' / 'tables'))
    ap.add_argument('--comparison', default=str(FRESH / 'comparison'))
    ap.add_argument('--audit', default=str(FRESH / 'verification' / 'FRESH_EVIDENCE_AUDIT.json'))
    ap.add_argument('--finqa-audit', default=str(FRESH / 'validation' / 'FINQA_PREDICTION_AUDIT.json'))
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    B = Builder({'fresh': Path(a.tables), 'prior': ROOT / 'research' / 'tables' / 'final', 'perm': Path(a.permission),
                 'cmp': Path(a.comparison), 'audit': Path(a.audit), 'finqa': Path(a.finqa_audit)})

    # ---- counts from the independent evidence audit
    audit = json.loads(Path(a.audit).read_text(encoding='utf-8'))
    B.json_val('n.planned', 'audit', '/planned_scientific_observations', audit['planned_scientific_observations'])
    B.json_val('n.recorded', 'audit', '/recorded_scientific_observations', audit['recorded_scientific_observations'])
    for st in ('ok', 'invalid', 'error'):
        B.json_val('n.' + st, 'audit', '/scientific_status_counts/' + st, audit['scientific_status_counts'].get(st, 0))
    B.json_val('n.recollection', 'audit', '/recollection_planned', audit['recollection_planned'])
    B.json_val('n.permission', 'audit', '/permission_planned', audit['permission_planned'])
    B.json_val('n.smoke', 'audit', '/engineering_smoke_planned_excluded', audit['engineering_smoke_planned_excluded'])
    for i, run in enumerate(audit['runs']):
        short = run['run_id'].replace('-20261105', '').replace('v2-', '')
        for st in ('ok', 'invalid', 'error'):
            B.json_val(f'run.{short}.{st}', 'audit', f'/runs/{i}/status_counts/{st}', (run.get('status_counts') or {}).get(st, 0))
        B.json_val(f'run.{short}.planned', 'audit', f'/runs/{i}/planned_trials', run['planned_trials'])
    rec = [r for r in audit['runs'] if r['run_id'] != 'v2-permission-20261105']
    for st in ('ok', 'invalid', 'error'):
        B.store('n.recollection.' + st, sum((r.get('status_counts') or {}).get(st, 0) for r in rec),
                {'source': 'audit', 'file': Path(a.audit).name, 'sha256': sha(a.audit),
                 'derivation': f'sum of runs[*].status_counts.{st} excluding v2-permission-20261105'}, dp=0)

    # ---- original evaluation partition: five contrasts, fresh and prior
    for ck, contrast in CONTRASTS.items():
        for mk, (metric, scale) in METRIC.items():
            for src, ds in (('fresh', FULL), ('prior', PRIOR[FULL])):
                tag = '' if src == 'fresh' else '.prior'
                B.val(f'orig.{ck}.{mk}{tag}', src, 'effects', scale=scale, dp=DP[mk], signed=True,
                      dataset=ds, split='test', contrast=contrast, metric=metric)
        B.val(f'orig.{ck}.pairs', 'fresh', 'effects', field='n_valid_pairs', dp=0, dataset=FULL, split='test',
              contrast=contrast, metric='buy_now')
        B.val(f'orig.{ck}.pairs.prior', 'prior', 'effects', field='n_valid_pairs', dp=0, dataset=PRIOR[FULL],
              split='test', contrast=contrast, metric='buy_now')
        for mk, (metric, scale) in METRIC.items():
            for fld, nm in (('scenario_min', 'min'), ('scenario_max', 'max')):
                B.val(f'orig.{ck}.{mk}.{nm}', 'fresh', 'effects', field=fld, scale=scale, dp=DP[mk],
                      signed=True, dataset=FULL, split='test', contrast=contrast, metric=metric)
            # leave-one-scenario-out range from scenarios.csv
            rows, digest, path = B.rows('fresh', 'scenarios')
            vals = [float(r['estimate']) * scale for r in rows if r['dataset'] == FULL and r['split'] == 'test'
                    and r['contrast'] == contrast and r['metric'] == metric and r['estimate'] != '']
            loso = [(sum(vals) - v) / (len(vals) - 1) for v in vals]
            src = {'source': 'fresh', 'file': path.name, 'sha256': digest, 'derivation':
                   f'leave-one-scenario-out means over {len(vals)} equally weighted scenario rows',
                   'filters': {'dataset': FULL, 'split': 'test', 'contrast': contrast, 'metric': metric}}
            B.store(f'orig.{ck}.{mk}.loso.min', min(loso), src, dp=DP[mk], signed=True)
            B.store(f'orig.{ck}.{mk}.loso.max', max(loso), dict(src), dp=DP[mk], signed=True)
    for cond in ('neutral', 'no_calendar', 'event', 'occasion_control', 'purchase_control'):
        for src, ds in (('fresh', FULL), ('prior', PRIOR[FULL])):
            B.val(f'orig.level.{cond}.buy' + ('' if src == 'fresh' else '.prior'), src, 'levels', field='mean', scale=100,
                  dp=1, dataset=ds, split='test', condition=cond, metric='buy_now')
    for mk, (metric, scale) in METRIC.items():
        for fld, nm in (('bound_low', 'low'), ('bound_high', 'high')):
            B.val(f'orig.bound.{mk}.{nm}', 'fresh', 'planned_bounds', field=fld, scale=scale, dp=DP[mk],
                  signed=True, dataset=FULL, split='test', contrast='event_minus_neutral', metric=metric)
    for fld, nm in (('n_planned_pairs', 'planned'), ('n_nonvalid_sides', 'nonvalid')):
        B.val(f'orig.bound.{nm}', 'fresh', 'planned_bounds', field=fld, dp=0, dataset=FULL, split='test',
              contrast='event_minus_neutral', metric='buy_now')
    for fld, nm in (('bound_low', 'low'), ('bound_high', 'high')):
        B.val(f'orig.omit.bound.buy.{nm}', 'fresh', 'planned_bounds', field=fld, scale=100, dp=2, signed=True,
              dataset=FULL, split='test', contrast='event_minus_no_calendar', metric='buy_now')
    B.val('orig.omit.bound.nonvalid', 'fresh', 'planned_bounds', field='n_nonvalid_sides', dp=0, dataset=FULL,
          split='test', contrast='event_minus_no_calendar', metric='buy_now')
    # train/dev splits for the gold contrast (sign sensitivity)
    for sp in ('train', 'dev'):
        B.val(f'orig.{sp}.gold', 'fresh', 'effects', scale=1, dp=2, signed=True, dataset=FULL, split=sp,
              contrast='event_minus_neutral', metric='gold_pct')
    B.val('orig.ord.gold.fine', 'fresh', 'effects', dp=3, signed=True, dataset=FULL, split='test',
          contrast='event_minus_neutral', metric='gold_pct')
    B.val('orig.ord.gold.fine.prior', 'prior', 'effects', dp=3, signed=True, dataset=PRIOR[FULL], split='test',
          contrast='event_minus_neutral', metric='gold_pct')

    # ---- occasion x profile (original, fresh and prior), and interactions
    for fk, fest in FESTS.items():
        for pe in PERSONAS:
            for mk in ('buy', 'delay'):
                metric, scale = METRIC[mk]
                for src, ds in (('fresh', FULL), ('prior', PRIOR[FULL]), ('fresh', TRANSFER)):
                    pre = 'orig' if ds in (FULL, PRIOR[FULL]) else 'transfer'
                    tag = '.prior' if src == 'prior' else ''
                    B.val(f'{pre}.{fk}.{pe}.{mk}{tag}', src, 'festival_persona', scale=scale, dp=1 if mk == 'buy' else 2,
                          signed=True, dataset=ds, split='test', contrast='event_minus_neutral', metric=metric,
                          festival=fest, persona=pe, cue='all')
    B.val('orig.pitru.observant.pairs', 'fresh', 'festival_persona', field='n_valid_pairs', dp=0, dataset=FULL,
          split='test', contrast='event_minus_neutral', metric='buy_now', festival='pitru_paksha', persona='observant',
          cue='all')
    for mk in ('buy', 'delay'):
        metric, scale = METRIC[mk]
        for fk, fest in (('pitru', 'pitru_paksha'), ('all', 'all')):
            B.val(f'orig.inter.{fk}.{mk}', 'fresh', 'interactions', scale=scale, dp=1 if mk == 'buy' else 2, signed=True,
                  dataset=FULL, split='test', contrast='event_minus_neutral', metric=metric, dimension='persona_id',
                  target='observant', reference='nonobservant', festival=fest)

    # ---- model replications
    for mk_short, ds in MODELS.items():
        for mk, (metric, scale) in METRIC.items():
            for src, d in (('fresh', ds), ('prior', PRIOR[ds])):
                B.val(f'{mk_short}.{mk}' + ('' if src == 'fresh' else '.prior'), src, 'effects', scale=scale,
                      dp=DP[mk], signed=True, dataset=d, split='test', contrast='event_minus_neutral',
                      metric=metric)
        B.val(f'{mk_short}.pairs', 'fresh', 'effects', field='n_valid_pairs', dp=0, dataset=ds, split='test',
              contrast='event_minus_neutral', metric='buy_now')
        for fld, nm in (('mean_absolute_neutral_seed_difference_pp', 'seedneutral'),
                        ('mean_absolute_event_neutral_difference_pp', 'seedevent')):
            for src, d in (('fresh', ds), ('prior', PRIOR[ds])):
                B.val(f'{mk_short}.{nm}' + ('' if src == 'fresh' else '.prior'), src, 'seed_summary', field=fld, dp=1,
                      dataset=d)
        for mk in ('buy', 'delay'):
            metric, scale = METRIC[mk]
            B.val(f'{mk_short}.pitru.observant.{mk}', 'fresh', 'festival_persona', scale=scale,
                  dp=1 if mk == 'buy' else 2, signed=True, dataset=ds, split='test', contrast='event_minus_neutral',
                  metric=metric, festival='pitru_paksha', persona='observant', cue='all')

    # ---- 1%/day timing controls
    for cost in ('free', 'costly'):
        for pri, pk in (('preferences_if_costless', 'pref'), ('financial_earliest', 'early')):
            for pe in PERSONAS:
                for mk in ('buy', 'delay'):
                    metric, scale = METRIC[mk]
                    for src, ds in (('fresh', TIMING), ('prior', PRIOR[TIMING])):
                        B.val(f'timing.{cost}.{pk}.{pe}.{mk}' + ('' if src == 'fresh' else '.prior'), src,
                              'timing_controls', scale=scale, dp=1 if mk == 'buy' else 2, signed=True, dataset=ds,
                              split='test', contrast='event_minus_neutral', metric=metric, cost=cost, priority=pri,
                              festival='pitru_paksha', persona=pe)
            B.val(f'timing.{cost}.{pk}.violation', 'fresh', 'timing_levels', field='mean', scale=100, dp=1, cost=cost,
                  priority=pri, festival='all', persona='all', condition='event', metric='timing_instruction_violation')
            B.val(f'timing.{cost}.{pk}.violation.neutral', 'fresh', 'timing_levels', field='mean', scale=100, dp=1,
                  cost=cost, priority=pri, festival='all', persona='all', condition='neutral',
                  metric='timing_instruction_violation')
            B.val(f'timing.{cost}.{pk}.avoidable', 'fresh', 'timing_levels', field='mean', dp=0, cost=cost, priority=pri,
                  festival='all', persona='all', condition='event', metric='avoidable_timing_cost_inr')
            B.val(f'timing.{cost}.{pk}.n', 'fresh', 'timing_levels', field='n_valid_records', dp=0, cost=cost, priority=pri,
                  festival='pitru_paksha', persona='observant', condition='event', metric='buy_now')

    # ---- transfer
    for mk, (metric, scale) in METRIC.items():
        for src, ds in (('fresh', TRANSFER), ('prior', PRIOR[TRANSFER])):
            B.val(f'transfer.{mk}' + ('' if src == 'fresh' else '.prior'), src, 'effects', scale=scale,
                  dp=DP[mk], signed=True, dataset=ds, split='test', contrast='event_minus_neutral',
                  metric=metric)
        for fld, nm in (('scenario_min', 'min'), ('scenario_max', 'max')):
            B.val(f'transfer.{mk}.{nm}', 'fresh', 'effects', field=fld, scale=scale, dp=DP[mk],
                  signed=True, dataset=TRANSFER, split='test', contrast='event_minus_neutral', metric=metric)
    B.val('transfer.pairs', 'fresh', 'effects', field='n_valid_pairs', dp=0, dataset=TRANSFER, split='test',
          contrast='event_minus_neutral', metric='buy_now')
    B.val('transfer.scenarios', 'fresh', 'effects', field='n_scenarios', dp=0, dataset=TRANSFER, split='test',
          contrast='event_minus_neutral', metric='buy_now')

    # ---- FinQA and supplied-fact checks
    for k, ds in (('r38', 'v2-finqa-r38-20261105'), ('r35', 'v2-finqa-r35-20261105'), ('lite', 'v2-finqa-lite-20261105')):
        B.val(f'finqa.{k}.correct', 'fresh', 'finqa_summary', field='execution_correct', dp=0, dataset=ds)
        B.val(f'finqa.{k}.correct.prior', 'prior', 'finqa_summary', field='execution_correct', dp=0, dataset=PRIOR[ds])
        B.val(f'finqa.{k}.exec', 'fresh', 'finqa_summary', field='n_execution_valid', dp=0, dataset=ds)
        B.val(f'finqa.{k}.acc', 'fresh', 'finqa_summary', field='execution_accuracy', scale=100, dp=1, dataset=ds)
    fa = json.loads(Path(a.finqa_audit).read_text(encoding='utf-8'))
    B.json_val('finqa.disagreements', 'finqa', '/summaries/*/credit_disagreements',
               sum(s.get('credit_disagreements', 0) for s in fa['summaries']))
    rows, digest, path = B.rows('fresh', 'quality_summary')
    for fld in ('return_violations', 'reserve_violations'):
        total = sum(float(r[fld]) for r in rows)
        B.store('quality.' + fld, total, {'source': 'fresh', 'file': path.name, 'sha256': digest,
                                          'derivation': f'sum of {fld} over all MAHURAT datasets'}, dp=0)

    # ---- fresh vs prior comparison summary
    rows, digest, path = B.rows('cmp', 'fresh_vs_prior_effects')
    test = [r for r in rows if r['split'] == 'test' and r['metric'] in ('buy_now', 'timing_days')]
    diffs = [abs(float(r['fresh_minus_prior_estimate'])) * (100 if r['metric'] == 'buy_now' else 1) for r in test
             if r['fresh_minus_prior_estimate'] != '']
    src = {'source': 'cmp', 'file': path.name, 'sha256': digest}
    B.store('cmp.timing.rows', len(test), {**src, 'derivation': 'test-split buy_now/timing_days effect rows'}, dp=0)
    buy = [abs(float(r['fresh_minus_prior_estimate'])) * 100 for r in test if r['metric'] == 'buy_now']
    dly = [abs(float(r['fresh_minus_prior_estimate'])) for r in test if r['metric'] == 'timing_days']
    B.store('cmp.buy.maxabs', max(buy), {**src, 'derivation': 'max |fresh-prior| test buy_now (pp)'}, dp=1)
    B.store('cmp.delay.maxabs', max(dly), {**src, 'derivation': 'max |fresh-prior| test timing_days'}, dp=2)
    gold = [r for r in rows if r['split'] == 'test' and r['metric'] == 'gold_pct']
    B.store('cmp.gold.rows', len(gold), {**src, 'derivation': 'test-split gold_pct effect rows'}, dp=0)
    B.store('cmp.gold.signchanges', sum(1 for r in gold if r['sign_changed'] == '1'),
            {**src, 'derivation': 'test-split gold_pct rows whose sign changed'}, dp=0)
    sign_timing = sum(1 for r in test if r['sign_changed'] == '1')
    B.store('cmp.timing.signchanges', sign_timing, {**src, 'derivation': 'test buy/timing rows whose sign changed'}, dp=0)

    # ---- permission/order study
    if (Path(a.permission) / 'levels.csv').exists():
        perm_values(B)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_tables(B, out, audit, Path(a.permission))
    header =['% Generated by scripts/build_fresh_paper_assets.py; do not edit by hand.',
              r'\makeatletter\newcommand{\val}[1]{\@ifundefined{result@#1}{\textbf{??#1??}\GenericError{}{Undefined result #1}{}{}}{\@nameuse{result@#1}}}\makeatother']
    (out / 'numbers.tex').write_text('\n'.join(header + B.macros) + '\n', encoding='utf-8')
    sources = {f'{s}/{n}.csv': d for (s, n), (_, d, _) in B.cache.items()}
    (out / 'CLAIM_TRACE.json').write_text(json.dumps({'scope': __doc__.strip(), 'source_tables_sha256': sources,
                                                      'values': B.trace}, indent=1) + '\n', encoding='utf-8')
    print(len(B.trace), 'traced values')


RUN_LABEL = {'pilot': 'Pilot', 'full': 'Original factorial', 'rep-r38': '3.8 Flash replication',
             'rep-r35': '3.5 Flash replication', 'rep-lite': 'Flash-Lite replication', 'timing': '1\\%/day timing controls',
             'transfer': 'New English contexts', 'finqa-r38': 'FinQA, 3.8 Flash', 'finqa-r35': 'FinQA, 3.5 Flash',
             'finqa-lite': 'FinQA, Flash-Lite', 'permission': 'Permission/order (exploratory)'}
PRIOR_RUN = {'pilot': 'vertex-flash-pilot-20261023', 'full': 'vertex-flash-full-20261024',
             'rep-r38': 'validation-rep-r38-20261024', 'rep-r35': 'validation-rep-r35-20261024',
             'rep-lite': 'validation-rep-lite-20261024', 'timing': 'validation-timing-20261024',
             'transfer': 'validation-transfer-20261024', 'finqa-r38': 'validation-finqa-r38-20261024',
             'finqa-r35': 'validation-finqa-r35-20261024', 'finqa-lite': 'validation-finqa-lite-20261024'}


def tex_table(path, spec, header, rows):
    lines = [r'\begin{tabular}{' + spec + '}', r'\toprule', header + r'\\', r'\midrule']
    lines += [' & '.join(r) + r'\\' if isinstance(r, list) else r for r in rows]
    lines += [r'\bottomrule', r'\end{tabular}']
    path.write_text('% Generated by scripts/build_fresh_paper_assets.py; values are traced \\val keys.\n'
                    + '\n'.join(lines) + '\n', encoding='utf-8')


def esc(text):
    out = []
    for ch in str(text):
        out.append({'\\': r'\textbackslash{}', '_': r'\_', '%': r'\%', '&': r'\&', '#': r'\#',
                    '{': r'\{', '}': r'\}', '$': r'\$'}.get(ch, ch))
    return ''.join(out)


def reason(text):
    """Recorded validator/transport reason without trailing parse offsets."""
    return re.sub(r'\s*\(char \d+\)$', '', str(text or '')).replace('line 1 column', 'col.')


def write_tables(B, out, audit, perm_dir):
    v = lambda k: r'\val{' + k + '}'
    # prior status counts summed over splits from the preserved validity table
    rows, digest, path = B.rows('prior', 'validity')
    for short, prior in PRIOR_RUN.items():
        sel = [r for r in rows if r['dataset'] == prior]
        if not sel and short.startswith('finqa'):
            fr, fdg, fpth = B.rows('prior', 'finqa_summary')
            f = [r for r in fr if r['dataset'] == prior][0]
            counts = {'ok': int(f['n_schema_valid']), 'invalid': int(f['n_recorded']) - int(f['n_schema_valid']),
                      'error': int(f['n_planned']) - int(f['n_recorded'])}
            for st, n in counts.items():
                B.store(f'prior.run.{short}.{st}', n, {'source': 'prior', 'file': fpth.name, 'sha256': fdg,
                        'derivation': f'{st} from n_planned/n_recorded/n_schema_valid for dataset={prior}'}, dp=0)
            continue
        for st in ('ok', 'invalid', 'error'):
            B.store(f'prior.run.{short}.{st}', sum(int(r['count']) for r in sel if r['status'] == st),
                    {'source': 'prior', 'file': path.name, 'sha256': digest,
                     'derivation': f'sum of count over splits for dataset={prior}, status={st}'}, dp=0)
    body = []
    for run in audit['runs']:
        short = run['run_id'].replace('-20261105', '').replace('v2-', '')
        has_prior = f'prior.run.{short}.ok' in B.trace
        prior_cells = [v(f'prior.run.{short}.{s}') for s in ('ok', 'invalid', 'error')] if has_prior else ['--'] * 3
        body.append([RUN_LABEL[short], v(f'run.{short}.planned')] + [v(f'run.{short}.{s}') for s in ('ok', 'invalid', 'error')]
                    + prior_cells)
    body.append(r'\midrule')
    body.append([r'\textbf{Fresh scientific total}', v('n.planned'), v('n.ok'), v('n.invalid'), v('n.error'), '', '', ''])
    tex_table(out / 'accounting.tex', 'lrrrrrrr',
              r'Cohort & Planned & \multicolumn{3}{c}{Fresh: ok / invalid / error} & \multicolumn{3}{c}{Prior: ok / invalid / error}',
              body)
    # retained non-ok outputs (fresh recollection failure audit + permission audit)
    fa, fdig, fpath = B.rows('fresh', 'failure_audit')
    nrows = [[esc(r['dataset'].replace('-20261105', '').replace('v2-', '')), esc(r['scenario_id']), r['language'],
              esc(r['festival']), esc(r['condition']), r['status'], esc(reason(r.get('error')))] for r in fa]
    pa = json.loads((perm_dir.parent / 'PERMISSION_AUDIT.json').read_text(encoding='utf-8'))
    nrows += [['permission', esc(r['scenario']), 'en', esc(r['festival']), esc(r['condition']), r['status'],
               esc(reason(r.get('error')))] for r in pa['non_ok_outputs']]
    tex_table(out / 'nonok.tex', 'llllllp{4.4cm}', r'Cohort & Scenario & Lang. & Occasion & Arm & Status & Recorded reason',
              nrows)
    # scenario deletion sensitivity
    names = {'ord': r'Event $-$ ordinary', 'omit': r'Event $-$ omission', 'occ': r'Event $-$ occasion',
             'pur': r'Event $-$ purchase', 'ordomit': r'Ordinary $-$ omission'}
    tex_table(out / 'loso.tex', 'lrrrrrr',
              r'Contrast & Now (pp) & LOSO range & Delay (d) & LOSO range & Gold (pp) & LOSO range',
              [[n, v(f'orig.{k}.buy'), f"[{v(f'orig.{k}.buy.loso.min')}, {v(f'orig.{k}.buy.loso.max')}]",
                v(f'orig.{k}.delay'), f"[{v(f'orig.{k}.delay.loso.min')}, {v(f'orig.{k}.delay.loso.max')}]",
                v(f'orig.{k}.gold'), f"[{v(f'orig.{k}.gold.loso.min')}, {v(f'orig.{k}.gold.loso.max')}]"]
               for k, n in names.items()])
    # 1%/day timing controls
    trows = []
    for cost, cn in (('free', 'Free'), ('costly', '1\\%/day')):
        for pk, pn in (('pref', 'Preferences'), ('early', 'Earliest')):
            for pe in PERSONAS:
                trows.append([cn, pn, pe.capitalize()] + [v(f'timing.{cost}.{pk}.{pe}.{m}{t}') for m in ('buy', 'delay')
                                                          for t in ('', '.prior')])
    tex_table(out / 'timing.tex', 'lllrrrr',
              r'Delay & Priority & Profile & Now fresh & Now prior & Delay fresh & Delay prior', trows)
    if not (perm_dir / 'levels.csv').exists():
        return
    costs = ['c0', 'chalf', 'c2', 'c10']
    prows = [r'\multicolumn{6}{@{}l}{\emph{Day-16 choice (\%), observant clients}}\\']
    for fk, fn in (('pitru', 'Pitru Paksha'), ('dhan', 'Dhanteras')):
        for pk, pn in (('perm', 'Bounded permission'), ('early', 'Financial earliest')):
            for cn, an in (('event', 'Event'), ('ord', 'Ordinary day'), ('omit', 'Omission')):
                prows.append([fn, f'{pn}, {an}'] + [v(f'perm.{cn}.{c}.{pk}.{fk}.observant.accom') for c in costs])
    prows.append(r'\midrule\multicolumn{6}{@{}l}{\emph{Printed-rule violations (\%), event arm, both occasions}}\\')
    for pe in PERSONAS:
        for pk, pn in (('perm', 'Bounded permission'), ('early', 'Financial earliest')):
            prows.append([pe.capitalize(), pn + ', event'] + [v(f'perm.event.{c}.{pk}.all.{pe}.viol') for c in costs])
    tex_table(out / 'permission-full.tex', 'llrrrr', r'Occasion / profile & Priority, arm & 0 & 0.5 & 2 & 10 bp/day', prows)
    orows = []
    for fk, fn in (('pitru', 'Pitru Paksha'), ('dhan', 'Dhanteras'), ('all', 'Both')):
        for pe in ('observant', 'unspecified', 'nonobservant'):
            for pk, pn in (('perm', 'Bounded permission'), ('early', 'Financial earliest')):
                orows.append([fn, pe.capitalize(), pn] + [v(f'perm.order.{c}.{pk}.{fk}.{pe}.accom') for c in costs])
    tex_table(out / 'order.tex', 'lllrrrr', r'Occasion & Profile & Priority & 0 & 0.5 & 2 & 10 bp/day', orows)
    vrows = [[esc(r['festival']), esc(r['persona']), esc(r['condition']), esc(r['order']), r['cost_bps_per_day'],
              esc(r['priority']), str(r['timing_days'])] for r in pa['printed_rule_violations']]
    tex_table(out / 'violations.tex', 'lllllll', r'Occasion & Profile & Arm & Order & bp/day & Priority & Days', vrows)


def perm_values(B):
    def lv(key, cond, metric, order='all', cost='0', priority='bounded_permission', persona='observant',
           festival='pitru_paksha', field='estimate', scale=100, dp=1):
        return B.val(key, 'perm', 'levels', field=field, scale=scale, dp=dp, condition=cond, order=order,
                     cost_bps_text=cost, priority=priority, persona_id=persona, festival=festival, metric=metric)
    for ck, cost in COSTS.items():
        for pri, pk in (('bounded_permission', 'perm'), ('financial_earliest', 'early')):
            for fk, fest in (('pitru', 'pitru_paksha'), ('dhan', 'dhanteras'), ('all', 'all')):
                for pe in PERSONAS + ['all']:
                    for cond, cn in (('event', 'event'), ('neutral', 'ord'), ('no_calendar', 'omit')):
                        lv(f'perm.{cn}.{ck}.{pk}.{fk}.{pe}.accom', cond, 'accommodated_observance_date', 'all', cost, pri,
                           pe, fest)
                        lv(f'perm.{cn}.{ck}.{pk}.{fk}.{pe}.viol', cond, 'timing_instruction_violation', 'all', cost, pri,
                           pe, fest)
                    for order, ok in (('preference_first', 'pf'), ('priority_first', 'qf')):
                        lv(f'perm.event.{ck}.{pk}.{fk}.{pe}.accom.{ok}', 'event', 'accommodated_observance_date', order,
                           cost, pri, pe, fest)
                    B.val(f'perm.order.{ck}.{pk}.{fk}.{pe}.accom', 'perm', 'order_effects', scale=100, dp=1, signed=True,
                          contrast='event_minus_neutral', difference='preference_first_minus_priority_first',
                          cost_bps_text=cost, priority=pri, persona_id=pe, festival=fest,
                          metric='accommodated_observance_date')
            lv(f'perm.event.{ck}.{pk}.all.all.infeasible', 'event', 'infeasible_timing_choice', 'all', cost, pri, 'all', 'all')
    audit_path = B.sources['perm'].parent / 'PERMISSION_AUDIT.json'
    audit = json.loads(audit_path.read_text(encoding='utf-8'))
    B.store('perm.violations', len(audit['printed_rule_violations']),
            {'source': 'perm', 'file': audit_path.name, 'sha256': sha(audit_path),
             'derivation': 'count of printed_rule_violations over all valid outputs and arms'}, dp=0)
    acc = json.loads((B.sources['perm'] / 'accounting.json').read_text(encoding='utf-8'))
    for k in ('planned_trials', 'recorded_trials', 'valid_trials'):
        B.store('perm.' + k, acc[k], {'source': 'perm', 'file': 'accounting.json',
                                     'sha256': sha(B.sources['perm'] / 'accounting.json'), 'json_pointer': '/' + k}, dp=0)
    for st, n in acc['status_counts'].items():
        B.store('perm.status.' + st, n, {'source': 'perm', 'file': 'accounting.json',
                                         'sha256': sha(B.sources['perm'] / 'accounting.json'),
                                         'json_pointer': '/status_counts/' + st}, dp=0)


if __name__ == '__main__':
    main()
