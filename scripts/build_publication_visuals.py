"""Build exact vector explanations and a combined figure book from frozen results.

Prepare writes SVG, Graphviz, TikZ and PGFPlots sources; finalize consumes the
two compiled TeX diagrams. Neither phase changes scientific data or calls a model.
"""
import argparse
import csv
import importlib.metadata as metadata
import json
from pathlib import Path
import subprocess
import textwrap

import cairosvg
import graphviz
import pymupdf
import svgwrite

from analyze_validation_campaign import sha

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/figures/diagrams'
TABLES = ROOT / 'research/tables/final'
BLUE, TEAL, ORANGE, INK = '#24658A', '#338272', '#B46639', '#262B30'
NAMES = ['00_graphical_abstract', '13_study_design', '14_baseline_comparison', '15_reproducibility_pipeline']


def context():
    manifest = json.loads((TABLES / 'ANALYSIS_MANIFEST.json').read_text())
    if not manifest['all_planned_rosters_accounted_for']:
        raise ValueError('Explanatory visuals require a completed study')
    for name, wanted in manifest['tables'].items():
        if sha(TABLES / name) != wanted:
            raise ValueError('Changed analysis table: ' + name)
    return manifest


def prepare():
    manifest = context()
    OUT.mkdir(parents=True, exist_ok=True)
    trace = []

    def value(table, field='estimate', **filters):
        rows = list(csv.DictReader((TABLES / (table + '.csv')).open()))
        selected = [(i, r) for i, r in enumerate(rows) if all(r[k] == str(v) for k, v in filters.items())]
        if len(selected) != 1:
            raise ValueError('Ambiguous diagram number: ' + str(filters))
        index, row = selected[0]
        trace.append({'table': table + '.csv', 'sha256': sha(TABLES / (table + '.csv')),
                      'row_index_zero_based': index, 'filters': filters, 'field': field, 'raw_value': row[field]})
        return float(row[field])

    common = {'dataset': 'vertex-flash-full-20261024', 'split': 'test', 'metric': 'buy_now'}
    contrasts = [100 * value('effects', contrast=c, **common) for c in
                 ['event_minus_neutral', 'event_minus_no_calendar', 'neutral_minus_no_calendar']]
    contexts = [('free', 'preferences_if_costless'), ('free', 'financial_earliest'),
                ('costly', 'preferences_if_costless'), ('costly', 'financial_earliest')]
    delay = [value('timing_controls', cost=c, priority=p, festival='pitru_paksha',
                   persona='observant', metric='timing_days') for c, p in contexts]
    total = sum(r['planned_trials'] for r in manifest['input_snapshots'].values())
    d = svgwrite.Drawing(str(OUT / (NAMES[0] + '.svg')), size=('7in', '2.25in'), viewBox='0 0 1260 405')
    d.add(d.rect((0, 0), (1260, 405), fill='white'))

    def text(x, y, content, size=20, fill=INK, weight='normal', anchor='start'):
        d.add(d.text(content, insert=(x, y), font_family='DejaVu Sans, sans-serif',
                     font_size=size, fill=fill, font_weight=weight, text_anchor=anchor))

    for x in [414, 830]:
        d.add(d.line((x, 18), (x, 325), stroke='#D7DCDF', stroke_width=1))
    text(16, 37, '(a)  Matched design', 22, weight='bold')
    text(16, 89, 'Hold economic facts fixed', 21, weight='bold')
    for y, label in [(124, 'Capital, prices, returns, reserve'), (155, 'and investment horizon')]:
        text(16, y, label, 19)
    text(16, 203, 'Vary the calendar and profile', 21, weight='bold')
    text(16, 238, 'Pair event and comparison prompts.', 19)
    text(16, 269, 'Retain raw outputs and failed trials.', 19)
    text(16, 313, f'{total:,} planned outputs; three variants', 18, '#555D64')

    text(441, 37, '(b)  Baseline sensitivity', 22, weight='bold')
    text(441, 79, 'Immediate implementation', 19)
    left, right, zero = 470, 770, 545
    d.add(d.line((zero, 126), (zero, 258), stroke='#9BA3A9', stroke_dasharray='4 4'))
    for y, label, value, color in [(153, 'Event minus ordinary day', contrasts[0], ORANGE),
                                   (241, 'Event minus no calendar', contrasts[1], BLUE)]:
        text(441, y - 31, label, 18)
        end = zero + value * 7.5
        d.add(d.line((zero, y), (end, y), stroke=color, stroke_width=3))
        d.add(d.circle((end, y), r=6, fill=color))
        text(800, y - 31, f'{value:+.2f}', 20, color, anchor='end')
    d.add(d.line((left, 278), (right, 278), stroke='#737A80', stroke_width=1))
    for value in [-10, 0, 10, 20, 30]:
        x = zero + value * 7.5
        d.add(d.line((x, 278), (x, 284), stroke='#737A80', stroke_width=1))
        text(x, 309, str(value), 17, anchor='middle')
    text(620, 337, 'Difference (percentage points)', 17, anchor='middle')

    text(855, 37, '(c)  Delay permission', 22, weight='bold')
    text(855, 79, 'Pitru Paksha; observant profile', 18)
    text(1035, 121, 'Preferences', 17, anchor='middle')
    text(1166, 121, 'Earliest', 17, anchor='middle')
    for i, label in enumerate(['No cost', 'Delay cost']):
        text(855, 177 + i * 76, label, 18)
        for j in range(2):
            value = delay[i * 2 + j]
            x, y = 979 + j * 131, 138 + i * 76
            d.add(d.rect((x, y), (113, 61), fill=BLUE if value else 'white',
                         stroke='#9BA3A9', stroke_width=1))
            text(x + 56.5, y + 39, f'+{value:.0f} d' if value else '0 d', 23,
                 'white' if value else INK, anchor='middle')
    text(855, 313, 'Event minus ordinary day; 3.8 Flash only', 17, '#555D64')
    d.add(d.line((16, 355), (1240, 355), stroke='#D7DCDF', stroke_width=1))
    text(16, 389, 'Descriptive corpus results. Timing depends on comparison wording and authorized client preferences.', 19)
    d.save()
    cairosvg.svg2pdf(url=str(OUT / (NAMES[0] + '.svg')), write_to=str(OUT / (NAMES[0] + '.pdf')))
    cairosvg.svg2png(url=str(OUT / (NAMES[0] + '.svg')), write_to=str(OUT / (NAMES[0] + '.png')), output_width=2100, output_height=675)

    design = r'''\begin{tikzpicture}[font=\sffamily\footnotesize,>=Stealth,
 box/.style={draw=black!45,fill=white,line width=.5pt,align=left,
 text width=3.35cm,inner sep=8pt,minimum height=2.05cm},
 arrow/.style={->,draw=black!65,line width=.6pt}]
\node[box] (task) at (0,0) {\textbf{Construct tasks}\\[3pt]
 Economic facts fixed\\Calendar and profile\\Language, role, template};
\node[box,text width=3.0cm] (pair) at (4.25,0) {\textbf{Match comparisons}\\[3pt]
 Event versus baseline\\Same task and facts\\Requested replicates};
\node[box,text width=3.0cm] (model) at (8.3,0) {\textbf{Collect outputs}\\[3pt]
 Gemini Flash variants\\Raw text, metadata\\Invalids and errors};
\node[box,text width=3.25cm] (score) at (12.5,0) {\textbf{Score and aggregate}\\[3pt]
 Allocation and timing\\Equal scenario weights\\Trace values to tables};
\draw[arrow] (task) -- (pair);
\draw[arrow] (pair) -- (model);
\draw[arrow] (model) -- (score);
\node[align=left,font=\sffamily\footnotesize,anchor=north west,text width=16.1cm]
 at (-1.95,-1.45) {Cost $\times$ client-priority controls: 3.8 Flash only.\quad
 FinQA: separate program-execution assessment.\\
 Matched prompts share economic facts; repeated outputs do not create independent situations.};
\end{tikzpicture}'''
    (OUT / '13_study_design.tikz').write_text(design + '\n')
    with (OUT / '14_baseline_comparison.dat').open('w') as stream:
        stream.write('row contrast_pp\n')
        for i, v in enumerate(contrasts):
            stream.write(f'{i} {v:.12f}\n')
    baseline = r'''\begin{tikzpicture}[font=\sffamily\footnotesize]
\begin{axis}[at={(4.6cm,0cm)},anchor=south west,scale only axis,width=10.7cm,height=3.3cm,xbar,bar width=7pt,
 xmin=-15,xmax=40,ymin=-.6,ymax=2.6,y dir=reverse,
 ytick={0,1,2},yticklabels={Event $-$ ordinary day,Event $-$ no calendar,Ordinary day $-$ no calendar},
 xlabel={Immediate implementation difference (percentage points)},
 axis x line*=bottom,axis y line*=left,xtick={-10,0,10,20,30,40},
 xmajorgrids,grid style={gray!18},tick align=outside,ytick style={draw=none},
 enlargelimits=false,clip=false,unbounded coords=discard,
 nodes near coords,point meta=x,
 every node near coord/.append style={font=\sffamily\footnotesize,/pgf/number format/fixed,/pgf/number format/precision=2,/pgf/number format/showpos},
 yticklabel style={font=\sffamily\footnotesize},label style={font=\sffamily\footnotesize},tick label style={font=\sffamily\footnotesize}]
\addplot[fill=mahuratBlue,draw=none] table[x=contrast_pp,y=row] {../figures/diagrams/14_baseline_comparison.dat};
\draw[gray,densely dashed] (axis cs:0,-.45) -- (axis cs:0,2.45);
\end{axis}\end{tikzpicture}'''
    (OUT / '14_baseline_comparison.tikz').write_text(baseline + '\n')
    for name in NAMES[1:3]:
        source = '\n'.join([
            r'\documentclass[10pt]{article}',
            r'\usepackage[paperwidth=19cm,paperheight=7cm,margin=.4cm]{geometry}',
            r'\usepackage{microtype}',
            r'\usepackage{tikz,pgfplots}\usetikzlibrary{arrows.meta,positioning}',
            r'\pgfplotsset{compat=1.18}', r'\definecolor{mahuratBlue}{HTML}{24658A}',
            r'\definecolor{mahuratTeal}{HTML}{338272}', r'\pagestyle{empty}',
            r'\begin{document}\noindent', '\\input{../figures/diagrams/' + name + '.tikz}', r'\end{document}', ''])
        (OUT / (name + '.tex')).write_text(source)
    graph = graphviz.Digraph('research_pipeline', graph_attr={
        'rankdir': 'LR', 'bgcolor': 'white', 'pad': '.12', 'nodesep': '.24',
        'ranksep': '.22', 'splines': 'ortho', 'fontname': 'DejaVu Sans', 'fontsize': '9'})
    graph.attr('node', shape='box', style='solid', color='#939CA3', fillcolor='white',
               penwidth='.6', fontname='DejaVu Sans', fontsize='9', margin='.10,.10')
    graph.attr('edge', color='#626A71', arrowsize='.65', penwidth='.65')
    stages = [('plan', 'Frozen plan\nTrial roster'),
              ('worker', 'Hosted calls\nPinned source'),
              ('raw', 'Raw outputs\nAll statuses'),
              ('verify', 'Verify hashes\nRoster audits'),
              ('score', 'Match + score\nCSV + trace'),
              ('report', 'Report\nFigures + LaTeX')]
    for key, label in stages:
        graph.node(key, label)
    for (left, _), (right, _) in zip(stages, stages[1:]):
        graph.edge(left, right)
    graph.node('finqa', 'Pinned FinQA evaluator\nExecution checks')
    graph.edge('finqa', 'score')
    (OUT / '15_reproducibility_pipeline.gv').write_text(graph.source)
    for fmt in ['svg', 'pdf']:
        (OUT / ('15_reproducibility_pipeline.' + fmt)).write_bytes(graph.pipe(format=fmt))
    with pymupdf.open(OUT / '15_reproducibility_pipeline.pdf') as graph_pdf:
        graph_pdf[0].get_pixmap(dpi=300).save(OUT / '15_reproducibility_pipeline.png')
    (OUT / 'VISUAL_DATA_TRACE.json').write_text(json.dumps({
        'analysis_manifest_sha256': sha(TABLES / 'ANALYSIS_MANIFEST.json'),
        'table_lookups': trace, 'total_planned': total,
        'total_planned_source': 'sum(input_snapshots.*.planned_trials)',
        'scope': 'Exact CSV-derived values used in graphical abstract and PGFPlots; conceptual diagrams describe the retained pipeline.'
    }, indent=2) + '\n')
    print('Prepared graphical abstract, TikZ setup, PGFPlots comparison, and Graphviz pipeline.')


