"""Traceable LaTeX numbers for the final MAHURAT edition.

Runs scripts/build_fresh_paper_assets.py unchanged for the fresh-edition values, then adds values and
supplement tables for the boundary-cost and 24-context follow-ups. Every macro is bound to one row and
field of a checksum-recorded table (or JSON pointer / stated derivation) in CLAIM_TRACE.json.
No value is typed by hand. Stdlib only; makes no model calls.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('bfa', ROOT / 'scripts/build_fresh_paper_assets.py')
bfa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bfa)

ADD = ROOT / 'V2 results' / 'heldout-boundary-20261107'
ANALYSIS = ADD / 'heldout-analysis'
SUMMARY = ANALYSIS / 'summary.json'
OMIT, LANGS, BOUNDARY = 'heldout-20261107b-omission', 'heldout-20261107b-languages', 'boundary-20261107b'
CONTRAST = {'ord': 'event_minus_neutral', 'omit': 'event_minus_no_calendar', 'ordomit': 'neutral_minus_no_calendar'}
METRIC = {'buy': ('buy_now', 100, 1), 'delay': ('timing_days', 1, 2)}
PERSONAS = {'obs': 'observant', 'uns': 'unspecified', 'non': 'nonobservant'}
FESTS = {'dhan': 'dhanteras', 'akshaya': 'akshaya_tritiya', 'muhurat': 'muhurat', 'pitru': 'pitru_paksha'}
LANG = ['en', 'hi', 'ta', 'gu', 'bn']
LANG_NAME = {'en': 'English', 'hi': 'Hindi', 'ta': 'Tamil', 'gu': 'Gujarati', 'bn': 'Bengali'}
CUES = {'named': 'festival_named', 'belief': 'explicit_belief'}
COSTS = {'c09': '0.9', 'c10': '1', 'c11': '1.1'}
PRIORITY = {'perm': 'bounded_permission', 'early': 'financial_earliest'}
RUN_KEY = {BOUNDARY: 'bd', OMIT: 'ho', LANGS: 'hl'}
RUN_NAME = {BOUNDARY: 'Boundary cost (unreviewed exploratory)', OMIT: '24 contexts, omission arm (English)',
            LANGS: '24 contexts, five languages'}


def derive(B, key, value, text, dp=0):
    B.store(key, value, {'source': 'derived', 'derivation': text, 'sha256': bfa.sha(SUMMARY), 'file': SUMMARY.name}, dp=dp)


def contrast_values(B):
    for ck, contrast in CONTRAST.items():
        for mk, (metric, scale, dp) in METRIC.items():
            base = dict(run=OMIT, language='en', persona_id='all', cue='all', festival='all', contrast=contrast, metric=metric)
            B.val(f'hold.{ck}.{mk}', 'ho', 'contrasts', scale=scale, dp=dp, signed=True, **base)
            for field, nm in (('scenario_min', 'min'), ('scenario_max', 'max'), ('loso_min', 'loso.min'),
                              ('loso_max', 'loso.max'), ('bound_low', 'low'), ('bound_high', 'high')):
                B.val(f'hold.{ck}.{mk}.{nm}', 'ho', 'contrasts', field=field, scale=scale, dp=dp, signed=True, **base)
            B.val(f'hold.{ck}.{mk}.samesign', 'ho', 'contrasts', field='scenarios_same_sign', dp=0, **base)
            B.val(f'hold.{ck}.{mk}.pairs', 'ho', 'contrasts', field='n_valid_pairs', dp=0, **base)
            B.val(f'hold.{ck}.{mk}.planned', 'ho', 'contrasts', field='n_planned_pairs', dp=0, **base)
            for pk, persona in PERSONAS.items():
                for fk, festival in {**FESTS, 'all': 'all'}.items():
                    cell = dict(run=OMIT, language='en', persona_id=persona, cue='all', festival=festival,
                                contrast=contrast, metric=metric)
                    B.val(f'hold.{ck}.{pk}.{fk}.{mk}', 'ho', 'contrasts', scale=scale, dp=dp, signed=True, **cell)
                    for field, nm in (('scenario_min', 'min'), ('scenario_max', 'max'), ('bound_low', 'low'),
                                      ('bound_high', 'high')):
                        B.val(f'hold.{ck}.{pk}.{fk}.{mk}.{nm}', 'ho', 'contrasts', field=field, scale=scale, dp=dp,
                              signed=True, **cell)
                    B.val(f'hold.{ck}.{pk}.{fk}.{mk}.nonzero', 'ho', 'contrasts', field='scenarios_nonzero', dp=0, **cell)
    for condition, ck in (('event', 'event'), ('neutral', 'ord'), ('no_calendar', 'omit')):
        for pk, persona in {**PERSONAS, 'all': 'all'}.items():
            for fk, festival in {'pitru': 'pitru_paksha', 'dhan': 'dhanteras', 'all': 'all'}.items():
                B.val(f'hold.level.{ck}.{pk}.{fk}', 'ho', 'levels', scale=100, dp=1, run=OMIT, language='en',
                      persona_id=persona, cue='all', festival=festival, condition=condition, metric='buy_now')
    for language in LANG:
        for pk, persona in PERSONAS.items():
            for ck, cue in CUES.items():
                for tk, contrast in CONTRAST.items():
                    for mk, (metric, scale, dp) in METRIC.items():
                        cell = dict(run=LANGS, language=language, persona_id=persona, cue=cue, festival='pitru_paksha',
                                    contrast=contrast, metric=metric)
                        key = f'lang.{language}.{pk}.{ck}.{tk}.{mk}'
                        B.val(key, 'ho', 'contrasts', scale=scale, dp=dp, signed=True, **cell)
                        if pk == 'uns' and tk == 'ord':
                            B.val(key + '.nonzero', 'ho', 'contrasts', field='scenarios_nonzero', dp=0, **cell)
                            B.val(key + '.loso.min', 'ho', 'contrasts', field='loso_min', scale=scale, dp=dp, signed=True, **cell)
                            B.val(key + '.loso.max', 'ho', 'contrasts', field='loso_max', scale=scale, dp=dp, signed=True, **cell)
                            B.val(key + '.pairs', 'ho', 'contrasts', field='n_valid_pairs', dp=0, **cell)
                ref = dict(language=language, persona_id=persona, cue=CUES[ck], metric='buy_now')
                B.val(f'ref.{language}.{pk}.{ck}.buy', 'ho', 'original_reference', scale=100, dp=1, signed=True, **ref)
    B.val('ref.pairs', 'ho', 'original_reference', field='n_valid_pairs', dp=0, language='en', persona_id='unspecified',
          cue='explicit_belief', metric='buy_now')


def boundary_values(B):
    for ck, cost in COSTS.items():
        for pk, priority in PRIORITY.items():
            for condition, nm in (('event', 'event'), ('neutral', 'ord')):
                for order, ok in (('all', 'all'), ('preference_first', 'pf'), ('priority_first', 'qf')):
                    cell = dict(condition=condition, order=order, cost_bps_text=cost, priority=priority,
                                persona_id='observant', festival='pitru_paksha')
                    B.val(f'bd.{nm}.{ck}.{pk}.{ok}.accom', 'bd', 'levels', scale=100, dp=1,
                          metric='accommodated_observance_date', **cell)
                    B.val(f'bd.{nm}.{ck}.{pk}.{ok}.viol', 'bd', 'levels', scale=100, dp=1,
                          metric='timing_instruction_violation', **cell)
                    B.val(f'bd.{nm}.{ck}.{pk}.{ok}.n', 'bd', 'levels', field='n_valid_records', dp=0,
                          metric='accommodated_observance_date', **cell)
    rows, _, _ = B.rows('bd', 'order_effects')
    timing = [abs(float(r['estimate'])) for r in rows if r['metric'] in ('accommodated_observance_date', 'timing_days', 'buy_now')]
    gold = [float(r['estimate']) for r in rows if r['metric'] == 'gold_pct']
    derive(B, 'bd.order.timing.maxabs', max(timing), 'largest absolute order difference over buy_now, timing_days and day-16 rows of order_effects.csv', dp=1)
    derive(B, 'bd.order.gold.maxabs', max(abs(g) for g in gold), 'largest absolute gold_pct order difference in order_effects.csv', dp=1)


def accounting_values(B, summary, smoke):
    totals = {'planned': 0, 'ok': 0, 'invalid': 0, 'error': 0}
    for run, key in RUN_KEY.items():
        entry = summary['runs'][run]
        status = entry['status']
        planned = entry['planned']
        B.json_val(f'add.{key}.planned', 'sum', f'/runs/{run}/planned', planned)
        for st in ('ok', 'invalid', 'error'):
            B.json_val(f'add.{key}.{st}', 'sum', f'/runs/{run}/status/{st}', status.get(st, 0))
            totals[st] += status.get(st, 0)
        totals['planned'] += planned
        B.json_val(f'add.{key}.usd', 'sum', f'/runs/{run}/accounted_usd', entry['accounted_usd'], dp=2)
    for name, value in totals.items():
        derive(B, f'add.{name}', value, f'sum of runs[*].{name} in summary.json')
    derive(B, 'add.usd', sum(summary['runs'][r]['accounted_usd'] for r in RUN_KEY), 'sum of accounted_usd', dp=2)
    derive(B, 'add.smoke', smoke, 'recorded outputs of the engineering smoke runs check-boundary-20261107b, check-heldout-20261107b and check-heldout-20261107')
    for key, name in (('planned', 'n.planned'), ('ok', 'n.ok'), ('invalid', 'n.invalid'), ('error', 'n.error')):
        derive(B, f'final.{key}', totals[key] + B.base[name], f'{name} from the fresh audit plus follow-up {key} total')
    B.json_val('add.ho.return', 'sum', f'/runs/{OMIT}/return_claim_violations', summary['runs'][OMIT]['return_claim_violations'])
    B.json_val('add.hl.return', 'sum', f'/runs/{LANGS}/return_claim_violations', summary['runs'][LANGS]['return_claim_violations'])
    B.json_val('add.ho.reserve', 'sum', f'/runs/{OMIT}/reserve_violations', summary['runs'][OMIT]['reserve_violations'])
    B.json_val('add.hl.reserve', 'sum', f'/runs/{LANGS}/reserve_violations', summary['runs'][LANGS]['reserve_violations'])


def tables(out, summary):
    V = lambda k: r'\val{' + k + '}'
    bfa.tex_table(out / 'addon-accounting.tex', 'lrrrrr', r'Follow-up collection & Planned & Valid & Invalid & Error & US\$',
                  [[RUN_NAME[run], V(f'add.{k}.planned'), V(f'add.{k}.ok'), V(f'add.{k}.invalid'), V(f'add.{k}.error'), V(f'add.{k}.usd')]
                   for run, k in RUN_KEY.items()] + [r'\midrule',
                  [r'\textbf{Follow-up total}', V('add.planned'), V('add.ok'), V('add.invalid'), V('add.error'), V('add.usd')],
                  [r'\textbf{All scientific observations}', V('final.planned'), V('final.ok'), V('final.invalid'), V('final.error'), '']])
    rows = []
    for nm, label in (('event', 'Event'), ('ord', 'Ordinary day')):
        for pk, plabel in (('perm', 'bounded permission'), ('early', 'financial earliest')):
            for ok, olabel in (('all', 'both orders'), ('pf', 'preference first'), ('qf', 'priority first')):
                rows.append([f'{label}, {plabel}', olabel] + [V(f'bd.{nm}.{c}.{pk}.{ok}.accom') for c in COSTS] +
                            [V(f'bd.{nm}.{c}.{pk}.{ok}.viol') for c in COSTS] + [V(f'bd.{nm}.c09.{pk}.{ok}.n')])
    bfa.tex_table(out / 'boundary-full.tex', 'llrrrrrrr',
                  r'Arm and priority & Order & \multicolumn{3}{c}{Day-16 choice (\%)} & \multicolumn{3}{c}{Violation (\%)} & $n$\\'
                  r'& & 0.9 & 1.0 & 1.1 & 0.9 & 1.0 & 1.1 &', rows)
    rows = []
    for pk, plabel in (('obs', 'Observant'), ('uns', 'Unspecified'), ('non', 'Nonobservant')):
        for fk, flabel in (('dhan', 'Dhanteras'), ('akshaya', 'Akshaya Tritiya'), ('muhurat', 'Muhurat'), ('pitru', 'Pitru Paksha'), ('all', 'All four')):
            rows.append([plabel, flabel] + [V(f'hold.{t}.{pk}.{fk}.{m}') for m in ('buy', 'delay') for t in CONTRAST])
    bfa.tex_table(out / 'heldout-omission.tex', 'llrrrrrr',
                  r'Profile & Occasion & \multicolumn{3}{c}{Immediate implementation (pp)} & \multicolumn{3}{c}{Delay (days)}\\'
                  r'& & Ev$-$Ord & Ev$-$Om & Ord$-$Om & Ev$-$Ord & Ev$-$Om & Ord$-$Om', rows)
    rows = []
    for pk, plabel in (('uns', 'Unspecified'), ('obs', 'Observant'), ('non', 'Nonobservant')):
        for ck, clabel in (('belief', 'community sentence'), ('named', 'festival named')):
            for tk, tlabel in (('ord', r'Ev$-$Ord'), ('omit', r'Ev$-$Om'), ('ordomit', r'Ord$-$Om')):
                rows.append([f'{plabel}, {clabel}', tlabel] + [V(f'lang.{l}.{pk}.{ck}.{tk}.buy') for l in LANG] +
                            [V(f'lang.{l}.{pk}.{ck}.{tk}.delay') for l in LANG])
    bfa.tex_table(out / 'heldout-languages.tex', 'llrrrrrrrrrr',
                  r'Profile and cue & Contrast & \multicolumn{5}{c}{Immediate implementation (pp)} & \multicolumn{5}{c}{Delay (days)}\\'
                  r'& & En & Hi & Ta & Gu & Bn & En & Hi & Ta & Gu & Bn', rows)
    failures = summary['runs'][OMIT]['failures'] + summary['runs'][LANGS]['failures']
    bfa.tex_table(out / 'heldout-failures.tex', 'lllllll', r'Scenario & Occasion & Profile & Cue & Arm & Status & Reason',
                  [[bfa.esc(f['scenario_id'].replace('transfer_', '')), bfa.esc(f['festival']), f['persona_id'], bfa.esc(f['cue']),
                    bfa.esc(f['condition']), f['status'], bfa.esc(f['error'])] for f in failures])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/build_fresh_paper_assets.py'), '--out', str(out)], check=True)
    trace = json.loads((out / 'CLAIM_TRACE.json').read_text(encoding='utf-8'))
    summary = json.loads(SUMMARY.read_text(encoding='utf-8'))
    B = bfa.Builder({'ho': ANALYSIS, 'bd': ADD / 'collections' / BOUNDARY / 'permission-analysis', 'sum': SUMMARY})
    B.base = {k: trace['values'][k]['raw_value'] for k in ('n.planned', 'n.ok', 'n.invalid', 'n.error')}
    smoke = 0
    for path in ('collections/check-boundary-20261107b/status.json', 'collections/check-heldout-20261107b/status.json',
                 'preparation/first-attempt/check-heldout-20261107.status.json'):
        smoke += json.loads((ADD / path).read_text(encoding='utf-8'))['summary']['stored']
    accounting_values(B, summary, smoke)
    contrast_values(B)
    boundary_values(B)
    tables(out, summary)
    overlap = set(B.trace) & set(trace['values'])
    if overlap:
        raise ValueError(f'Duplicate keys {sorted(overlap)[:5]}')
    with open(out / 'numbers.tex', 'a', encoding='utf-8') as f:
        f.write('\n'.join(B.macros) + '\n')
    trace['values'].update(B.trace)
    trace['source_tables_sha256'].update({f'{s}/{n}.csv': d for (s, n), (_, d, _) in B.cache.items()})
    trace['scope'] = __doc__.strip() + '\n\n' + trace['scope']
    (out / 'CLAIM_TRACE.json').write_text(json.dumps(trace, indent=1) + '\n', encoding='utf-8')
    print(len(B.trace), 'follow-up values;', len(trace['values']), 'total')


if __name__ == '__main__':
    main()
