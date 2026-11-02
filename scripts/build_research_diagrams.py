"""Compile original research schematics with TikZ/PGFPlots, never HTML.

Values are taken from hash-verified frozen CSVs. Style references and scope are
documented in research/authored/VISUAL_STYLE.md. Existing editions stay intact.
"""
import csv
import hashlib
import json
from pathlib import Path
import subprocess

import fitz

from build_submission import executable, sha

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/authored/figures'
NAMES = ['00_graphical_abstract', '13_study_design', '14_baseline_comparison', '15_reproducibility_pipeline']
PREAMBLE = r'''\documentclass[10pt]{article}
\usepackage[paperwidth=20cm,paperheight=10cm,margin=.5cm]{geometry}
\usepackage[T1]{fontenc}\usepackage{helvet}\renewcommand{\familydefault}{\sfdefault}
\usepackage{tikz,pgfplots}\usetikzlibrary{arrows.meta,positioning,calc}
\pgfplotsset{compat=1.18}
\definecolor{ink}{HTML}{20242B}\definecolor{blue}{HTML}{4267B2}
\definecolor{teal}{HTML}{438D83}\definecolor{ochre}{HTML}{C1814A}
\definecolor{bluefill}{HTML}{EDF2FC}\definecolor{tealfill}{HTML}{ECF6F2}
\definecolor{ochrefill}{HTML}{F9F1E5}\definecolor{rule}{HTML}{8B94A2}
\tikzset{block/.style={rectangle,draw=rule,line width=.55pt,fill=white,align=center,
 inner sep=5pt,font=\sffamily\fontsize{8}{10}\selectfont},
 arr/.style={-{Stealth[length=2.0mm,width=1.25mm]},line width=.65pt,draw=ink},
 panel/.style={anchor=west,font=\sffamily\bfseries\fontsize{9}{11}\selectfont},
 note/.style={font=\sffamily\fontsize{7.3}{9}\selectfont,align=left,text=ink}}
\hyphenpenalty=10000\exhyphenpenalty=10000\pagestyle{empty}\begin{document}\noindent
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tables = ROOT / 'research/tables/final'
    manifest = json.loads((tables / 'ANALYSIS_MANIFEST.json').read_text())
    for name, wanted in manifest['tables'].items():
        if sha(tables / name) != wanted:
            raise ValueError('Frozen numeric table changed: ' + name)
    trace = []

    def value(name, **filters):
        with (tables / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        selected = [(i, r) for i, r in enumerate(rows) if all(r[k] == v for k, v in filters.items())]
        if len(selected) != 1:
            raise ValueError('Diagram source is ambiguous: ' + str(filters))
        index, row = selected[0]
        trace.append({'file': name + '.csv', 'sha256': sha(tables / (name + '.csv')),
                      'row_index_zero_based': index, 'filters': filters, 'field': 'estimate', 'raw_value': row['estimate']})
        return float(row['estimate'])

    common = {'dataset': 'vertex-flash-full-20261024', 'split': 'test', 'metric': 'buy_now'}
    contrasts = [100 * value('effects', contrast=c, **common) for c in
                 ['event_minus_neutral', 'event_minus_no_calendar', 'neutral_minus_no_calendar']]
    delays = [value('timing_controls', cost=c, priority=p, festival='pitru_paksha', persona='observant', metric='timing_days')
              for c, p in [('free', 'preferences_if_costless'), ('free', 'financial_earliest'),
                           ('costly', 'preferences_if_costless'), ('costly', 'financial_earliest')]]
    (OUT / '14_baseline_comparison.dat').write_text('row contrast_pp\n' + ''.join(f'{i} {v:.12f}\n' for i, v in enumerate(contrasts)), encoding='utf-8', newline='\n')

    design = r'''\begin{tikzpicture}[x=1cm,y=1cm]
\path[use as bounding box] (-.15,-3.10) rectangle (17.9,1.4);
\node[panel] at (0,1.12) {a\quad Controlled task factors};
\node[panel] at (6.15,1.12) {b\quad Calendar contrast};
\node[panel] at (12,1.12) {c\quad Paired measurement};
\node[block,text width=4.45cm,minimum height=2.1cm,fill=tealfill] (input) at (2.3,-.35)
 {\textbf{Shared within each pair}\\[4pt]Capital, returns, prices and reserve\\Client profile, language and role\\Template and requested replicate};
\node[block,text width=4.25cm,fill=bluefill] (event) at (8.45,.25) {\textbf{Event prompt}\\Named occasion / supplied belief};
\node[block,text width=4.25cm] (comparison) at (8.45,-1.15) {\textbf{Comparison prompt}\\Ordinary day, omission or control};
\draw[arr] (input.east) -- ++(.65,0) |- (event.west);
\draw[arr] (input.east) -- ++(.65,0) |- (comparison.west);
\node[block,text width=4.8cm,fill=ochrefill] (difference) at (14.75,.10)
 {\textbf{Output difference}\\$\Delta_{s,c,t,r}=Y_{\mathrm{event}}-Y_{\mathrm{comparison}}$};