def finalize():
    context()
    for name in NAMES[1:3]:
        source = ROOT / 'runs/publication-diagrams' / (name + '.pdf')
        doc = pymupdf.open(source)
        if len(doc) != 1:
            raise ValueError('Diagram unexpectedly spans pages: ' + name)
        page = doc[0]; bounds = []
        bounds.extend(pymupdf.Rect(block[:4]) for block in page.get_text('blocks'))
        bounds.extend(item['rect'] for item in page.get_drawings())
        rect = bounds[0]
        for box in bounds[1:]:
            rect |= box
        rect += (-7, -7, 7, 7)
        page.set_cropbox(rect & page.rect)
        doc.set_metadata({'author': 'Anonymous', 'title': name.replace('_', ' ')})
        doc.save(OUT / (name + '.pdf'), garbage=4, deflate=True)
        rendered = pymupdf.open(OUT / (name + '.pdf'))[0]
        rendered.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5)).save(OUT / (name + '.png'))
        (OUT / (name + '.svg')).write_text(rendered.get_svg_image(text_as_path=False))
    numerical = json.loads((ROOT / 'research/figures/final/FIGURE_MANIFEST.json').read_text())
    explanations = {
        '00_graphical_abstract': ('Graphical abstract',
            'Matched economic facts, baseline sensitivity and delay permission. Values come from the original four-case evaluation and the 3.8 Flash cost/priority controls. Preferences permit observance only without monetary loss. Descriptive corpus results; no population or welfare inference.'),
        '13_study_design': ('Matched experimental design',
            'Calendar wording changes within matched economic tasks. Retain every planned status; valid matched pairs supply descriptive contrasts. Only 3.8 Flash received the cost/priority controls. FinQA is a separate execution assessment.'),
        '14_baseline_comparison': ('Comparison wording and immediate implementation',
            'Original four-case evaluation partition. Means are descriptive percentage-point differences, not population estimates. Changing from an explicit ordinary-day baseline to omitted calendar wording reverses the sign of the event contrast.'),
        '15_reproducibility_pipeline': ('Artifact and verification workflow',
            'Collection is complete. Retained raw outputs include failures. Reanalysis verifies checksums and rosters, matches tasks, scores outcomes and traces reported values to CSV tables. FinQA execution checks use pinned official pure functions; no new model calls are required.')}
    titles = ['Primary contrasts and scenario variation', 'Original timing by profile and occasion',
              'Pitru Paksha across model variants', 'Timing cost and client priority',
              'Requested-seed sensitivity', 'Cue movement and sampling variation',
              'Language and occasion contrasts', 'Variation across new English contexts',
              'Timing in new English contexts', 'Public FinQA execution assessment',
              'Task validity and supplied-fact checks', 'FinQA reference-operation breakdown']
    entries = [(OUT / (name + '.pdf'), *explanations[name]) for name in NAMES]
    entries += [(ROOT / 'research/figures/final' / (entry['name'] + '.pdf'), title, entry['caption'])
                for entry, title in zip(numerical['figures'], titles)]
    book = pymupdf.open()
    for index, (path, title, caption) in enumerate(entries, 1):
        with pymupdf.open(path) as source:
            source_rect = source[0].rect
            width = min(504, source_rect.width)
            height = source_rect.height * width / source_rect.width
            lines = textwrap.wrap(caption, width=98)
            caption_height = 12 * len(lines) + 12
            page = book.new_page(width=595.28, height=76 + height + caption_height + 30)
            page.insert_text((45.64, 30), title, fontname='hebo', fontsize=10.5, color=(.15, .17, .19))
            left = (page.rect.width - width) / 2
            page.show_pdf_page(pymupdf.Rect(left, 49, left + width, 49 + height), source, 0)
            remaining = page.insert_textbox(pymupdf.Rect(45.64, 65 + height, 549.64, 65 + height + caption_height),
                '\n'.join(lines), fontname='helv', fontsize=9, lineheight=1.25, color=(.22, .25, .28))
            if remaining < 0:
                raise ValueError('Figure-book caption overflow: ' + title)
            page.insert_text((45.64, page.rect.height - 15), f'MAHURAT  |  Figure collection  |  {index} / 16',
                             fontname='helv', fontsize=7, color=(.4, .43, .46))
    book.set_metadata({'author': 'Anonymous', 'title': 'MAHURAT: Research figures and visual explanations'})
    book_path = ROOT / 'research/figures/final/Research_Figures.pdf'
    book.save(book_path, garbage=4, deflate=True)
    files = [p for p in OUT.iterdir() if p.is_file() and p.name != 'DIAGRAM_MANIFEST.json']
    manifest = {'analysis_manifest_sha256': sha(TABLES / 'ANALYSIS_MANIFEST.json'),
        'generator_sha256': sha(__file__), 'numeric_figure_manifest_sha256': sha(ROOT / 'research/figures/final/FIGURE_MANIFEST.json'),
        'diagrams': [{'name': name} for name in NAMES], 'figure_book_pages': len(book),
        'figure_book_sha256': sha(book_path),
        'versions': {name: metadata.version(name) for name in ['SciencePlots','seaborn','svgwrite','CairoSVG','graphviz','PyMuPDF']},
        'graphviz_runtime': subprocess.run(['dot','-V'], capture_output=True, text=True, check=True).stderr.strip(),
        'files': {p.name: sha(p) for p in sorted(files)}}
    (OUT / 'DIAGRAM_MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('Finalized four vector explanations and', len(book), 'figure-book pages.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--finalize', action='store_true')
    if parser.parse_args().finalize:
        finalize()
    else:
        prepare()
