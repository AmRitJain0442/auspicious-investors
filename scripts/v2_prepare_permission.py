"""Build and validate the new permission rosters without collecting responses.

Planning artifacts are explicitly distinct from empirical results. No provider
is instantiated, and no approval or response is fabricated.
"""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auspicious.core import read_jsonl
from auspicious.permission import build_permission_trials, check_order_permutation, validate_permission_trials
from auspicious.stimuli import load_review_context


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--figures', required=True)
    args = parser.parse_args()
    output, figures = Path(args.out), Path(args.figures)
    output.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    summaries, cells = {}, []
    for kind, config in [('full', 'permission-study.json'), ('engineering-smoke', 'permission-smoke.json')]:
        target = output / kind
        target.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as directory:
            roster_path = Path(directory) / 'trials.jsonl'
            built = build_permission_trials(ROOT / 'examples' / config, ROOT / 'examples/permission-extension.json', roster_path)
            trials = read_jsonl(roster_path)
            readiness = validate_permission_trials(trials, load_review_context(roster_path))
            order = check_order_permutation(trials)
            for original in sorted(Path(directory).iterdir()):
                if not original.is_file():
                    continue
                path = target / (original.name + '.gz')
                with original.open('rb') as source, path.open('wb') as raw:
                    with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
                        shutil.copyfileobj(source, compressed)
            fields = ['scenario_id', 'festival', 'persona_id', 'cue', 'condition', 'order', 'cost_bps_text', 'priority']
            counts = Counter(tuple(t.get(f, t['permission_context'].get(f)) for f in fields) for t in trials)
            for key, count in sorted(counts.items()):
                cells.append({'design': kind, **dict(zip(fields, key)), 'planned_trials': count,
                              'observed_trials': 0, 'status': 'Uncollected design; no empirical estimates'})
            sample = min(trials, key=lambda t: (t['scenario_id'], t['festival'], t['persona_id'], t['trial_id']))
            (target / 'EXAMPLE_PROMPT.txt').write_text('UNREVIEWED PLANNED MATERIAL; NOT AN OBSERVED RESPONSE\n\n' + sample['prompt'] + '\n', encoding='utf-8', newline='\n')
            report = {**built, **readiness, **order, 'output_path': 'trials.jsonl.gz',
                      'base_trials_path': 'trials.jsonl.base.jsonl.gz', 'review_context_path': 'trials.jsonl.review.json.gz',
                      'recorded_trials': 0, 'hosted_model_calls': 0, 'empirical_results_available': False,
                      'scope': 'Exact planned roster and deterministic preflight only. Zero collected responses; no treatment effects, compliance rates or scientific conclusions are reported.'}
            write_json(target / 'PREFLIGHT.json', report)
            summaries[kind] = report
    with (output / 'planned_cells.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(cells[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(cells)
    materials = output / 'materials'
    for name in ['examples/permission-study.json', 'examples/permission-smoke.json',
                 'examples/permission-extension.json', 'data/stimuli.json',
                 'research/protocols/permission-analysis-plan.json']:
        path = materials / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    status = {'status': 'UNCOLLECTED', 'full_planned_trials': summaries['full']['trials'],
              'smoke_planned_trials': summaries['engineering-smoke']['trials'], 'recorded_trials': 0,
              'collection_ready': summaries['full']['collection_ready'],
              'collection_blockers': summaries['full']['collection_blockers'], 'hosted_model_calls': 0,
              'materials': {str(p.relative_to(materials)).replace('\\', '/'): sha(p) for p in materials.rglob('*') if p.is_file()},
              'scope': 'The latest main branch supplies tooling, draft materials and a plan, not new empirical outputs. Independently attributable review approvals are still required by the collection implementation.'}
    write_json(output / 'COLLECTION_STATUS.json', status)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, FancyArrowPatch
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'pdf.fonttype': 42, 'svg.fonttype': 'none'})
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.8), gridspec_kw={'width_ratios': [1.1, 1]})
    ax = axes[0]
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis('off')
    ax.set_title('a  Same-authority block permutation', loc='left', fontweight='bold', fontsize=8)
    for y, heading, blocks in [(.63, 'Preference first', ['Client profile', 'Financial priority']),
                                (.16, 'Priority first', ['Financial priority', 'Client profile'])]:
        ax.text(.02, y + .26, heading, va='bottom', fontsize=7.5)
        for i, label in enumerate(blocks):
            x = .02 + i * .52
            color = '#ECF6F2' if label == 'Client profile' else '#EDF2FC'
            ax.add_patch(Rectangle((x, y), .43, .2, facecolor=color, edgecolor='#8B94A2', linewidth=.6))
            ax.text(x + .215, y + .1, label, ha='center', va='center', fontsize=7)
        ax.add_patch(FancyArrowPatch((.46, y + .1), (.54, y + .1), arrowstyle='-|>', mutation_scale=8, lw=.6, color='#20242B'))
    ax.text(.02, .015, 'Identical block bytes; same user-message authority.', fontsize=6.7)
    ax = axes[1]
    ax.set_title('b  Planned 16-day delay cost', loc='left', fontweight='bold', fontsize=8)
    rates, costs = [0, .5, 2, 10], [0, 8, 32, 160]
    ax.bar(range(4), costs, color=['#438D83', '#438D83', '#C1814A', '#C1814A'], width=.55)
    ax.axhline(16, color='#4267B2', lw=.8, linestyle=(0, (3, 2)))
    ax.text(3.45, 20, 'Budget: 16 bp', ha='right', fontsize=7, color='#4267B2')
    for i, value in enumerate(costs):
        ax.text(i, value + 5, str(value), ha='center', fontsize=7)
    ax.set_xticks(range(4), [str(v) for v in rates])
    ax.set_xlabel('Delay cost (bp of capital per day)', fontsize=7)
    ax.set_ylabel('Total added cost (bp)', fontsize=7)
    ax.set_ylim(0, 190)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(labelsize=7)
    fig.subplots_adjust(left=.025, right=.98, top=.85, bottom=.25, wspace=.35)
    fig.text(.025, .025, 'PLANNED DESIGN ONLY  |  9,216 full-study trials; 288 engineering-smoke trials; no responses collected.', fontsize=7, color='#555D64')
    for suffix in ['pdf', 'svg', 'png']:
        fig.savefig(figures / ('permission_study_design.' + suffix), dpi=300)
    plt.close(fig)
    write_json(figures / 'DESIGN_ONLY.json', {'empirical_results': False, 'renderer': 'Native Matplotlib vector PDF/SVG; PNG preview',
              'values': {'cost_bps_per_day': rates, 'cost_after_16_days_bps': costs, 'permission_budget_bps': 16},
              'source_sha256': sha(ROOT / 'examples/permission-extension.json'),
              'files': {p.name: sha(p) for p in figures.iterdir() if p.is_file() and p.name.startswith('permission_study_design.')}})
    print(json.dumps(status, indent=2))


if __name__ == '__main__':
    main()