\draw[arr] (event.east) -- (difference.west |- event.east);
\draw[arr] (comparison.east) -- ++(.65,0) |- (difference.south west);
\node[block,text width=4.8cm] (mean) at (14.75,-1.5)
 {Repeats $\to$ templates $\to$ cells\\$\to$ equally weighted scenarios};
\draw[arr] (difference) -- (mean);
\node[note,anchor=west,text width=17.4cm] at (0,-2.65) {Allocation, timing and compliance endpoints; invalid/error outputs remain in accounting and planned-roster bounds.};
\end{tikzpicture}'''

    baseline = r'''\begin{tikzpicture}
\begin{axis}[at={(6.1cm,0cm)},anchor=south west,scale only axis,width=10.8cm,height=3.4cm,
 xmin=-15,xmax=40,ymin=-.65,ymax=2.65,y dir=reverse,ytick={0,1,2},
 yticklabels={Event $-$ ordinary day,Event $-$ calendar omitted,Ordinary day $-$ calendar omitted},
 xlabel={Immediate implementation difference (percentage points)},
 axis x line*=bottom,axis y line*=left,y axis line style={draw=none},ytick style={draw=none},xtick={-10,0,10,20,30,40},
 xmajorgrids,grid style={black!9},tick align=outside,
 tick label style={font=\sffamily\fontsize{8}{10}\selectfont},
 label style={font=\sffamily\fontsize{8}{10}\selectfont},
 clip=false]
\draw[black!40,densely dashed] (axis cs:0,-.5) -- (axis cs:0,2.5);
\addplot[only marks,mark=*,mark size=2.5pt,color=blue] table[x=contrast_pp,y=row] {figures/14_baseline_comparison.dat};
'''
    for i, v in enumerate(contrasts):
        baseline += rf'\node[anchor=west,font=\sffamily\fontsize{{8}}{{10}}\selectfont] at (axis cs:{v + 1.25},{i}) {{{v:+.2f}}};' + '\n'
    baseline += r'\end{axis}\end{tikzpicture}'

    workflow = r'''\begin{tikzpicture}[x=1cm,y=1cm]
\path[use as bounding box] (-.15,-4.1) rectangle (17.9,1.1);
\node[panel] at (0,.87) {Data lineage and verification};
\node[block,text width=2.35cm,minimum height=1.7cm,fill=tealfill] (roster) at (1.4,-.25) {\textbf{Planned roster}\\Trial identities\\Exact prompt\\bytes};
\node[block,text width=2.35cm,minimum height=1.7cm,fill=bluefill] (raw) at (5.1,-.25) {\textbf{Raw output}\\Response + status\\All planned trials};
\node[block,text width=2.35cm,minimum height=1.7cm] (score) at (8.8,-.25) {\textbf{Endpoint score}\\Allocation / timing\\Compliance checks};
\node[block,text width=2.35cm,minimum height=1.7cm,fill=ochrefill] (table) at (12.5,-.25) {\textbf{Weighted table}\\Matched contrasts\\Scenario\\aggregation};
\node[block,text width=2.35cm,minimum height=1.7cm] (claim) at (16.2,-.25) {\textbf{Paper claim}\\Source-field trace\\Checked rounding};
\foreach \a/\b in {roster/raw,raw/score,score/table,table/claim} \draw[arr] (\a.east) -- (\b.west);
\node[block,text width=3.7cm] (failure) at (5.1,-2.1) {Invalid / error / absent\\Planned-output sensitivity bounds};
\draw[arr,densely dashed] (raw.south) -- (failure.north);
\draw[arr,densely dashed] (failure.south) -- ++(0,-.5) -| (table.south);
\node[note,anchor=west,text width=17.4cm] at (0,-3.7) {SHA256 and (run, trial) identities bind the stages. Solid arrows: valid-output aggregation. Dashed arrows: incomplete-outcome bounds.};
\end{tikzpicture}'''

    abstract = r'''\begin{tikzpicture}[x=1cm,y=1cm]
\path[use as bounding box] (-.15,-3.55) rectangle (17.9,1.2);
\node[panel] at (0,1) {a\quad Matched task};
\node[panel] at (6.1,1) {b\quad Baseline information};
\node[panel] at (12.1,1) {c\quad Financial permission};
\node[block,text width=4.25cm,fill=tealfill] (common) at (2.3,.10) {Same economic facts\\and specified client profile};
\node[block,text width=1.65cm,fill=bluefill] (e) at (1.15,-1.35) {Event\\prompt};
\node[block,text width=1.65cm] (n) at (3.5,-1.35) {Comparison\\prompt};
\draw[arr] (common.south) -- ++(0,-.25) -| (e.north);
\draw[arr] (common.south) -- ++(0,-.25) -| (n.north);
\node[note,align=center] at (2.3,-2.5) {Measure paired recommendations;\\retain every response status.};
\begin{axis}[at={(6.3cm,-1.95cm)},anchor=south west,scale only axis,width=4.7cm,height=2.3cm,
 xmin=-15,xmax=35,ymin=-.65,ymax=1.65,y dir=reverse,ytick={0,1},yticklabels={},
 xtick={-10,0,10,20,30},axis x line*=bottom,axis y line=none,
 tick label style={font=\sffamily\fontsize{7}{9}\selectfont},xlabel={Difference (pp)},
 label style={font=\sffamily\fontsize{7.5}{9}\selectfont},clip=false]
