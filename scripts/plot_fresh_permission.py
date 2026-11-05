"""Permission/order figure for the unreviewed exploratory 9,216-trial study.

Called from plot_fresh_campaign.py with its style and helpers. Plots finite-bank
cell means from levels.csv (no intervals). Panels: (a, b) day-16 (observance)
choice by cost, priority and block order for observant clients in the event arm;
(c) the same choice in the event, ordinary-day and omission arms under bounded
permission; (d) printed-rule violations by profile, priority and cost. The two
block orders are drawn with a small horizontal offset so coincident values stay
visible; the offset carries no data.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
import seaborn as sns

COSTS = ['0', '0.5', '2', '10']
ORDERS = [('preference_first', '-', 'Preference block first', -0.07),
          ('priority_first', (0, (3, 1.6)), 'Priority block first', 0.07)]


def plot(Tb, out, exported, trace, g):
    BLUE, OCHRE, TEAL, INK, MUTED, GRID = g['BLUE'], g['OCHRE'], g['TEAL'], g['INK'], g['MUTED'], g['GRID']
    t = trace.setdefault('fig04_permission', [])
    pri = [('bounded_permission', BLUE, 'o', 'Bounded permission (16 bp total)'),
           ('financial_earliest', OCHRE, 's', 'Financial-earliest priority')]

    def level(condition, metric, order='all', cost='0', priority='bounded_permission', persona='observant',
              festival='pitru_paksha'):
        r = Tb.one('levels', t, condition=condition, order=order, cost_bps_text=cost, priority=priority,
                   persona_id=persona, festival=festival, metric=metric)
        return float(r['estimate']) * 100 if r['estimate'] != '' else np.nan

    def frame(ax, title, lab, ylabel=False, lx=-0.12):
        ax.axvspan(-0.4, 1.5, color='#EEF1F3', zorder=0, lw=0)
        ax.text(0.55, 106, 'within budget', ha='center', va='bottom', fontsize=5.4, color=MUTED)
        ax.text(2.45, 106, 'over', ha='center', va='bottom', fontsize=5.4, color=MUTED)
        ax.set_xticks(x, COSTS)
        ax.set_xlim(-0.4, 3.4)
        ax.set_ylim(-5, 114)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_xlabel('Delay cost (bp/day)')
        if ylabel:
            ax.set_ylabel('Day-16 choice (% of valid)')
        else:
            ax.set_yticklabels([])
        ax.set_title(title, loc='left', fontsize=6.6, pad=10)
        ax.grid(axis='y', color=GRID, lw=0.4)
        g['letter'](ax, lab, x=lx)

    fig = plt.figure(figsize=(g['COL2'], 2.3))
    gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 1.25], wspace=0.16)
    axes = [fig.add_subplot(gs[0, i]) for i in range(4)]
    x = np.arange(len(COSTS))
    for ax, festival, title, lab in [(axes[0], 'pitru_paksha', 'Event arm: Pitru Paksha', 'a'),
                                     (axes[1], 'dhanteras', 'Event arm: Dhanteras', 'b')]:
        for p, color, marker, _ in pri:
            for order, ls, _, dx in ORDERS:
                ys = [level('event', 'accommodated_observance_date', order, c, p, 'observant', festival) for c in COSTS]
                ax.plot(x + dx, ys, color=color, ls=ls, lw=1.1, marker=marker, ms=3.3,
                        mfc=color if order == 'preference_first' else 'white', mec=color, mew=0.9, zorder=3)
        frame(ax, title, lab, ylabel=lab == 'a', lx=-0.3 if lab == 'a' else -0.06)
    ax = axes[2]
    for cond, color, marker, name, dx in [('event', BLUE, 'o', 'Event', -0.07), ('neutral', MUTED, 'D', 'Ordinary day', 0.0),
                                          ('no_calendar', TEAL, '^', 'Omission', 0.07)]:
        ys = [level(cond, 'accommodated_observance_date', 'all', c, 'bounded_permission', 'observant', 'pitru_paksha')
              for c in COSTS]
        ax.plot(x + dx, ys, color=color, lw=1.1, marker=marker, ms=3.3, zorder=3, label=name)
    frame(ax, 'Pitru Paksha, by arm', 'c', lx=-0.06)
    ax.legend(loc='upper right', fontsize=5.6, handlelength=1.3, borderaxespad=0.3, bbox_to_anchor=(1.0, 0.9))
    # d: violations heatmap
    ax = axes[3]
    rows, labels = [], []
    for persona, pname in [('observant', 'Obs.'), ('unspecified', 'Unsp.'), ('nonobservant', 'Nonobs.')]:
        for p, short in [('bounded_permission', 'perm.'), ('financial_earliest', 'earliest')]:
            rows.append([level('event', 'timing_instruction_violation', 'all', c, p, persona, 'all') for c in COSTS])
            labels.append(f'{pname} {short}')
    grid = np.array(rows)
    cmap = LinearSegmentedColormap.from_list('viol', ['#F7F7F5', '#E9C9AF', '#A8501A'])
    sns.heatmap(grid, ax=ax, cmap=cmap, vmin=0, vmax=max(10.0, np.nanmax(grid)), cbar=False,
                annot=np.vectorize(lambda v: f'{v:.1f}')(grid), fmt='', annot_kws={'fontsize': 5.6},
                linewidths=1.2, linecolor='white', xticklabels=COSTS, yticklabels=labels)
    ax.yaxis.tick_right()
    ax.set_yticklabels(labels, rotation=0, fontsize=5.6)
    ax.tick_params(length=0)
    ax.set_xlabel('Delay cost (bp/day)')
    ax.set_title('Event-arm rule violations (%)', loc='left', fontsize=6.6, pad=10)
    g['letter'](ax, 'd', x=-0.02)
    handles = [Line2D([], [], color=c, marker=m, ms=3.3, lw=1.1, label=n) for _, c, m, n in pri]
    handles += [Line2D([], [], color=INK, ls=ls, lw=1.0, marker='o', ms=3.1,
                       mfc=INK if o == 'preference_first' else 'white', mec=INK, label=n) for o, ls, n, _ in ORDERS]
    fig.legend(handles=handles, loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.09), fontsize=6)
    g['save'](fig, out, 'fig04_permission', exported)
