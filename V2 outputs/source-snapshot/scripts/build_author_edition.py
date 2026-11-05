"""Build the named-author paper from preserved reviewed text and native figures."""
import argparse
import json
from pathlib import Path
import re
import shutil
import textwrap

import fitz

from build_submission import compile_tex, inspect_pdf, numeric_sources, sha

ROOT = Path(__file__).resolve().parents[1]
AUTHORS = ['Arnav Panda', 'Amrit Lahari']
FOLDER = ROOT / 'research/authored'


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode())


def sources():
    original = ROOT / 'research/submission'
    FOLDER.mkdir(parents=True, exist_ok=True)
    generated = FOLDER / 'generated'
    generated.mkdir(exist_ok=True)
    for path in (original / 'generated').glob('*.tex'):
        shutil.copyfile(path, generated / path.name)
    for name in ['acl.sty', 'acl_natbib.bst', 'references.bib', 'ACL_TEMPLATE_SOURCE.json', 'ACL_TEMPLATE_README.md']:
        shutil.copyfile(original / name, FOLDER / name)
    transform = {}
    for name in ['manuscript.tex', 'supplement.tex']:
        source = original / name
        content = source.read_text(encoding='utf-8')
        assert content.count(r'\author{Anonymous submission}') == 1
        content = content.replace(r'\usepackage[review]{acl}', r'\usepackage[preprint]{acl}')
        content = content.replace('pdfauthor={Anonymous}', 'pdfauthor={Arnav Panda; Amrit Lahari}')
        content = content.replace(r'\author{Anonymous submission}', r'\author{Arnav Panda \and Amrit Lahari}')
        content = content.replace('../figures/final/', 'figures/')
        content = content.replace('Points summarize the same four inspected scenarios.', 'Cells summarize the same four inspected scenarios.')
        content = content.replace('Anonymous formatting and a successful build', 'Document formatting and a successful build')
        if name == 'manuscript.tex':
            marker = r'\section{Design and retained evidence}'
            assert marker in content
            diagram = r'''
Figure~\ref{fig:research-design} summarizes the matched comparison and aggregation.
\begin{figure*}[tbp]\centering
\includegraphics[width=\textwidth]{figures/13_study_design.pdf}
\caption{Matched experimental structure. Numerical economics and non-manipulated task factors agree within each pair. Valid paired output differences are averaged through repeats, templates, factorial cells and scenarios; unsuccessful outcomes remain in accounting and planned-roster bounds.}\label{fig:research-design}
\end{figure*}
'''
            content = content.replace(marker, marker + '\n' + diagram)
        else:
            marker = r'\section{Evidence traceability and collection history}'
            assert marker in content
            diagram = r'''
\begin{figure*}[tbp]\centering
\includegraphics[width=\textwidth]{figures/15_reproducibility_pipeline.pdf}
\caption{Scientific data lineage. Trial identities and file/content hashes connect planned prompts, observed responses, scores, weighted tables and displayed claims. Recorded failures remain visible, with incomplete outcomes contributing to planned-output support bounds.}\label{fig:research-lineage}
\end{figure*}
'''
            content = content.replace(marker, marker + '\n' + diagram)
        (FOLDER / name).write_text(content, encoding='utf-8', newline='\n')
        transform[name] = {'preserved_review_source_sha256': sha(source), 'author_source_sha256': sha(FOLDER / name)}
    write_json(FOLDER / 'AUTHORS.json', {'authors': AUTHORS, 'name_order': 'User supplied',
               'affiliations': None, 'emails': None, 'equal_contribution': None,
               'scope': 'Names and spelling supplied by the authors; no additional affiliation or contribution claims inferred.'})
    write_json(FOLDER / 'SOURCE_TRANSFORM.json', {'files': transform,
               'changes': ['ACL preprint option displays supplied names', 'Named PDF author metadata',
                           'New native vector figures', 'Matched design and data-lineage schematic insertions'],
               'scientific_numbers_or_observations_changed': False})