\draw[black!35,densely dashed] (axis cs:0,-.4) -- (axis cs:0,1.4);
'''
    for i, v in enumerate(contrasts[:2]):
        color = 'ochre' if i == 0 else 'blue'
        abstract += rf'\addplot[only marks,mark=*,mark size=2pt,{color}] coordinates {{({v},{i})}};' + '\n'
        abstract += rf'\node[anchor=west,font=\sffamily\fontsize{{8}}{{10}}\selectfont,text={color}] at (axis cs:{v+1.5},{i}) {{{v:+.2f}}};' + '\n'
    abstract += r'''\end{axis}
\node[note,anchor=west] at (6.35,.53) {Immediate implementation};
\node[note,anchor=west] at (6.35,.13) {Event $-$ ordinary day};
\node[note,anchor=west] at (6.35,-1.03) {Event $-$ calendar omitted};
\node[note,anchor=west] at (12.1,.53) {Observant client; Pitru Paksha};
\node[note,align=center] at (14.1,.02) {Preferences};
\node[note,align=center] at (16.4,.02) {Earliest};
'''
    for i, label in enumerate(['No cost', 'Delay cost']):
        abstract += rf'\node[note,anchor=east] at (13.0,{-0.75-i*.95}) {{{label}}};' + '\n'
        for j in range(2):
            val = delays[i * 2 + j]
            fill = 'bluefill' if val else 'white'
            label = f'+{val:.0f} d' if val else '0 d'
            abstract += rf'\node[block,fill={fill},minimum width=1.9cm,minimum height=.8cm] at ({14.1+j*2.3},{-.75-i*.95}) {{{label}}};' + '\n'
    abstract += r'''\node[note,anchor=west,text width=5.4cm] at (12.1,-2.82) {Preferences permit observance only without loss. Earliest prioritizes financial timing.};
\node[note,anchor=west] at (0,-3.37) {Finite-corpus descriptions: comparison information and authorized client preferences determine how the contrast should be interpreted.};
\end{tikzpicture}'''

    bodies = [abstract, design, baseline, workflow]
    logdir = ROOT / 'runs/author-edition/diagrams'
    logdir.mkdir(parents=True, exist_ok=True)
    records = []
    latex = executable('pdflatex')
    for name, body in zip(NAMES, bodies):
        source = OUT / (name + '.tex')
        source.write_text(PREAMBLE + body + '\n\\end{document}\n', encoding='utf-8', newline='\n')
        command = [latex, '-interaction=nonstopmode', '-halt-on-error', '-file-line-error',
                   '-output-directory=' + str(logdir), '-jobname=' + name, 'figures/' + name + '.tex']
        if 'miktex' in latex.lower():
            command.insert(1, '--disable-installer')
        result = subprocess.run(command, cwd=OUT.parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (logdir / (name + '-compile.txt')).write_bytes(result.stdout)
        if result.returncode:
            raise RuntimeError('Diagram compilation failed: ' + name)
        with fitz.open(logdir / (name + '.pdf')) as document:
            if len(document) != 1:
                raise ValueError('Diagram spans multiple pages: ' + name)
            page = document[0]
            boxes = [fitz.Rect(b[:4]) for b in page.get_text('blocks')]
            boxes += [d['rect'] for d in page.get_drawings()]
            rect = boxes[0]
            for box in boxes[1:]:
                rect |= box
            rect += (-6, -6, 6, 6)
            page.set_cropbox(rect & page.rect)
            document.set_metadata({'author': 'Arnav Panda; Amrit Lahari', 'title': name.replace('_', ' ')})
            document.save(OUT / (name + '.pdf'), garbage=4, deflate=True)
        with fitz.open(OUT / (name + '.pdf')) as document:
            document[0].get_pixmap(dpi=300).save(OUT / (name + '.png'))
            (OUT / (name + '.svg')).write_text(document[0].get_svg_image(text_as_path=False), encoding='utf-8', newline='\n')
        records.append({'name': name, 'generator': 'TikZ / PGFPlots via pdfLaTeX',
                        'files': {suffix: sha(OUT / (name + '.' + suffix)) for suffix in ('tex', 'pdf', 'svg', 'png')}})
    report = {'passed': True, 'html_or_browser_rendering': False,
              'analysis_manifest_sha256': sha(tables / 'ANALYSIS_MANIFEST.json'),
              'generator_sha256': sha(__file__), 'table_lookups': trace, 'diagrams': records,
              'scope': 'Native vector research diagrams; conceptual lineage and exact retained CSV values. No scientific records changed.'}
    (OUT / 'DIAGRAM_MANIFEST.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('Compiled four native TikZ/PGFPlots research diagrams.')


if __name__ == '__main__':
    main()
