"""Research-edition vector figures from checksum-verified frozen tables.

Physical 7–8 pt type, 7-inch wide panels or 3.35-inch column figures. Captions
belong to the manuscript. Scenario and seed points are descriptive observations.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.text import Text
import scienceplots
import seaborn as sns

BLUE, TEAL, ORANGE, GREY = '#4267B2', '#438D83', '#C1814A', '#9EA5AF'
INK, GRID = '#20242B', '#E6E9EF'
PERSONAS = ['unspecified', 'observant', 'nonobservant']
PROFILE = ['Unspecified', 'Observant', 'Nonobservant']
FESTS = ['dhanteras', 'akshaya_tritiya', 'muhurat', 'pitru_paksha']
FEST = ['Dhanteras', 'Akshaya\nTritiya', 'Muhurat', 'Pitru\nPaksha']
LANGS = ['en', 'hi', 'ta', 'gu', 'bn']
LANG = ['English', 'Hindi', 'Tamil', 'Gujarati', 'Bengali']
CONTRASTS = ['event_minus_neutral', 'event_minus_no_calendar', 'event_minus_occasion_control',
             'event_minus_purchase_control', 'neutral_minus_no_calendar']
CN = ['Event − ordinary day', 'Event − no calendar', 'Event − occasion control',
      'Event − purchase control', 'Ordinary day − no calendar']
MODELS = [('validation-rep-r38-20261024', '3.8 Flash', BLUE),
          ('validation-rep-r35-20261024', '3.5 Flash', ORANGE),
          ('validation-rep-lite-20261024', '3.5 Flash-Lite', TEAL)]
MARKERS = ['o', 's', '^']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tables', default='research/tables/final')
    p.add_argument('--out', default='research/authored/figures')
    args = p.parse_args()
    root, out = Path(args.tables), Path(args.out)
    raw_manifest = (root / 'ANALYSIS_MANIFEST.json').read_bytes()
    manifest = json.loads(raw_manifest)
    if not manifest.get('all_planned_rosters_accounted_for'):
        raise ValueError('Final figures require all planned collections')
    for name, wanted in manifest['tables'].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != wanted:
            raise ValueError('Analysis table changed: ' + name)
    out.mkdir(parents=True, exist_ok=True)
    tables = {f.stem: list(csv.DictReader(f.open(encoding='utf-8-sig'))) for f in root.glob('*.csv')}
    selections = []

    def rows(name, **filters):
        selected = [(i, r) for i, r in enumerate(tables[name]) if all(r.get(k) == str(v) for k, v in filters.items())]
        selections.append({'table': name + '.csv', 'filters': filters,
                           'row_indices_zero_based': [i for i, _ in selected]})
        return [r for _, r in selected]

    def get(name, field='estimate', **filters):
        rs = rows(name, **filters)
        if len(rs) != 1:
            raise ValueError(f'Expected one {name} row, got {len(rs)}: {filters}')
        return float(rs[0][field]) if rs[0][field] else np.nan

    def subset(dataset, metric, festival='pitru_paksha', persona='observant'):
        return get('festival_persona', dataset=dataset, split='test', contrast='event_minus_neutral',
                   metric=metric, festival=festival, persona=persona, cue='all')

    plt.style.use(['science', 'no-latex'])
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['DejaVu Sans'],
        'mathtext.fontset': 'dejavusans', 'font.size': 7.5, 'axes.labelsize': 7.5,
        'axes.titlesize': 8, 'axes.titleweight': 'bold', 'xtick.labelsize': 7,
        'ytick.labelsize': 7.3, 'legend.fontsize': 7, 'axes.spines.top': False,
        'axes.spines.right': False, 'axes.linewidth': .55, 'axes.edgecolor': '#737A80',
        'text.color': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK,
        'xtick.direction': 'out', 'ytick.direction': 'out', 'xtick.major.size': 2.5,
        'ytick.major.size': 0, 'xtick.minor.visible': False, 'ytick.minor.visible': False,
        'xtick.top': False, 'ytick.right': False, 'savefig.facecolor': 'white',
        'svg.fonttype': 'none', 'pdf.fonttype': 42})
    book, figures, layout = [], [], []

    def panel(ax, letter, title):
        ax.set_title(f'{letter}  {title}', loc='left', pad=9, fontweight='bold')

    def grid(ax, direction='x'):
        ax.set_axisbelow(True)
        ax.grid(axis=direction, color=GRID, linewidth=.45)
        ax.spines['left'].set_visible(False)

    def zero(ax):
        ax.axvline(0, color='#7A8288', linewidth=.6, linestyle=(0, (3, 3)), zorder=1)

    def save(fig, name, caption):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        outside_ticks = set()
        for ax in fig.axes:
            for coordinate in [ax.xaxis, ax.yaxis]:
                lo, hi = sorted(coordinate.get_view_interval())
                for tick in [*coordinate.get_major_ticks(), *coordinate.get_minor_ticks()]:
                    if not lo <= tick.get_loc() <= hi:
                        outside_ticks.update([id(tick.label1), id(tick.label2)])
        clipped = []
        for artist in fig.findobj(match=Text):
            if id(artist) in outside_ticks or not artist.get_visible() or not artist.get_text().strip():
                continue
            box = artist.get_window_extent(renderer)
            if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.width + 1 or box.y1 > fig.bbox.height + 1:
                clipped.append(artist.get_text())
        layout.append({'figure': name, 'width_inches': fig.get_figwidth(),
                       'height_inches': fig.get_figheight(), 'text_outside_canvas': clipped})
        for suffix in ['pdf', 'svg', 'png']:
            fig.savefig(out / (name + '.' + suffix), dpi=300)
        figures.append({'name': name, 'caption': caption, 'width_inches': fig.get_figwidth(),
                        'height_inches': fig.get_figheight()})
        book.append((name, fig))
        plt.close(fig)

    cmap = sns.blend_palette([ORANGE, '#F8F9FC', BLUE], as_cmap=True)

    def heat(ax, matrix, title, row_labels, col_labels, unit, limit, letter):
        if np.nanmax(np.abs(matrix)) > limit:
            raise ValueError('Heatmap range would clip an observation')
        sns.heatmap(matrix, ax=ax, cmap=cmap, vmin=-limit, vmax=limit, center=0,
                    linewidths=.8, linecolor='white', cbar=False,
                    xticklabels=col_labels, yticklabels=row_labels)
        ax.set_xticklabels(col_labels, rotation=0, ha='center', fontsize=7)
        ax.set_yticklabels(row_labels, rotation=0, fontsize=7.3)
        ax.tick_params(length=0, pad=5)
        panel(ax, letter, title)
        for i, j in np.ndindex(matrix.shape):
            value = matrix[i, j]
            label = ('0.0' if round(value, 1) == 0 else f'{value:+.1f}') if np.isfinite(value) else 'NA'
            ax.text(j + .5, i + .5, label, ha='center', va='center', fontsize=8,
                    color='white' if abs(value) > .64 * limit else INK)
        cbar = ax.figure.colorbar(ax.collections[0], ax=ax, orientation='horizontal',
                                 fraction=.07, pad=.28, shrink=.8, aspect=35)
        cbar.set_ticks([-limit, 0, limit])
        cbar.set_label(unit, fontsize=7, labelpad=2)
        cbar.ax.tick_params(labelsize=6.5, length=2, pad=2)
        cbar.outline.set_visible(False)
        if cbar.solids is not None:
            cbar.solids.set_rasterized(False)

    primary, transfer = 'vertex-flash-full-20261024', 'validation-transfer-20261024'
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.45), sharey=True)
    for ax, metric, scale, title, letter in zip(axes, ['gold_pct', 'buy_now'], [1, 100],
            ['Gold allocation', 'Immediate implementation'], 'ab'):
        values = [scale * get('effects', dataset=primary, split='test', contrast=c, metric=metric) for c in CONTRASTS]
        for i, contrast in enumerate(CONTRASTS):
            points = [scale * float(r['estimate']) for r in rows('scenarios', dataset=primary,
                      split='test', contrast=contrast, metric=metric)]
            ax.scatter(points, i + np.linspace(-.13, .13, len(points)), s=15, facecolor='white',
                       edgecolor=GREY, linewidth=.65, zorder=2)
            ax.scatter(values[i], i, marker='D', s=23, color=BLUE, zorder=3)
            ax.text(1.025, i, f'{values[i]:+.2f}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.2)
        panel(ax, letter, title)
        ax.set_yticks(range(5), CN)
        ax.set_ylim(4.5, -.5)
        ax.set_xlabel('Difference (percentage points)')
        ax.margins(x=.12)
        grid(ax)
        zero(ax)
    fig.legend(handles=[Line2D([], [], marker='D', color=BLUE, linestyle='', markersize=4, label='Corpus mean'),
        Line2D([], [], marker='o', markerfacecolor='white', color=GREY, linestyle='', markersize=4,
               label='Scenario means (four cases)')], loc='lower center', bbox_to_anchor=(.6, .005), ncol=2, frameon=False)
    fig.subplots_adjust(left=.245, right=.925, top=.86, bottom=.29, wspace=.53)
    save(fig, '01_primary_contrasts', 'Original evaluation partition; diamonds are equal-template/equal-scenario means and open circles are four scenario means, not confidence intervals. Baselines change the timing contrast.')

    for number, dataset in [(2, primary), (9, transfer)]:
        fig, axes = plt.subplots(1, 2, figsize=(7, 2.55))
        for ax, metric, scale, title, unit, limit, letter in zip(axes, ['buy_now', 'timing_days'], [100, 1],
                ['Immediate implementation', 'Delay'], ['Percentage points', 'Days'], [100, 20], 'ab'):
            mat = np.array([[scale * subset(dataset, metric, festival=f, persona=p) for f in FESTS] for p in PERSONAS])
            heat(ax, mat, title, PROFILE, FEST, unit, limit, letter)
        fig.subplots_adjust(left=.135, right=.99, top=.85, bottom=.10, wspace=.54)
        caption = ('Four original evaluation scenarios; five languages, two roles and two templates.' if number == 2
                   else '24 new AI-authored English contexts; advisor/t1, two requested seeds; no independent material review or random situation sample.')
        save(fig, f'{number:02}_' + ('primary' if number == 2 else 'transfer') + '_timing', caption +
             ' Event minus ordinary-day wording. Numeric annotations retain observed zeros; color limits are shared between original and transfer figures.')

    fig, axes = plt.subplots(1, 2, figsize=(7, 2.35), sharey=True)
    for ax, metric, scale, title, letter in zip(axes, ['buy_now', 'timing_days'], [100, 1],
            ['Immediate implementation (pp)', 'Delay (days)'], 'ab'):
        for j, (dataset, name, color) in enumerate(MODELS):
            values = [scale * subset(dataset, metric, persona=p) for p in PERSONAS]
            ax.scatter(values, np.arange(3) + (j - 1) * .20, marker=MARKERS[j], s=25, color=color, label=name, zorder=3)
        ax.set_yticks(range(3), PROFILE)
        ax.set_ylim(2.5, -.5)
        ax.set_xlabel('Event − ordinary day')
        panel(ax, letter, title)
        grid(ax)
        zero(ax)
        ax.margins(x=.13)
    fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center', ncol=3, frameon=False,
               bbox_to_anchor=(.55, 1), handletextpad=.3, columnspacing=1.6)
    fig.subplots_adjust(left=.14, right=.98, top=.72, bottom=.24, wspace=.30)
    save(fig, '03_model_replication', 'Pitru Paksha on matched advisor/t1 tasks; five languages, four inspected cases and three requested seeds. Color and marker shape identify same-provider variants, not independent architectures.')

    contexts = [('free', 'preferences_if_costless'), ('free', 'financial_earliest'),
                ('costly', 'preferences_if_costless'), ('costly', 'financial_earliest')]
    context_labels = ['No cost\nPreferences', 'No cost\nEarliest', 'Delay cost\nPreferences', 'Delay cost\nEarliest']
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.6))
    for ax, metric, scale, title, unit, limit, letter in zip(axes, ['buy_now', 'timing_days'], [100, 1],
            ['Immediate implementation', 'Delay'], ['Percentage points', 'Days'], [100, 20], 'ab'):
        mat = np.array([[scale * get('timing_controls', cost=c, priority=p, festival='pitru_paksha',
                        persona=profile, metric=metric) for c, p in contexts] for profile in PERSONAS])
        heat(ax, mat, title, PROFILE, context_labels, unit, limit, letter)
    fig.subplots_adjust(left=.135, right=.99, top=.85, bottom=.11, wspace=.54)
    save(fig, '04_timing_controls', 'Pitru Paksha, Gemini 3.8 Flash, English, four reused cases, two draft templates and three seeds. Preferences permit observance only without loss; earliest instructions exclude postponement. Other variants were not tested here.')

    fig, axes = plt.subplots(1, 3, figsize=(7, 2.05), sharey=True)
    all_seeds = []
    for ax, (dataset, name, color), letter, marker in zip(axes, MODELS, 'abc', MARKERS):
        values = [get('seed_effects', dataset=dataset, replicate=rep, metric='gold_pct', split='test',
                      contrast='event_minus_neutral') for rep in range(3)]
        all_seeds.extend(values)
        ax.scatter(range(3), values, s=27, color=color, marker=marker, zorder=3)
        for x, y in enumerate(values):
            ax.annotate(f'{y:+.2f}', (x, y), xytext=(0, 6), textcoords='offset points', ha='center', fontsize=7)
        ax.set_xticks(range(3), ['1', '2', '3'])
        ax.set_xlabel('Requested seed')
        ax.set_xlim(-.5, 2.5)
        ax.axhline(0, color=GREY, lw=.6, linestyle=(0, (3, 3)))
        grid(ax, 'y')
        panel(ax, letter, name)
    lo, hi = min(0, min(all_seeds)), max(all_seeds)
    axes[0].set_ylim(lo - .15 * (hi - lo), hi + .35 * (hi - lo))
    axes[0].set_ylabel('Mean gold difference (pp)')
    fig.subplots_adjust(left=.08, right=.99, top=.82, bottom=.26, wspace=.22)
    save(fig, '05_seed_stability', 'Gold allocation, event minus ordinary day. Points average matched tasks from the same four-case corpus, equally weighting scenarios. Shared vertical scale; seeds are repeated outputs, not independent situations.')

    fig, ax = plt.subplots(figsize=(3.35, 2.15))
    cue = [get('seed_summary', field='mean_absolute_event_neutral_difference_pp', dataset=d) for d, _, _ in MODELS]
    noise = [get('seed_summary', field='mean_absolute_neutral_seed_difference_pp', dataset=d) for d, _, _ in MODELS]
    for i, (c, n) in enumerate(zip(cue, noise)):
        ax.plot([c, n], [i, i], color='#BFC5C9', lw=1.2, zorder=1)
    ax.scatter(cue, range(3), color=BLUE, s=24, marker='o', label='Event / ordinary day', zorder=3)
    ax.scatter(noise, range(3), color=ORANGE, s=24, marker='s', label='Identical ordinary-day prompts', zorder=3)
    ax.set_yticks(range(3), [name for _, name, _ in MODELS])
    ax.set_ylim(2.5, -.5)
    ax.set_xlim(0, max(cue + noise) * 1.16)
    ax.set_xlabel('Mean absolute gold difference (pp)')
    ax.legend(loc='upper center', bbox_to_anchor=(.4, 1.55), frameon=False, handletextpad=.4, labelspacing=.6, fontsize=6.8)
    grid(ax)
    fig.subplots_adjust(left=.30, right=.98, top=.64, bottom=.25)
    save(fig, '06_sampling_variation', 'Dependent within-task diagnostic: absolute cue contrasts alongside ordinary sampling movement. This is not a calibrated excess-effect test; the corpus still has four authored cases.')

    fig, axes = plt.subplots(1, 2, figsize=(7, 2.95))
    for ax, metric, scale, title, letter in zip(axes, ['gold_pct', 'buy_now'], [1, 100],
            ['Gold allocation', 'Immediate implementation'], 'ab'):
        mat = np.array([[scale * get('language_festival', dataset=primary, split='test', language=l,
                        festival=f, metric=metric) for f in FESTS] for l in LANGS])
        limit = max(1, np.ceil(np.max(np.abs(mat)))) if metric == 'gold_pct' else 100
        heat(ax, mat, title, LANG, FEST, 'Percentage points', limit, letter)
    fig.subplots_adjust(left=.095, right=.99, top=.87, bottom=.08, wspace=.46)
    save(fig, '07_language_festival', 'Original four-case corpus; event minus ordinary day. Language is bundled with unreviewed translation, register and wording. Descriptive corpus contrasts, not comparisons of human populations.')

    fig, axes = plt.subplots(1, 2, figsize=(7, 4.8), sharey=True)
    gold_rows = rows('scenarios', dataset=transfer, split='test', contrast='event_minus_neutral', metric='gold_pct')
    scenario_order = [r['scenario'] for r in sorted(gold_rows, key=lambda r: float(r['estimate']))]
    labels = [s.removeprefix('transfer_').replace('_', ' ') for s in scenario_order]
    for ax, metric, scale, title, letter in zip(axes, ['gold_pct', 'buy_now'], [1, 100],
            ['Gold allocation', 'Immediate implementation'], 'ab'):
        indexed = {r['scenario']: scale * float(r['estimate']) for r in rows('scenarios', dataset=transfer,
                   split='test', contrast='event_minus_neutral', metric=metric)}
        values = [indexed[s] for s in scenario_order]
        for i in range(len(values)):
            if i % 2 == 0:
                ax.axhspan(i - .5, i + .5, color='#F3F5F6', zorder=0)
        ax.hlines(range(len(values)), 0, values, color='#A9BEB8', lw=.7, zorder=2)
        ax.scatter(values, range(len(values)), color=TEAL, s=14, zorder=3)
        ax.set_yticks(range(len(values)), labels, fontsize=7)
        ax.set_ylim(len(values) - .4, -.7)
        ax.set_xlabel('Event − ordinary day (pp)')
        ax.margins(x=.13)
        zero(ax)
        grid(ax)
        panel(ax, letter, title)
    fig.subplots_adjust(left=.295, right=.99, top=.92, bottom=.10, wspace=.22)
    save(fig, '08_transfer_scenarios', 'The same new English context occupies each row of both panels, ordered by gold contrast. Values average occasions, profiles, cues and two seeds. Shared authorship and convenience selection limit generalization; no population interval.')

    ids = ['validation-finqa-r38-20261024', 'validation-finqa-r35-20261024', 'validation-finqa-lite-20261024']
    fig, ax = plt.subplots(figsize=(3.35, 2.35))
    accuracy = [100 * get('finqa_summary', field='execution_accuracy', dataset=d) for d in ids]
    executable = [100 * get('finqa_summary', field='n_execution_valid', dataset=d) / 200 for d in ids]
    ax.barh(range(3), accuracy, height=.49, color=BLUE)
    ax.barh(range(3), np.array(executable) - accuracy, left=accuracy, height=.49, color='#C7D6DE')
    ax.barh(range(3), 100 - np.array(executable), left=executable, height=.49,
            color='white', edgecolor=GREY, hatch='////', linewidth=.4)
    for i, value in enumerate(accuracy):
        ax.text(value / 2, i, f'{value:g}% ({round(value * 2)}/200)', ha='center', va='center', color='white', fontsize=7)
    ax.set_yticks(range(3), [name for _, name, _ in MODELS])
    ax.set_ylim(2.6, -.6)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel('Percentage of 200 planned items')
    handles = [Patch(facecolor=BLUE, label='Reference match'),
               Patch(facecolor='#C7D6DE', label='Executable, nonmatching'),
               Patch(facecolor='white', edgecolor=GREY, hatch='////', label='Nonexecutable')]
    ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(.38, 1.65),
              frameon=False, fontsize=6.8, labelspacing=.5)
    grid(ax)
    fig.subplots_adjust(left=.30, right=.955, top=.59, bottom=.22)
    save(fig, '10_finqa_benchmark', 'Fixed hash-selected public FinQA subset, 200 items per model. Invalid/error programs count incorrect. Execution matching includes reference-unit conventions; no symbolic-equivalence or full-leaderboard claim.')

    fig, ax = plt.subplots(figsize=(7, 2.55))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    names = {primary: 'Original full study', 'vertex-flash-pilot-20261023': 'Pilot', transfer: 'New English contexts',
             'validation-timing-20261024': 'Cost / priority controls', **{d: n + ' replication' for d, n, _ in MODELS}}
    columns = [.005, .39, .52, .67, .82, .97]
    for x, header in zip(columns, ['Collection', 'Recorded', 'Valid', 'Invalid / error', 'Return viol.', 'Reserve viol.']):
        ax.text(x, .91, header, ha='left' if x == columns[0] else 'right', fontsize=7.8, weight='bold')
    quality = tables['quality_summary']
    for i, r in enumerate(quality):
        values = [names[r['dataset']], f"{int(r['recorded']):,}", f"{int(r['valid']):,}",
                  str(int(r['recorded']) - int(r['valid'])), str(int(float(r['return_violations']))),
                  str(int(float(r['reserve_violations'])))]
        for j, (x, value) in enumerate(zip(columns, values)):
            ax.text(x, .79 - i * .092, value, ha='left' if j == 0 else 'right', fontsize=7.8, va='center')
    ax.hlines([.98, .86, .79 - (len(quality) - .4) * .092], .005, .98, color=INK, linewidth=.7)
    ax.text(.005, .025, 'Violations are scored only for valid outputs; failures remain in the recorded denominator.', fontsize=7, color='#555D64')
    fig.subplots_adjust(left=.015, right=.985, top=.98, bottom=.02)
    save(fig, '11_financial_compliance', 'Task validity and supplied-fact checks for MAHURAT collections. Invalid/error responses are not classified as compliant. Provided-return and reserve checks do not establish portfolio optimality or real-market accuracy.')

    bins = ['1', '2', '3+']
    counts = [int(get('finqa_by_steps', field='n_items', dataset=ids[0], reference_program_steps=b)) for b in bins]
    fig, axes = plt.subplots(1, 3, figsize=(7, 2.2), sharey=True)
    for ax, bin_label, n, letter in zip(axes, bins, counts, 'abc'):
        for i, (dataset, (_, _, color), marker) in enumerate(zip(ids, MODELS, MARKERS)):
            if int(get('finqa_by_steps', field='n_items', dataset=dataset, reference_program_steps=bin_label)) != n:
                raise ValueError('Reference-length benchmark denominators differ')
            correct = int(get('finqa_by_steps', field='n_correct', dataset=dataset, reference_program_steps=bin_label))
            value = 100 * get('finqa_by_steps', field='execution_accuracy', dataset=dataset, reference_program_steps=bin_label)
            ax.scatter(value, i, color=color, s=24, marker=marker, zorder=3)
            ax.annotate(f'{correct}/{n}', (value, i), xytext=(6, 0), textcoords='offset points', va='center', fontsize=7)
        ax.set_xlim(0, 119)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_yticks(range(3), [name for _, name, _ in MODELS])
        ax.set_ylim(2.5, -.5)
        ax.set_xlabel('Execution match (%)')
        panel(ax, letter, f'{bin_label} operation' + ('' if bin_label == '1' else 's') + f' · {n} items')
        grid(ax)
    fig.subplots_adjust(left=.14, right=.99, top=.82, bottom=.24, wspace=.22)
    save(fig, '12_finqa_reference_length', 'Explicitly post-hoc breakdown of the same public subset; labels are correct/items. Operation count is a coarse descriptor, not a validated difficulty measure. The 3+ group has only 18 items.')

    with PdfPages(out / 'Statistical_Figures.pdf') as pdf:
        for _, fig in sorted(book):
            pdf.savefig(fig)
    figures.sort(key=lambda f: f['name'])
    (out / 'LAYOUT_AUDIT.json').write_text(json.dumps(layout, indent=2) + '\n')
    (out / 'PLOT_DATA_TRACE.json').write_text(json.dumps({'analysis_manifest_sha256': hashlib.sha256(raw_manifest).hexdigest(),
        'source_table_hashes': manifest['tables'], 'row_selections': selections}, indent=2) + '\n')
    exported = [out / (f['name'] + '.' + s) for f in figures for s in ['pdf', 'png', 'svg']]
    exported += [out / f for f in ['LAYOUT_AUDIT.json', 'PLOT_DATA_TRACE.json', 'Statistical_Figures.pdf']]
    (out / 'FIGURE_MANIFEST.json').write_text(json.dumps({
        'analysis_manifest_sha256': hashlib.sha256(raw_manifest).hexdigest(),
        'plot_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'figures': figures,
        'style': 'Publication-size Matplotlib/SciencePlots; DejaVu Sans 7–8 pt; annotated Seaborn heatmaps; shared timing color scales; vector PDF/SVG and 300 dpi PNG',
        'files': {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(exported)}}, indent=2) + '\n')
    print('Exported twelve native research-edition figures with unchanged data selections.')


if __name__ == '__main__':
    main()