def figure_book():
    folder = FOLDER / 'figures'
    statistical = json.loads((folder / 'FIGURE_MANIFEST.json').read_text())
    previous = json.loads((ROOT / 'research/figures/final/PLOT_DATA_TRACE.json').read_text())
    current = json.loads((folder / 'PLOT_DATA_TRACE.json').read_text())
    if previous != current:
        raise ValueError('The research-edition plotted data selections changed')
    explanations = [
        ('00_graphical_abstract', 'Matched comparisons and financial permission', 'The original baseline comparison and the observant-client timing controls. Numerical values are read directly from frozen result tables. The controls concern Pitru Paksha on Gemini 3.8 Flash.'),
        ('13_study_design', 'Matched experimental design', 'Non-manipulated economic and task factors agree within pairs. The repeated-output, template, factorial-cell and scenario hierarchy remains descriptive. Failed outputs remain in planned-outcome accounting and bounds.'),
        ('14_baseline_comparison', 'Baseline information and immediate implementation', 'Percentage-point differences on the four previously inspected original scenarios. Ordinary-day and omitted-calendar states convey different information. Values are descriptive paired contrasts.'),
        ('15_reproducibility_pipeline', 'Scientific data lineage', 'Exact rosters, raw responses and statuses, scored endpoints, weighted tables and paper claims are connected by trial identities and SHA256 traces. Solid arrows show valid-output aggregation; dashed arrows show planned-output sensitivity bounds.')]
    entries = explanations + [(f['name'], f['name'][3:].replace('_', ' ').capitalize(), f['caption']) for f in statistical['figures']]
    book = fitz.open()
    audit = []
    for index, (name, title, caption) in enumerate(entries, 1):
        source = folder / (name + '.pdf')
        with fitz.open(source) as doc:
            if len(doc) != 1 or doc[0].get_images(full=True):
                raise ValueError('Research figures must be single-page native vectors: ' + name)
            if '<foreignObject' in (folder / (name + '.svg')).read_text(encoding='utf-8'):
                raise ValueError('HTML object in exported SVG: ' + name)
            rect = doc[0].rect
            width = min(504, rect.width)
            height = rect.height * width / rect.width
            lines = textwrap.wrap(caption, 98)
            capheight = 12 * len(lines) + 12
            page = book.new_page(width=595.28, height=76 + height + capheight + 30)
            page.insert_text((45.64, 30), title, fontname='hebo', fontsize=10.5)
            x = (page.rect.width - width) / 2
            page.show_pdf_page(fitz.Rect(x, 49, x + width, 49 + height), doc, 0)
            result = page.insert_textbox(fitz.Rect(45.64, 65 + height, 549.64, 65 + height + capheight),
                                        '\n'.join(lines), fontname='helv', fontsize=9, lineheight=1.25)
            if result < 0:
                raise ValueError('Figure-book caption overflow')
            page.insert_text((45.64, page.rect.height - 15), f'MAHURAT | Arnav Panda and Amrit Lahari | Figure {index} / 16', fontname='helv', fontsize=7)
            audit.append({'file': name + '.pdf', 'sha256': sha(source), 'embedded_raster_images': 0,
                          'native_renderer': 'TikZ/PGFPlots' if name in {r[0] for r in explanations} else 'Matplotlib/Seaborn'})
    book.set_metadata({'author': '; '.join(AUTHORS), 'title': 'MAHURAT: Research figures'})
    book.save(folder / 'Research_Figures.pdf', garbage=4, deflate=True)
    write_json(folder / 'RESEARCH_VECTOR_AUDIT.json', {'passed': True, 'figures': audit,
               'all_16_figures_native_vectors': True, 'html_or_browser_rendering': False,
               'plotted_data_selections_identical': True, 'figure_book_sha256': sha(folder / 'Research_Figures.pdf')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-compile', action='store_true')
    args = parser.parse_args()
    sources()
    figure_book()
    numbers = numeric_sources(FOLDER)
    out = ROOT / 'runs/author-edition/pages'
    out.mkdir(parents=True, exist_ok=True)
    documents = []
    for stem, job in [('manuscript', 'Mahurat_Manuscript'), ('supplement', 'Mahurat_Supplement')]:
        if not args.skip_compile:
            compile_tex(FOLDER, stem, job, out, None)
        with fitz.open(FOLDER / (job + '.pdf')) as document:
            if document.metadata['author'] != '; '.join(AUTHORS):
                raise ValueError('PDF authors do not match the supplied names')
            first = document[0].get_text()
            if not all(name in first for name in AUTHORS) or 'Anonymous' in first[:300]:
                raise ValueError('Title-page author line is missing')
        documents.append(inspect_pdf(FOLDER / (job + '.pdf'), out))
    aux = (FOLDER / 'Mahurat_Manuscript.aux').read_text(encoding='utf-8')
    label = re.search(r'\\newlabel\{lastmain\}\{\{[^}]*\}\{(\d+)\}', aux)
    if not label or int(label[1]) > 8:
        raise ValueError('Main content exceeds the eight-page budget')
    report = {'passed': True, 'authors': AUTHORS, 'main_text_pages': int(label[1]),
              'numeric_sources': numbers, 'documents': documents,
              'native_vector_figures': json.loads((FOLDER / 'figures/RESEARCH_VECTOR_AUDIT.json').read_text()),
              'sources': {str(p.relative_to(FOLDER)).replace('\\', '/'): sha(p) for p in FOLDER.rglob('*') if p.is_file() and p.suffix in {'.tex', '.bib', '.sty', '.bst', '.dat'}},
              'preserved_anonymous_edition': 'research/submission/',
              'scope': 'Named author line, same frozen numeric evidence, native research figures, document geometry and page budget. Rendered pages still require actual visual inspection.'}
    write_json(FOLDER / 'BUILD_VALIDATION.json', report)
    print(json.dumps({'passed': True, 'authors': AUTHORS, 'main_text_pages': int(label[1]),
                      'documents': [{k: d[k] for k in ['file', 'page_count', 'sha256']} for d in documents]}, indent=2))


if __name__ == '__main__':
    main()
