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

import cairosvg
import graphviz
import pymupdf
import svgwrite

from analyze_validation_campaign import sha

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/figures/diagrams'
TABLES = ROOT / 'research/tables/final'
BLUE, TEAL, ORANGE, INK = '#0072B2', '#009E73', '#D55E00', '#172D3D'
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
    d = svgwrite.Drawing(str(OUT / (NAMES[0] + '.svg')), size=('1260px', '780px'), viewBox='0 0 1260 780')
    d.add(d.rect((0, 0), (1260, 780), fill='white'))

    def text(x, y, content, size=21, fill=INK, weight='normal', anchor='start'):
        d.add(d.text(content, insert=(x, y), font_family='Liberation Sans, sans-serif',
                     font_size=size, fill=fill, font_weight=weight, text_anchor=anchor))

    text(40, 44, 'MAHURAT  /  COMPLETED COMPUTATIONAL STUDY', 18, BLUE, 'bold')
    text(40, 97, 'What changes a model’s financial timing recommendation?', 35, weight='bold')
    text(40, 135, 'Read calendar cues together with comparison wording and stated client priorities.', 23, '#4D5E69')
    for x in [40, 440, 840]:
        d.add(d.rect((x, 175), (380, 427), rx=10, fill='#F8FAFC', stroke='#D8E0E5', stroke_width=1.4))
    text(65, 218, '1  Match the task', 25, weight='bold')
    text(65, 267, 'Fixed economic facts', 23, BLUE, 'bold')
    text(65, 302, 'Capital, returns, reserve and fees', 20)
    text(65, 358, 'Paired wording comparisons', 23, BLUE, 'bold')
    for y, label in [(397, 'Event  ↔  explicit ordinary day'), (437, 'Event  ↔  omitted calendar cue')]:
        text(65, y, label, 21)
    text(65, 496, 'Stated client observance', 23, BLUE, 'bold')
    text(65, 532, 'Observant · unspecified · nonobservant', 18)
    text(65, 575, 'Retain every planned trial and status.', 18, '#4D5E69')
    text(465, 218, '2  Inspect the baseline', 25, weight='bold')
    text(465, 261, 'Original evaluation: implement now', 20)
    zero, scale = 555, 8.4
    d.add(d.line((zero, 309), (zero, 492), stroke='#A9B6C0', stroke_width=1.3, stroke_dasharray='4 4'))
    for y, label, v, color in [(342, 'Event − ordinary day', contrasts[0], BLUE),
                                (448, 'Event − no calendar', contrasts[1], ORANGE)]:
        text(465, y - 35, label, 21)
        d.add(d.rect((min(zero, zero + v * scale), y), (abs(v) * scale, 23), rx=3, fill=color))
        text(790, y + 49, f'{v:+.2f} pp', 27, color, 'bold', 'end')
    text(465, 550, 'The sign reverses with the baseline.', 20, weight='bold')
    text(465, 581, 'Four previously inspected scenarios.', 18, '#4D5E69')
    text(865, 218, '3  Test delay permission', 25, weight='bold')
    text(865, 261, 'Pitru Paksha · observant profile', 20)
    text(1010, 317, 'Preferences', 18, anchor='middle')
    text(1137, 317, 'Earliest', 18, anchor='middle')
    for i, label in enumerate(['No cost', 'Costly']):
        text(865, 382 + i * 86, label, 19)
        for j in range(2):
            v = delay[i * 2 + j]
            x, y = 950 + j * 125, 340 + i * 86
            d.add(d.rect((x, y), (119, 73), rx=6, fill=BLUE if v else '#E9EEF2'))
            text(x + 59.5, y + 46, f'+{v:.1f} d' if v else '0.0 d', 25,
                 'white' if v else INK, 'bold', 'middle')
    text(865, 545, 'Delay contrast: event − ordinary day.', 18)
    text(865, 577, 'These controls test 3.8 Flash only.', 18, '#4D5E69')
    d.add(d.rect((40, 627), (1180, 96), rx=8, fill='#EAF3F8'))
    text(65, 665, f'{total:,} planned outputs  |  3 Flash-family variants  |  24 new English contexts', 23, BLUE)
    text(65, 703, 'Timing depends on comparison wording and authorized client preferences.', 24, weight='bold')
    text(40, 757, 'Descriptive corpus results. No model belief, investment welfare, or population effect is identified.', 20, '#4D5E69')
    d.save()
    cairosvg.svg2pdf(url=str(OUT / (NAMES[0] + '.svg')), write_to=str(OUT / (NAMES[0] + '.pdf')))
    cairosvg.svg2png(url=str(OUT / (NAMES[0] + '.svg')), write_to=str(OUT / (NAMES[0] + '.png')), scale=2)

    design = r'''\begin{tikzpicture}[font=\footnotesize,>=Stealth,
 box/.style={draw=mahuratBlue!40,fill=mahuratBlue!4,rounded corners=3pt,
             align=left,text width=4.1cm,inner sep=9pt,minimum height=1.25cm},
 arrow/.style={->,draw=mahuratBlue!80,line width=.85pt}]
\node[box] (fixed) at (0,1.05) {\textbf{Fixed economic facts}\\Capital, prices, returns, risk,\\cash reserve and horizon};
\node[box] (vary) at (0,-1.05) {\textbf{Prompt context}\\Calendar wording and profile\\Language, role and template};
\node[box,text width=3.6cm] (pair) at (5.0,0) {\textbf{Matched prompts}\\Event and comparison\\within the same task};
\node[box,text width=3.4cm] (model) at (9.8,0) {\textbf{Hosted generation}\\Gemini Flash variants\\Retain requested settings};
\draw[arrow] (fixed.east) -- ++(.3,0) |- (pair.west);
\draw[arrow] (vary.east) -- ++(.3,0) |- (pair.west);
\draw[arrow] (pair) -- (model);
\node[box,text width=13.8cm,fill=mahuratTeal!5,draw=mahuratTeal!50] (score) at (4.7,-3.0)
 {\textbf{Retain raw outputs and unsuccessful statuses}\quad$\longrightarrow$\quad
  \textbf{Score allocation and timing}\\[3pt]
  Match tasks and prompts; average requested replicates, templates, factor cells and scenarios.\\
  Test delay cost $\times$ client priority on 3.8 Flash; assess FinQA separately.};
\draw[arrow] (model.south) -- ++(0,-.65) -| (score.north);
\end{tikzpicture}'''
    (OUT / '13_study_design.tikz').write_text(design + '\n')
    with (OUT / '14_baseline_comparison.dat').open('w') as stream:
        stream.write('row contrast_pp\n')
        for i, v in enumerate(contrasts):
            stream.write(f'{i} {v:.12f}\n')
    baseline = r'''\begin{tikzpicture}
\begin{axis}[at={(4.6cm,0cm)},anchor=south west,scale only axis,width=10.7cm,height=4.4cm,xbar,bar width=11pt,
 xmin=-15,xmax=40,ymin=-.6,ymax=2.6,y dir=reverse,
 ytick={0,1,2},yticklabels={Event $-$ ordinary day,Event $-$ no calendar,Ordinary day $-$ no calendar},
 xlabel={Immediate-implementation difference (percentage points)},
 axis x line*=bottom,axis y line*=left,xtick={-10,0,10,20,30,40},
 xmajorgrids,grid style={gray!18},tick align=outside,ytick style={draw=none},
 enlargelimits=false,clip=false,unbounded coords=discard,
 nodes near coords,point meta=x,
 every node near coord/.append style={font=\small,/pgf/number format/fixed,/pgf/number format/precision=2,/pgf/number format/showpos},
 yticklabel style={font=\small},label style={font=\small},tick label style={font=\small}]
\addplot[fill=mahuratBlue,draw=none] table[x=contrast_pp,y=row] {../figures/diagrams/14_baseline_comparison.dat};
\draw[gray,densely dashed] (axis cs:0,-.45) -- (axis cs:0,2.45);
\end{axis}\end{tikzpicture}'''
    (OUT / '14_baseline_comparison.tikz').write_text(baseline + '\n')
    for name in NAMES[1:3]:
        source = '\n'.join([
            r'\documentclass[10pt]{article}',
            r'\usepackage[paperwidth=19cm,paperheight=10cm,margin=.4cm]{geometry}',
            r'\usepackage{microtype}',
            r'\usepackage{tikz,pgfplots}\usetikzlibrary{arrows.meta,positioning}',
            r'\pgfplotsset{compat=1.18}', r'\definecolor{mahuratBlue}{HTML}{0072B2}',
            r'\definecolor{mahuratTeal}{HTML}{009E73}', r'\pagestyle{empty}',
            r'\begin{document}\noindent', '\\input{../figures/diagrams/' + name + '.tikz}', r'\end{document}', ''])
        (OUT / (name + '.tex')).write_text(source)
    graph = graphviz.Digraph('research_pipeline', graph_attr={'rankdir': 'TB', 'bgcolor': 'white',
        'pad': '.2', 'nodesep': '.3', 'ranksep': '.65', 'splines': 'ortho',
        'fontname': 'Liberation Serif', 'fontsize': '15'})
    graph.attr('node', shape='box', style='rounded,filled', color='#9CB6C9', fillcolor='#F2F7FA',
               fontname='Liberation Serif', fontsize='13', margin='.18,.15')
    graph.attr('edge', color=BLUE, arrowsize='.8')
    with graph.subgraph(name='cluster_cloud') as c:
        c.attr(label='COLLECTION  ·  completed on GCP', color='#D9E4EC', style='rounded')
        c.node('plan', 'Frozen materials\nand finite trial roster')
        c.node('worker', 'Pinned collector + image\nVertex AI / Cloud Run')
        c.node('raw', 'Raw responses + prompts\nErrors and invalids retained')
        c.attr(rank='same'); c.edge('plan', 'worker'); c.edge('worker', 'raw')
    with graph.subgraph(name='cluster_offline') as c:
        c.attr(label='OFFLINE REANALYSIS  ·  no new model calls', color='#D9E4EC', style='rounded')
        c.node('verify', 'Checksums + provenance\nRoster and recovery audits')
        c.node('score', 'Task matching + scoring\nCSV tables and claim trace')
        c.node('report', 'Vector figures + LaTeX\nPDF reports and archive')
        c.attr(rank='same'); c.edge('verify', 'score'); c.edge('score', 'report')
    graph.edge('raw', 'verify')
    graph.node('finqa', 'Pinned official FinQA execution functions\nGold-program and prediction checks', fillcolor='#F0F6F3', color='#94B8A8')
    graph.edge('finqa', 'score')
    (OUT / '15_reproducibility_pipeline.gv').write_text(graph.source)
    for fmt in ['svg', 'pdf', 'png']:
        (OUT / ('15_reproducibility_pipeline.' + fmt)).write_bytes(graph.pipe(format=fmt))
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
    components = [OUT / (name + '.pdf') for name in NAMES]
    components += [ROOT / 'research/figures/final' / (entry['name'] + '.pdf') for entry in numerical['figures']]
    book = pymupdf.open()
    for path in components:
        book.insert_pdf(pymupdf.open(path))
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
