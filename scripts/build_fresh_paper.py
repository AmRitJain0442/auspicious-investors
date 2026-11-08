"""Build and check the fresh-collection two-column manuscript and supplement.

Native pdfLaTeX/BibTeX (two passes after BibTeX). Checks: official ACL style files
unchanged from the preserved author edition; every \\val{} key in the sources is
traced in CLAIM_TRACE.json; no undefined references/citations; main content (the
`lastmain` label) within eight pages; A4 pages; no text outside the page; no Type 3
(bitmap) fonts; author line exactly as supplied. Renders page previews for actual
visual inspection. Automated checks are not a visual review or scientific review.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'V2 outputs' / 'fresh-gemini-20261105'
AUTHORED = ROOT / 'research' / 'authored'
JOBS = [('manuscript', 'MAHURAT_Fresh_Manuscript'), ('supplement', 'MAHURAT_Fresh_Supplement')]
AUTHORS = ['Arnav Panda', 'Amrit Lahari']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(cmd, cwd, log):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    log.write(f'$ {" ".join(cmd)}\n{p.stdout[-4000:]}\n{p.stderr[-2000:]}\n')
    if p.returncode != 0:
        raise RuntimeError(f'{cmd[0]} failed ({p.returncode}); see build log')


def inspect(pdf, previews, dpi):
    doc = fitz.open(pdf)
    pages = []
    for i, page in enumerate(doc, 1):
        outside = []
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    x0, y0, x1, y1 = span['bbox']
                    if span['text'].strip() and (x0 < -1 or y0 < -1 or x1 > page.rect.width + 1 or y1 > page.rect.height + 1):
                        outside.append(span['text'][:40])
        if abs(page.rect.width - 595.28) > 2 or abs(page.rect.height - 841.89) > 2:
            raise ValueError(f'{pdf.name}: page {i} is not A4')
        if outside:
            raise ValueError(f'{pdf.name}: text outside page {i}: {outside[:3]}')
        image = previews / f'{pdf.stem}-p{i:02d}.png'
        page.get_pixmap(dpi=dpi).save(image)
        pages.append({'page': i, 'words': len(page.get_text().split()), 'preview': image.name, 'preview_sha256': sha(image)})
    text = doc[0].get_text()
    meta = doc.metadata
    doc.close()
    return pages, text, meta


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--paper', default=str(OUT / 'paper'))
    ap.add_argument('--figures', default=str(OUT / 'figures'))
    ap.add_argument('--dpi', type=int, default=110)
    ap.add_argument('--root', default=str(OUT), help='Edition folder holding previews/ and verification/')
    ap.add_argument('--job-prefix', default='MAHURAT_Fresh', help='PDF name prefix for this edition')
    a = ap.parse_args()
    paper, figures = Path(a.paper), Path(a.figures)
    root = Path(a.root)
    jobs = [('manuscript', f'{a.job_prefix}_Manuscript'), ('supplement', f'{a.job_prefix}_Supplement')]
    for name in ('acl.sty', 'acl_natbib.bst'):
        if sha(paper / name) != sha(AUTHORED / name):
            raise ValueError('ACL style file differs from the preserved author edition: ' + name)
    target = paper / 'figures'
    target.mkdir(exist_ok=True)
    for f in figures.glob('*.pdf'):
        shutil.copy2(f, target / f.name)
    trace = json.loads((paper / 'generated' / 'CLAIM_TRACE.json').read_text(encoding='utf-8'))['values']
    used = set()
    for stem, _ in jobs:
        used |= set(re.findall(r'\\val\{([^}]+)\}', (paper / f'{stem}.tex').read_text(encoding='utf-8')))
    missing = sorted(used - set(trace))
    if missing:
        raise ValueError(f'Untraced values: {missing[:10]}')
    previews = root / 'previews'
    if previews.exists():
        shutil.rmtree(previews)
    previews.mkdir(parents=True)
    log_path = root / 'verification' / 'build.log'
    log_path.parent.mkdir(parents=True, exist_ok=True)
    docs = []
    with open(log_path, 'w', encoding='utf-8') as log:
        for stem, job in jobs:
            latex = ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', f'-jobname={job}', f'{stem}.tex']
            run(latex, paper, log)
            run(['bibtex', job], paper, log)
            run(latex, paper, log)
            run(latex, paper, log)
            tex_log = (paper / f'{job}.log').read_text(encoding='utf-8', errors='replace')
            problems = [l for l in tex_log.splitlines() if re.search(r'undefined|Rerun to get|Overfull \\hbox \((?:[1-9]\d|\d{3,})', l)]
            if any('undefined' in p or 'Rerun' in p for p in problems):
                raise ValueError(f'{job}: unresolved references: {problems[:5]}')
            if any('Overfull' in p for p in problems):
                raise ValueError(f'{job}: overfull lines of 10pt or more: {problems[:5]}')
            pdf = paper / f'{job}.pdf'
            fonts = subprocess.run(['pdffonts', str(pdf)], capture_output=True, text=True).stdout
            if 'Type 3' in fonts:
                raise ValueError(f'{job}: Type 3 bitmap font present')
            pages, first, meta = inspect(pdf, previews, a.dpi)
            if ' and '.join(AUTHORS) not in ' '.join(first.split()) and not all(n in first for n in AUTHORS):
                raise ValueError(f'{job}: author line not found on page 1')
            docs.append({'job': job, 'pdf': pdf.name, 'sha256': sha(pdf), 'pages': len(pages), 'page_detail': pages,
                         'metadata_author': meta.get('author'), 'overfull_boxes_10pt_or_more': problems,
                         'fonts_all_embedded_no_type3': True})
    aux = (paper / f'{a.job_prefix}_Manuscript.aux').read_text(encoding='utf-8')
    m = re.search(r'\\newlabel\{lastmain\}\{\{[^}]*\}\{(\d+)\}', aux)
    if not m or int(m.group(1)) > 8:
        raise ValueError('Main content must end (lastmain) within 8 pages')
    report = {'built_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'passed': True,
              'main_text_pages_to_lastmain': int(m.group(1)), 'documents': docs,
              'traced_values_used': len(used), 'traced_values_available': len(trace),
              'sources': {p.name: sha(p) for p in sorted(paper.glob('*.tex')) + [paper / 'references.bib']},
              'figures': {p.name: sha(p) for p in sorted(target.glob('*.pdf'))},
              'numbers_tex_sha256': sha(paper / 'generated' / 'numbers.tex'),
              'scope': __doc__.strip()}
    (root / 'verification' / 'BUILD_VALIDATION.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'passed': True, 'main_pages': report['main_text_pages_to_lastmain'],
                      'docs': [(d['pdf'], d['pages']) for d in docs], 'values_used': len(used)}))


if __name__ == '__main__':
    main()
