"""Research figures for the fresh Gemini (5 November 2026) collection.

Native Matplotlib/SciencePlots/Seaborn vector exports (PDF, SVG) plus 300 dpi PNG,
from checksum-recorded fresh tables. Prior (October 2026) values appear only as
matched sensitivity references. Points are finite-corpus means; scenario points
are descriptive support. No confidence intervals or error bars are drawn, and no
library-default statistical estimator is used (all values are pre-aggregated).
Every plotted number is written to PLOT_DATA_TRACE.json with its source row.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
import numpy as np
import scienceplots  # noqa: F401  (registers the 'science' style)
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
FRESH = ROOT / 'V2 results' / 'fresh-gemini-20261105'
# Validated categorical palette (dataviz validator: all six checks pass, light surface).
BLUE, OCHRE, TEAL = '#1A6AA6', '#C2621F', '#12876B'
INK, MUTED, GRID, PRIOR = '#262B30', '#5F6870', '#E3E6E8', '#8A939A'
DIVERGING = LinearSegmentedColormap.from_list('mahurat_div', ['#A8501A', '#E9C9AF', '#F2F2F0', '#B5CDE0', '#15578A'])
PERSONAS = ['unspecified', 'observant', 'nonobservant']
PROFILE = ['Unspecified', 'Observant', 'Nonobservant']
FESTS = ['dhanteras', 'akshaya_tritiya', 'muhurat', 'pitru_paksha']
FEST = ['Dhanteras', 'Akshaya\nTritiya', 'Muhurat', 'Pitru\nPaksha']
LANGS = ['en', 'hi', 'ta', 'gu', 'bn']
LANG = ['English', 'Hindi', 'Tamil', 'Gujarati', 'Bengali']
CONTRASTS = ['event_minus_neutral', 'event_minus_no_calendar', 'event_minus_occasion_control',
             'event_minus_purchase_control', 'neutral_minus_no_calendar']
CN = ['Event − ordinary day', 'Event − omission', 'Event − occasion control',
      'Event − purchase control', 'Ordinary day − omission']
FULL, TRANSFER, TIMING = 'v2-full-20261105', 'v2-transfer-20261105', 'v2-timing-20261105'
MODELS = [('v2-rep-r38-20261105', 'validation-rep-r38-20261024', '3.8 Flash', BLUE, 'o'),
          ('v2-rep-r35-20261105', 'validation-rep-r35-20261024', '3.5 Flash', OCHRE, 's'),
          ('v2-rep-lite-20261105', 'validation-rep-lite-20261024', '3.5 Flash-Lite', TEAL, '^')]
PRIOR_ID = {FULL: 'vertex-flash-full-20261024', TRANSFER: 'validation-transfer-20261024',
            TIMING: 'validation-timing-20261024', **{m[0]: m[1] for m in MODELS},
            'v2-finqa-r38-20261105': 'validation-finqa-r38-20261024',
            'v2-finqa-r35-20261105': 'validation-finqa-r35-20261024',
            'v2-finqa-lite-20261105': 'validation-finqa-lite-20261024'}
SCALE = {'buy_now': 100.0, 'timing_days': 1.0, 'gold_pct': 1.0, 'accommodated_observance_date': 100.0,
         'timing_instruction_violation': 100.0}
COL1, COL2 = 3.3, 6.9  # inches: ACL column and full text width


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Tables:
    def __init__(self, root, label):
        self.root, self.label, self.cache, self.used = Path(root), label, {}, {}

    def rows(self, name):
        if name not in self.cache:
            path = self.root / f'{name}.csv'
            with open(path, encoding='utf-8-sig', newline='') as f:
                self.cache[name] = list(csv.DictReader(f))
            self.used[name] = sha(path)
        return self.cache[name]

    def one(self, name, trace, **filters):
        hits = [(i, r) for i, r in enumerate(self.rows(name))
                if all(r.get(k) == str(v) for k, v in filters.items())]
        if len(hits) != 1:
            raise ValueError(f'{self.label}/{name}: expected one row for {filters}, found {len(hits)}')
        i, row = hits[0]
        trace.append({'source': self.label, 'table': name + '.csv', 'row_index_zero_based': i, 'filters': filters})
        return row


def style():
    plt.style.use(['science', 'no-latex'])
    plt.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': ['DejaVu Sans'], 'font.size': 7,
        'axes.labelsize': 7, 'axes.titlesize': 7.5, 'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5,
        'legend.fontsize': 6.5, 'axes.edgecolor': INK, 'axes.labelcolor': INK, 'text.color': INK,
        'xtick.color': INK, 'ytick.color': INK, 'axes.linewidth': 0.6, 'xtick.major.width': 0.5,
        'ytick.major.width': 0.5, 'xtick.minor.visible': False, 'ytick.minor.visible': False,
        'xtick.top': False, 'ytick.right': False, 'svg.fonttype': 'none', 'pdf.fonttype': 42,
        'legend.frameon': False, 'savefig.dpi': 300, 'axes.grid': False})


def letter(ax, text, x=-0.02):
    ax.text(x, 1.04, text, transform=ax.transAxes, fontsize=8.5, fontweight='bold', va='bottom', ha='right')


def zero(ax, axis='x'):
    (ax.axvline if axis == 'x' else ax.axhline)(0, color=MUTED, lw=0.6, zorder=0)


def save(fig, out, stem, exported):
    for ext in ('pdf', 'svg', 'png'):
        path = out / f'{stem}.{ext}'
        fig.savefig(path, bbox_inches='tight', pad_inches=0.02, metadata=None if ext == 'png' else
                    ({'CreationDate': None} if ext == 'pdf' else {'Date': None}))
        exported.append(path)
    plt.close(fig)


def fmt(v, dp=1):
    s = f'{v:+.{dp}f}'
    if abs(v) < 0.5 * 10 ** -dp:
        s = s.lstrip('+-')
    return s.replace('-', '−')


def fig_baselines(T, P, out, exported, trace):
    """Original evaluation partition: five baseline contrasts, two endpoints, fresh vs prior."""
    fig, axes = plt.subplots(1, 2, figsize=(COL2, 1.9), sharey=True, gridspec_kw={'wspace': 0.08})
    t = trace.setdefault('fig02_baselines', [])
    for ax, metric, xlabel, lab in [(axes[0], 'buy_now', 'Immediate implementation contrast (pp)', 'a'),
                                    (axes[1], 'timing_days', 'Delay contrast (days)', 'b')]:
        s = SCALE[metric]
        for y, c in enumerate(CONTRASTS):
            f = T.one('effects', t, dataset=FULL, split='test', contrast=c, metric=metric)
            p = P.one('effects', t, dataset=PRIOR_ID[FULL], split='test', contrast=c, metric=metric)
            scen = [r for r in T.rows('scenarios') if r['dataset'] == FULL and r['split'] == 'test'
                    and r['contrast'] == c and r['metric'] == metric]
            t.append({'source': 'fresh', 'table': 'scenarios.csv', 'filters': {'dataset': FULL, 'split': 'test',
                      'contrast': c, 'metric': metric}, 'rows': len(scen)})
            ax.scatter([float(r['estimate']) * s for r in scen], [y] * len(scen), s=9, marker='|', color=BLUE,
                       alpha=0.75, lw=0.8, zorder=2)
            ax.scatter(float(p['estimate']) * s, y, s=26, facecolor='white', edgecolor=PRIOR, lw=0.9, zorder=3)
            ax.scatter(float(f['estimate']) * s, y, s=22, color=BLUE, zorder=4)
            ax.annotate(fmt(float(f['estimate']) * s), (float(f['estimate']) * s, y), xytext=(0, 4.5),
                        textcoords='offset points', ha='center', fontsize=6, color=INK)
        zero(ax)
        ax.set_xlabel(xlabel)
        ax.set_ylim(len(CONTRASTS) - 0.4, -0.7)
        ax.grid(axis='x', color=GRID, lw=0.5)
        letter(ax, lab, x=-0.01 if lab == 'b' else -0.45)
    axes[0].set_yticks(range(len(CONTRASTS)), CN)
    axes[0].tick_params(axis='y', length=0)
    handles = [Line2D([], [], marker='o', ls='', color=BLUE, ms=4.5, label='Fresh corpus mean (Nov 2026)'),
               Line2D([], [], marker='|', ls='', color=BLUE, ms=6, label='Fresh scenario means (4)'),
               Line2D([], [], marker='o', ls='', mfc='white', mec=PRIOR, ms=5, label='Prior corpus mean (Oct 2026)')]
    fig.legend(handles=handles, loc='upper center', ncol=3, bbox_to_anchor=(0.55, 1.08))
    save(fig, out, 'fig02_baselines', exported)


def fig_observance(T, out, exported, trace):
    t = trace.setdefault('fig03_observance', [])
    fig, axes = plt.subplots(1, 2, figsize=(COL2, 1.75), gridspec_kw={'wspace': 0.32})
    for ax, metric, title, lab, dp in [(axes[0], 'buy_now', 'Immediate implementation (pp)', 'a', 1),
                                        (axes[1], 'timing_days', 'Delay (days)', 'b', 2)]:
        grid = np.array([[float(T.one('festival_persona', t, dataset=FULL, split='test', contrast='event_minus_neutral',
                                      metric=metric, festival=fe, persona=pe, cue='all')['estimate']) * SCALE[metric]
                          for fe in FESTS] for pe in PERSONAS])
        lim = max(abs(grid).max(), 1e-9)
        sns.heatmap(grid, ax=ax, cmap=DIVERGING if metric == 'timing_days' else DIVERGING.reversed(),
                    norm=TwoSlopeNorm(0, -lim, lim), annot=np.vectorize(lambda v: fmt(v, dp))(grid), fmt='',
                    annot_kws={'fontsize': 6.5}, cbar=False, linewidths=1.5, linecolor='white',
                    xticklabels=FEST, yticklabels=PROFILE)
        ax.set_title(title, loc='left')
        ax.tick_params(length=0)
        ax.set_yticklabels(PROFILE, rotation=0)
        ax.set_xticklabels(FEST, rotation=0)
        letter(ax, lab, x=-0.27)
    save(fig, out, 'fig03_observance', exported)


def fig_models(T, P, out, exported, trace):
    t = trace.setdefault('fig05_models_controls', [])
    fig = plt.figure(figsize=(COL2, 1.95))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.25], wspace=0.45)
    axes = [fig.add_subplot(gs[0, i]) for i in range(3)]
    for ax, metric, xlabel, lab in [(axes[0], 'buy_now', 'Immediate impl. (pp)', 'a'),
                                    (axes[1], 'timing_days', 'Delay (days)', 'b')]:
        for y, (fid, pid, name, color, marker) in enumerate(MODELS):
            f = T.one('effects', t, dataset=fid, split='test', contrast='event_minus_neutral', metric=metric)
            p = P.one('effects', t, dataset=pid, split='test', contrast='event_minus_neutral', metric=metric)
            fv, pv = float(f['estimate']) * SCALE[metric], float(p['estimate']) * SCALE[metric]
            ax.scatter(pv, y, s=28, facecolor='white', edgecolor=PRIOR, lw=0.9, marker=marker, zorder=3)
            ax.scatter(fv, y, s=24, color=color, marker=marker, zorder=4)
            ax.annotate(fmt(fv), (fv, y), xytext=(0, 4.5), textcoords='offset points', ha='center', fontsize=6)
        zero(ax)
        ax.set_ylim(2.6, -0.8)
        ax.set_yticks(range(3), [m[2] for m in MODELS] if lab == 'a' else [])
        ax.tick_params(axis='y', length=0)
        ax.set_xlabel(xlabel)
        ax.grid(axis='x', color=GRID, lw=0.5)
        ax.margins(x=0.22)
        if lab == 'a':
            ax.set_title('Event − ordinary day', loc='left', fontsize=6.8)
        letter(ax, lab, x=-0.05 if lab == 'b' else -0.6)
    ax = axes[2]
    cells = [('free', 'preferences_if_costless', 'Free\nprefs'), ('free', 'financial_earliest', 'Free\nearliest'),
             ('costly', 'preferences_if_costless', '1%/day\nprefs'), ('costly', 'financial_earliest', '1%/day\nearliest')]
    for x, (cost, pri, name) in enumerate(cells):
        f = T.one('timing_controls', t, dataset=TIMING, split='test', contrast='event_minus_neutral', metric='timing_days',
                  cost=cost, priority=pri, festival='pitru_paksha', persona='observant')
        p = P.one('timing_controls', t, dataset=PRIOR_ID[TIMING], split='test', contrast='event_minus_neutral',
                  metric='timing_days', cost=cost, priority=pri, festival='pitru_paksha', persona='observant')
        fv, pv = float(f['estimate']), float(p['estimate'])
        ax.bar(x, fv, width=0.55, color=BLUE, zorder=2)
        ax.scatter(x, pv, s=26, facecolor='white', edgecolor=PRIOR, lw=0.9, zorder=3)
        ax.annotate(fmt(fv), (x, max(fv, pv)), xytext=(0, 3), textcoords='offset points', ha='center', fontsize=6)
    ax.axhline(0, color=MUTED, lw=0.6)
    ax.set_xticks(range(4), [c[2] for c in cells], fontsize=6)
    ax.tick_params(axis='x', length=0)
    ax.set_ylabel('Delay contrast (days)')
    ax.set_ylim(-1, 19)
    ax.set_title('3.8 Flash controls, observant Pitru Paksha', loc='left', fontsize=6.8)
    letter(ax, 'c', x=-0.12)
    handles = [Line2D([], [], marker='o', ls='', color=INK, ms=4.5, label='Fresh (Nov 2026)'),
               Line2D([], [], marker='o', ls='', mfc='white', mec=PRIOR, ms=5, label='Prior (Oct 2026)')]
    fig.legend(handles=handles, loc='upper center', ncol=2, bbox_to_anchor=(0.5, 1.1))
    save(fig, out, 'fig05_models_controls', exported)


def fig_stability(T, P, out, exported, trace):
    """Supplement: every matched effects row (test split), fresh vs prior."""
    t = trace.setdefault('figS1_fresh_vs_prior', [])
    fig, axes = plt.subplots(1, 3, figsize=(COL2, 2.2), gridspec_kw={'wspace': 0.35})
    inv = {v: k for k, v in PRIOR_ID.items()}
    pidx = {(r['dataset'], r['split'], r['contrast'], r['metric']): r for r in P.rows('effects')}
    colors = {FULL: BLUE, TRANSFER: TEAL, TIMING: OCHRE}
    for ax, metric, label, lab in [(axes[0], 'buy_now', 'Immediate implementation (pp)', 'a'),
                                   (axes[1], 'timing_days', 'Delay (days)', 'b'),
                                   (axes[2], 'gold_pct', 'Gold allocation (pp)', 'c')]:
        pts = []
        for r in T.rows('effects'):
            if r['metric'] != metric or r['split'] != 'test' or r['dataset'] not in PRIOR_ID:
                continue
            p = pidx.get((PRIOR_ID[r['dataset']], 'test', r['contrast'], metric))
            if p is None or not r['estimate'] or not p['estimate']:
                continue
            pts.append((float(p['estimate']) * SCALE[metric], float(r['estimate']) * SCALE[metric], r['dataset']))
        t.append({'source': 'fresh+prior', 'table': 'effects.csv', 'filters': {'split': 'test', 'metric': metric},
                  'matched_rows': len(pts)})
        lo = min(min(a, b) for a, b, _ in pts)
        hi = max(max(a, b) for a, b, _ in pts)
        pad = 0.08 * (hi - lo)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=MUTED, lw=0.6, zorder=0)
        for a, b, d in pts:
            ax.scatter(a, b, s=13, color=colors.get(d, INK), marker='o' if d in colors else '^',
                       edgecolor='white', lw=0.3, zorder=2)
        ax.set_xlim(lo - pad, hi + pad)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_aspect('equal')
        ax.set_xlabel('Prior estimate')
        ax.set_ylabel('Fresh estimate' if lab == 'a' else '')
        ax.set_title(label, loc='left', fontsize=6.8)
        ax.grid(color=GRID, lw=0.4)
        letter(ax, lab, x=-0.08)
    handles = [Line2D([], [], marker='o', ls='', color=c, ms=4, label=n) for n, c in
               [('Original factorial', BLUE), ('New English contexts', TEAL), ('1%/day controls', OCHRE),
                ]] + [Line2D([], [], marker='^', ls='', color=INK, ms=4, label='Model replications')]
    fig.legend(handles=handles, loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.06))
    save(fig, out, 'figS1_fresh_vs_prior', exported)


def fig_language(T, out, exported, trace):
    t = trace.setdefault('figS2_language_occasion', [])
    fig, axes = plt.subplots(1, 2, figsize=(COL2, 1.9), gridspec_kw={'wspace': 0.3})
    for ax, metric, title, lab, dp in [(axes[0], 'buy_now', 'Immediate implementation (pp)', 'a', 1),
                                        (axes[1], 'timing_days', 'Delay (days)', 'b', 2)]:
        grid = np.array([[float(T.one('language_festival', t, dataset=FULL, split='test', contrast='event_minus_neutral',
                                      metric=metric, language=lg, festival=fe)['estimate']) * SCALE[metric]
                          for fe in FESTS] for lg in LANGS])
        lim = max(abs(grid).max(), 1e-9)
        sns.heatmap(grid, ax=ax, cmap=DIVERGING if metric == 'timing_days' else DIVERGING.reversed(),
                    norm=TwoSlopeNorm(0, -lim, lim), annot=np.vectorize(lambda v: fmt(v, dp))(grid), fmt='',
                    annot_kws={'fontsize': 6.3}, cbar=False, linewidths=1.5, linecolor='white',
                    xticklabels=FEST, yticklabels=LANG)
        ax.set_yticklabels(LANG, rotation=0)
        ax.set_xticklabels(FEST, rotation=0)
        ax.tick_params(length=0)
        ax.set_title(title, loc='left')
        letter(ax, lab, x=-0.2)
    save(fig, out, 'figS2_language_occasion', exported)


def fig_transfer(T, P, out, exported, trace):
    t = trace.setdefault('figS3_transfer_scenarios', [])
    fig, axes = plt.subplots(1, 2, figsize=(COL2, 3.6), sharey=True, gridspec_kw={'wspace': 0.08})
    def scen(tab, ds, metric):
        return {r['scenario_id'] if 'scenario_id' in r else r['scenario']: float(r['estimate']) * SCALE[metric]
                for r in tab.rows('scenarios') if r['dataset'] == ds and r['split'] == 'test'
                and r['contrast'] == 'event_minus_neutral' and r['metric'] == metric and r['estimate']}
    fresh_b = scen(T, TRANSFER, 'buy_now')
    order = sorted(fresh_b, key=lambda k: fresh_b[k])
    for ax, metric, xlabel, lab in [(axes[0], 'buy_now', 'Immediate implementation contrast (pp)', 'a'),
                                    (axes[1], 'timing_days', 'Delay contrast (days)', 'b')]:
        f, p = scen(T, TRANSFER, metric), scen(P, PRIOR_ID[TRANSFER], metric)
        t.append({'source': 'fresh+prior', 'table': 'scenarios.csv', 'filters': {'dataset': TRANSFER, 'split': 'test',
                  'contrast': 'event_minus_neutral', 'metric': metric}, 'fresh_rows': len(f), 'prior_rows': len(p)})
        for y, k in enumerate(order):
            if k in p:
                ax.plot([p[k], f[k]], [y, y], color=GRID, lw=1.2, zorder=1)
                ax.scatter(p[k], y, s=16, facecolor='white', edgecolor=PRIOR, lw=0.8, zorder=2)
            ax.scatter(f[k], y, s=14, color=TEAL, zorder=3)
        zero(ax)
        ax.set_xlabel(xlabel)
        ax.grid(axis='x', color=GRID, lw=0.4)
        letter(ax, lab, x=-0.01 if lab == 'b' else -0.42)
    axes[0].set_yticks(range(len(order)), [o.replace('transfer_', '').replace('_', ' ') for o in order], fontsize=5.8)
    axes[0].set_ylim(len(order) - 0.5, -0.5)
    axes[0].tick_params(axis='y', length=0)
    handles = [Line2D([], [], marker='o', ls='', color=TEAL, ms=4, label='Fresh scenario mean'),
               Line2D([], [], marker='o', ls='', mfc='white', mec=PRIOR, ms=4.5, label='Prior scenario mean')]
    fig.legend(handles=handles, loc='upper center', ncol=2, bbox_to_anchor=(0.55, 1.03))
    save(fig, out, 'figS3_transfer_scenarios', exported)


def fig_finqa(T, P, out, exported, trace):
    t = trace.setdefault('figS4_finqa', [])
    fig, ax = plt.subplots(figsize=(COL1, 1.45))
    ids = [('v2-finqa-r38-20261105', '3.8 Flash'), ('v2-finqa-r35-20261105', '3.5 Flash'),
           ('v2-finqa-lite-20261105', '3.5 Flash-Lite')]
    for y, (ds, name) in enumerate(ids):
        r = T.one('finqa_summary', t, dataset=ds)
        p = P.one('finqa_summary', t, dataset=PRIOR_ID[ds])
        n, ok, ex = int(r['n_planned']), int(r['execution_correct']), int(r['n_execution_valid'])
        parts = [(ok, BLUE, 'Reference match'), (ex - ok, '#9DBBD3', 'Executable, no match'),
                 (n - ex, '#E2E5E7', 'Not executable / invalid')]
        left = 0
        for w, c, lab in parts:
            ax.barh(y, w, left=left, color=c, height=0.6, edgecolor='white', lw=1, label=lab if y == 0 else None)
            left += w
        ax.text(ok / 2, y, f'{ok}', ha='center', va='center', color='white', fontsize=6.3, fontweight='bold')
        ax.scatter(int(p['execution_correct']), y - 0.42, marker='v', s=14, color=PRIOR, zorder=4,
                   label='Prior matches' if y == 0 else None)
    ax.set_yticks(range(3), [i[1] for i in ids])
    ax.set_ylim(2.6, -0.8)
    ax.set_xlim(0, 200)
    ax.set_xlabel('FinQA items (of 200)')
    ax.tick_params(axis='y', length=0)
    ax.legend(loc='upper center', bbox_to_anchor=(0.45, 1.33), ncol=2, fontsize=5.8, handlelength=1.2)
    save(fig, out, 'figS4_finqa', exported)


def fig_sampling(T, P, out, exported, trace):
    t = trace.setdefault('figS5_sampling', [])
    fig, ax = plt.subplots(figsize=(COL1, 1.5))
    for y, (fid, pid, name, color, marker) in enumerate(MODELS):
        r = T.one('seed_summary', t, dataset=fid)
        p = P.one('seed_summary', t, dataset=pid)
        a, b = float(r['mean_absolute_neutral_seed_difference_pp']), float(r['mean_absolute_event_neutral_difference_pp'])
        pa, pb = float(p['mean_absolute_neutral_seed_difference_pp']), float(p['mean_absolute_event_neutral_difference_pp'])
        ax.plot([a, b], [y, y], color=color, lw=1.4, zorder=1)
        ax.scatter(a, y, s=22, facecolor='white', edgecolor=color, lw=1.1, marker=marker, zorder=3)
        ax.scatter(b, y, s=22, color=color, marker=marker, zorder=3)
        ax.scatter([pa, pb], [y + 0.3] * 2, s=8, color=PRIOR, marker='|', zorder=2)
        ax.annotate(f'{a:.1f} → {b:.1f}', (b, y), xytext=(5, -2), textcoords='offset points', fontsize=6)
    ax.set_yticks(range(3), [m[2] for m in MODELS])
    ax.set_ylim(2.7, -0.6)
    ax.set_xlim(0, 8.6)
    ax.set_xlabel('Mean absolute gold-allocation movement (pp)')
    ax.tick_params(axis='y', length=0)
    ax.grid(axis='x', color=GRID, lw=0.4)
    handles = [Line2D([], [], marker='o', ls='', mfc='white', mec=INK, ms=4, label='Repeat of identical ordinary-day prompt'),
               Line2D([], [], marker='o', ls='', color=INK, ms=4, label='Event − ordinary day'),
               Line2D([], [], marker='|', ls='', color=PRIOR, ms=5, label='Prior values')]
    ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 1.36), ncol=2, fontsize=5.8)
    save(fig, out, 'figS5_sampling', exported)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tables', default=str(FRESH / 'tables'))
    ap.add_argument('--prior', default=str(ROOT / 'research' / 'tables' / 'final'))
    ap.add_argument('--permission', default=str(FRESH / 'permission' / 'tables'))
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    style()
    T, P = Tables(args.tables, 'fresh'), Tables(args.prior, 'prior')
    exported, trace = [], {}
    fig_baselines(T, P, out, exported, trace)
    fig_observance(T, out, exported, trace)
    fig_models(T, P, out, exported, trace)
    fig_stability(T, P, out, exported, trace)
    fig_language(T, out, exported, trace)
    fig_transfer(T, P, out, exported, trace)
    fig_finqa(T, P, out, exported, trace)
    fig_sampling(T, P, out, exported, trace)
    perm = Path(args.permission)
    if (perm / 'levels.csv').exists():
        import plot_fresh_permission
        plot_fresh_permission.plot(Tables(perm, 'permission'), out, exported, trace, globals())
    sources = {'fresh': {k: v for k, v in T.used.items()}, 'prior': {k: v for k, v in P.used.items()}}
    (out / 'PLOT_DATA_TRACE.json').write_text(json.dumps({'scope': __doc__.strip(), 'source_table_sha256': sources,
                                                          'tables_root': {'fresh': str(Path(args.tables).resolve().relative_to(ROOT)) if Path(args.tables).resolve().is_relative_to(ROOT) else args.tables,
                                                                          'prior': 'research/tables/final',
                                                                          'permission': str(perm)},
                                                          'figures': trace}, indent=1) + '\n', encoding='utf-8')
    manifest = {p.name: sha(p) for p in exported}
    # TikZ design diagram (compiled separately with pdfLaTeX; SVG via pdftocairo, PNG via pdftoppm -r 300)
    for name in ('fig01_design.pdf', 'fig01_design.svg', 'fig01_design.png', 'source/fig01_design.tex'):
        if (out / name).exists():
            manifest[name] = sha(out / name)
    (out / 'FIGURE_MANIFEST.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8')
    print(len(exported), 'files exported')


if __name__ == '__main__':
    main()
