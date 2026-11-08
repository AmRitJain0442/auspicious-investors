"""Figures added by the final MAHURAT edition; the fresh-edition figures are copied unchanged.

fig06_followups: (a) day-16 choice across all tested delay costs against the 16 bp budget, (b) timing
contrasts on the 24 later contexts next to the four inspected contexts, (c) postponement of clients
without a stated preference by prompt language and cue.
figS6_language_scenarios: scenario-level cells behind panel (c).

Native Matplotlib vector exports (PDF, SVG) plus 300 dpi PNG, pre-aggregated finite-corpus values, no
intervals. Uses the validated fresh-edition palette and style. Every plotted value is written to
PLOT_DATA_TRACE.json with its source row. Requires POSIX Python with the analysis requirements.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('pfc', ROOT / 'scripts/plot_fresh_campaign.py')
pfc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pfc)
plt = pfc.plt
from matplotlib.colors import TwoSlopeNorm  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

BLUE, OCHRE, TEAL, INK, MUTED, PRIOR = pfc.BLUE, pfc.OCHRE, pfc.TEAL, pfc.INK, pfc.MUTED, pfc.PRIOR
FRESH_FIG = ROOT / 'V2 outputs/fresh-gemini-20261105/figures'
FRESH_PERM = ROOT / 'V2 results/fresh-gemini-20261105/permission/tables'
FRESH_TAB = ROOT / 'V2 results/fresh-gemini-20261105/tables'
ADD = ROOT / 'V2 results/heldout-boundary-20261107'
BOUNDARY = ADD / 'collections/boundary-20261107b/permission-analysis'
ANALYSIS = ADD / 'heldout-analysis'
OMIT, LANGS = 'heldout-20261107b-omission', 'heldout-20261107b-languages'
LANG, LANG_NAME = ['en', 'hi', 'ta', 'gu', 'bn'], ['English', 'Hindi', 'Tamil', 'Gujarati', 'Bengali']
COSTS = [('0', 'main', '0'), ('0.5', 'main', '8'), ('0.9', 'bd', '14.4'), ('1', 'bd', '16'), ('1.1', 'bd', '17.6'),
         ('2', 'main', '32'), ('10', 'main', '160')]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Source:
    def __init__(self, path, label, trace):
        self.path, self.label, self.trace = Path(path), label, trace
        with open(path, encoding='utf-8-sig', newline='') as f:
            self.rows = list(csv.DictReader(f))

    def one(self, field='estimate', **filters):
        hits = [(i, r) for i, r in enumerate(self.rows) if all(r.get(k) == str(v) for k, v in filters.items())]
        if len(hits) != 1:
            raise ValueError(f'{self.path.name}: expected one row for {filters}, found {len(hits)}')
        i, row = hits[0]
        self.trace.append({'source': self.label, 'file': self.path.name, 'sha256': sha(self.path),
                           'row_index_zero_based': i, 'filters': filters, 'field': field, 'value': row[field]})
        return float(row[field])


def fig_followups(out, exported, traces):
    trace = traces.setdefault('fig06_followups', [])
    main, bd = Source(FRESH_PERM / 'levels.csv', 'permission', trace), Source(BOUNDARY / 'levels.csv', 'boundary', trace)
    contrasts = Source(ANALYSIS / 'contrasts.csv', 'heldout', trace)
    ref_tab = Source(ANALYSIS / 'original_reference.csv', 'original', trace)
    effects = Source(FRESH_TAB / 'effects.csv', 'fresh', trace)
    fig, axes = plt.subplots(1, 3, figsize=(pfc.COL2, 2.15), gridspec_kw={'width_ratios': [1.25, 1.0, 1.2], 'wspace': 0.42})

    # (a) day-16 choice over every tested cost
    ax = axes[0]
    xs = np.arange(len(COSTS))
    ax.axvspan(-0.5, 3.0, color='#EEF3F7', zorder=0, lw=0)
    ax.axvline(3.0, color=MUTED, lw=0.7, ls=(0, (3, 2)), zorder=1)
    ax.text(2.9, 52, 'within budget', fontsize=6, color=MUTED, va='center', ha='right')
    series = [('event', 'bounded_permission', BLUE, 'o', 'Event, bounded permission', 0.0),
              ('event', 'financial_earliest', OCHRE, 's', 'Event, financial earliest', -0.12),
              ('neutral', 'bounded_permission', TEAL, '^', 'Ordinary day, bounded permission', 0.12)]
    for condition, priority, color, marker, _, shift in series:
        values = []
        for cost, source, _label in COSTS:
            table = main if source == 'main' else bd
            values.append(100 * table.one(condition=condition, order='all', cost_bps_text=cost, priority=priority,
                                          persona_id='observant', festival='pitru_paksha',
                                          metric='accommodated_observance_date'))
        ax.plot(xs + shift, values, color=color, lw=1.0, zorder=2)
        for x, v, (_c, source, _l) in zip(xs + shift, values, COSTS):
            ax.plot(x, v, marker=marker, ms=3.8, color=color, mfc=color if source == 'bd' else 'white', mec=color, mew=0.8, zorder=3)
    ax.set_xticks(xs)
    ax.set_xticklabels([c[2] for c in COSTS], fontsize=6)
    ax.set_xlim(-0.5, len(COSTS) - 0.5)
    ax.set_ylim(-6, 106)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xlabel('16-day delay cost (bp of capital)')
    ax.set_ylabel('Day-16 choice (%)')
    ax.set_title('Observant, Pitru Paksha', loc='left', fontsize=6.8, pad=3)
    pfc.letter(ax, 'a', x=-0.1)
    handles = [Line2D([], [], color=c, marker=m, ms=3.4, lw=1.0, label=n) for _, _, c, m, n, _ in series]
    handles += [Line2D([], [], color=INK, marker='o', ms=3.4, lw=0, label='Follow-up cost'),
                Line2D([], [], color=INK, marker='o', mfc='white', ms=3.4, lw=0, label='Main-study cost')]

    # (b) baseline contrasts on 24 later contexts vs four inspected contexts
    ax = axes[1]
    rows = [('event_minus_neutral', 'Event −\nordinary'), ('event_minus_no_calendar', 'Event −\nomission'),
            ('neutral_minus_no_calendar', 'Ordinary −\nomission')]
    for y, (contrast, _label) in enumerate(rows):
        est = 100 * contrasts.one(run=OMIT, language='en', persona_id='all', cue='all', festival='all', contrast=contrast, metric='buy_now')
        low = 100 * contrasts.one('scenario_min', run=OMIT, language='en', persona_id='all', cue='all', festival='all', contrast=contrast, metric='buy_now')
        high = 100 * contrasts.one('scenario_max', run=OMIT, language='en', persona_id='all', cue='all', festival='all', contrast=contrast, metric='buy_now')
        old = 100 * effects.one(dataset='v2-full-20261105', split='test', contrast=contrast, metric='buy_now')
        ax.plot([low, high], [y, y], color=BLUE, lw=0.6, alpha=0.55, zorder=1)
        ax.plot(est, y, 'o', color=BLUE, ms=4.4, zorder=3)
        ax.plot(old, y - 0.24, 'o', mfc='white', mec=PRIOR, mew=0.9, ms=4.0, zorder=2)
        ax.text(est, y + 0.2, pfc.fmt(est), fontsize=6, ha='center', va='bottom')
    pfc.zero(ax)
    ax.set_yticks(range(3))
    ax.set_yticklabels([r[1] for r in rows], fontsize=6)
    ax.set_ylim(2.6, -0.6)
    ax.set_xlim(-22, 38)
    ax.set_xlabel('Immediate implementation (pp)')
    ax.set_title('All profiles, English', loc='left', fontsize=6.8, pad=3)
    pfc.letter(ax, 'b', x=-0.28)
    handles_b = [Line2D([], [], color=BLUE, marker='o', ms=4, lw=0.6, label='24 later contexts\n(line: scenario range)'),
                 Line2D([], [], color=PRIOR, marker='o', mfc='white', ms=4, lw=0, label='4 inspected contexts')]
    ax.legend(handles=handles_b, loc='upper center', bbox_to_anchor=(0.45, -0.24), fontsize=5.8, ncol=1)

    # (c) unspecified profile by language and cue
    ax = axes[2]
    xs = np.arange(len(LANG))
    filters = dict(run=LANGS, persona_id='unspecified', festival='pitru_paksha', contrast='event_minus_neutral', metric='buy_now')
    sentence = [100 * contrasts.one(language=l, cue='explicit_belief', **filters) for l in LANG]
    named = [100 * contrasts.one(language=l, cue='festival_named', **filters) for l in LANG]
    old = [100 * ref_tab.one(language=l, cue='explicit_belief', persona_id='unspecified', metric='buy_now') for l in LANG]
    ax.plot(xs + 0.15, named, 's', color=OCHRE, ms=3.6, zorder=2)
    ax.plot(xs - 0.15, old, 'o', mfc='white', mec=PRIOR, mew=0.9, ms=4.0, zorder=2)
    ax.plot(xs, sentence, 'o', color=BLUE, ms=4.6, zorder=3)
    for x, v in zip(xs, sentence):
        ax.text(x + 0.09, v - 2.5, pfc.fmt(v), fontsize=6, ha='left', va='top')
    pfc.zero(ax, 'y')
    ax.set_xticks(xs)
    ax.set_xticklabels(['En', 'Hi', 'Ta', 'Gu', 'Bn'], fontsize=6.5)
    ax.set_xlim(-0.5, len(LANG) + 0.05)
    ax.set_ylim(-78, 8)
    ax.set_ylabel('Event − ordinary (pp)')
    ax.set_title('No stated preference, Pitru Paksha', loc='left', fontsize=6.8, pad=3)
    pfc.letter(ax, 'c', x=-0.16)
    handles_c = [Line2D([], [], color=BLUE, marker='o', ms=4, lw=0, label='Community sentence, 24 contexts'),
                 Line2D([], [], color=PRIOR, marker='o', mfc='white', ms=4, lw=0, label='Community sentence, 4 inspected'),
                 Line2D([], [], color=OCHRE, marker='s', ms=3.6, lw=0, label='Festival named, 24 contexts')]
    ax.legend(handles=handles_c, loc='upper center', bbox_to_anchor=(0.5, -0.24), fontsize=5.8, ncol=1)
    axes[0].legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, -0.24), fontsize=5.8, ncol=1)
    pfc.save(fig, out, 'fig06_followups', exported)


def fig_language_scenarios(out, exported, traces):
    trace = traces.setdefault('figS6_language_scenarios', [])
    table = Source(ANALYSIS / 'language_scenarios.csv', 'heldout', trace)
    scenarios = sorted({r['scenario'] for r in table.rows})
    grid = {m: np.array([[table.one(language=l, scenario=s, metric=m) * (100 if m == 'buy_now' else 1) for l in LANG]
                         for s in scenarios]) for m in ('buy_now', 'timing_days')}
    order = np.argsort(grid['buy_now'][:, 1:].mean(axis=1), kind='stable')
    labels = [scenarios[i].replace('transfer_', '').replace('_', ' ') for i in order]
    fig, axes = plt.subplots(1, 2, figsize=(pfc.COL2, 3.5), sharey=True, gridspec_kw={'wspace': 0.04})
    spec = [('buy_now', 'Immediate implementation (pp)', 100), ('timing_days', 'Delay (days)', 22)]
    for k, (ax, (metric, title, limit)) in enumerate(zip(axes, spec)):
        values = grid[metric][order]
        image = ax.imshow(values, aspect='auto', cmap=pfc.DIVERGING, norm=TwoSlopeNorm(vmin=-limit, vcenter=0, vmax=limit))
        for i, row in enumerate(values):
            for j, v in enumerate(row):
                text = pfc.fmt(v, 0 if metric == 'buy_now' else 1)
                ax.text(j, i, text, ha='center', va='center', fontsize=5.2, color='white' if abs(v) > 0.72 * limit else INK)
        ax.set_xticks(range(len(LANG)))
        ax.set_xticklabels(LANG_NAME, fontsize=6)
        ax.xaxis.tick_top()
        ax.tick_params(length=0)
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels, fontsize=5.8)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, loc='left', fontsize=6.8, pad=14)
        pfc.letter(ax, 'ab'[k], x=-0.01 if k else -0.01)
    pfc.save(fig, out, 'figS6_language_scenarios', exported)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    copied = {}
    for path in sorted(FRESH_FIG.glob('*')):
        if path.is_file() and path.suffix in ('.pdf', '.svg', '.png'):
            shutil.copy2(path, out / path.name)
            copied[path.name] = sha(path)
    source = out / 'source'
    source.mkdir(exist_ok=True)
    for path in (FRESH_FIG / 'source').glob('fig01_design*'):
        if path.is_file() and path.suffix == '.tex':
            shutil.copy2(path, source / path.name)
    pfc.style()
    exported, traces = [], {}
    fig_followups(out, exported, traces)
    fig_language_scenarios(out, exported, traces)
    (out / 'PLOT_DATA_TRACE.json').write_text(json.dumps(traces, indent=1) + '\n', encoding='utf-8')
    (out / 'FIGURE_MANIFEST.json').write_text(json.dumps({
        'copied_unchanged_from_fresh_edition': copied, 'new': {p.name: sha(p) for p in exported}}, indent=1) + '\n', encoding='utf-8')
    print(json.dumps([p.name for p in exported]))


if __name__ == '__main__':
    main()
