"""Build and check the anonymous ACL-format paper without changing frozen evidence.

Run with a Python containing PyMuPDF and Pillow and a pdfLaTeX/BibTeX installation.
Compilation and numeric-source checks are separate from scientific/visual review.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def numeric_sources(folder):
    """Check every used macro against its exact retained CSV/manifest source."""
    generated = ROOT / 'research/paper/generated'
    analysis = ROOT / 'research/tables/final'
    trace_path = generated / 'CLAIM_TRACE.json'
    trace = json.loads(trace_path.read_text(encoding='utf-8'))
    manifest_path = analysis / 'ANALYSIS_MANIFEST.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if trace['analysis_manifest_sha256'] != sha(manifest_path):
        raise ValueError('Frozen claim trace no longer matches analysis manifest')
    definitions = dict(re.findall(r'\\csname result@([^\\]+)\\endcsname\{([^}]+)\}',
                                  (generated / 'numbers.tex').read_text(encoding='utf-8')))
    used = set()
    for path in folder.rglob('*.tex'):
        used.update(re.findall(r'\\val\{([^}]+)\}', path.read_text(encoding='utf-8')))
    missing = used - trace['values'].keys()
    if missing:
        raise ValueError(f'Undefined numeric macros: {sorted(missing)}')
    cached = {}
    for key in sorted(used):
        entry = trace['values'][key]
        source = entry['source']
        path = analysis / source['file']
        if sha(path) != source['sha256']:
            raise ValueError(f'Changed numeric source for {key}')
        if path.suffix == '.csv':
            if path.name not in cached:
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    cached[path.name] = list(csv.DictReader(stream))
            row = cached[path.name][source['row_index_zero_based']]
            if any(row[k] != str(v) for k, v in source['filters'].items()):
                raise ValueError(f'Changed row identity for {key}')
            value = row[source['field']]
        else:
            def pointer(path):
                node = manifest
                for part in path.strip('/').split('/'):
                    if part not in node and 'default_when_absent' in source:
                        return source['default_when_absent']
                    node = node[part]
                return node
            value = (sum(pointer(p) for p in source['json_pointers'])
                     if source.get('operation') == 'sum' else pointer(source['json_pointer']))
        if float(value) != float(entry['raw_value']):
            raise ValueError(f'Changed estimate for {key}')
        display = format(float(value) * entry['scale'],
                         ('+' if entry['signed'] else '') + (',' if entry['decimals'] == 0 else '')
                         + '.' + str(entry['decimals']) + 'f')
        if float(display.replace(',', '')) == 0:
            display = display.lstrip('+-')
        if display != entry['display'] or definitions.get(key) != display:
            raise ValueError(f'Changed numeric formatting for {key}')
    evidence = ROOT / 'research/review-response/evidence'
    verification = json.loads((evidence / 'REANALYSIS_VERIFICATION.json').read_text(encoding='utf-8'))
    generated_tables = verification['generated_submission_tables']
    for name, binding in generated_tables.items():
        if sha(folder / 'generated' / name) != binding['sha256']:
            raise ValueError(f'Changed generated submission table: {name}')
        if sha(evidence / binding['source_file']) != binding['source_sha256']:
            raise ValueError(f'Changed generated table source: {name}')
    return {'used_numeric_macros': len(used), 'keys': sorted(used),
            'claim_trace_sha256': sha(trace_path), 'analysis_manifest_sha256': sha(manifest_path),
            'generated_submission_tables': generated_tables}


def executable(name, tex_bin=None):
    candidate = Path(tex_bin) / (name + ('.exe' if os.name == 'nt' else '')) if tex_bin else None
    if candidate and candidate.is_file():
        return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    if os.name == 'nt':
        candidate = Path(os.environ['LOCALAPPDATA']) / 'Programs/MiKTeX/miktex/bin/x64' / (name + '.exe')
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError(f'{name} not found; supply --tex-bin')


def compile_tex(folder, stem, job, out, tex_bin):
    latex, bibtex = executable('pdflatex', tex_bin), executable('bibtex', tex_bin)
    def run(command, label):
        result = subprocess.run(command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = out / (job + '-' + label + '.txt')
        log.write_bytes(result.stdout)
        if result.returncode:
            raise RuntimeError(f'{job} {label} failed; inspect {log}')
    command = [latex, '-interaction=nonstopmode', '-halt-on-error', '-file-line-error', '-jobname=' + job, stem + '.tex']
    if 'miktex' in latex.lower():
        command.insert(1, '--disable-installer')
    run(command, 'latex-1')
    run([bibtex, job], 'bibtex')
    run(command, 'latex-2')
    run(command, 'latex-3')
    log_text = (folder / (job + '.log')).read_text(encoding='utf-8', errors='replace')
    problems = [line for line in log_text.splitlines() if re.search(
        r'Overfull \\[hv]box|Missing character|undefined|multiply defined|^!', line)]
    if problems:
        raise ValueError(f'{job} has unresolved typesetting issues: ' + '\n'.join(problems))


def inspect_pdf(path, out):
    import fitz
    from PIL import Image, ImageDraw
    document = fitz.open(path)
    pages, thumbs = [], []
    forbidden = re.compile(r'(?i)(?:C:[/\\]Users[/\\]|/home/amrit|amritjain0442|sudopanda2610|pipinstallarnavs|mahurat-research-20261022|@pilani\.)')
    metadata = document.metadata
    if forbidden.search(json.dumps(metadata)):
        raise ValueError('Identifying PDF metadata')
    for index, page in enumerate(document, 1):
        text = page.get_text()
        if forbidden.search(text):
            raise ValueError(f'Identifying text in {path.name} page {index}')
        links = [link.get('uri', '') for link in page.get_links()]
        if any(forbidden.search(uri) for uri in links):
            raise ValueError(f'Identifying hyperlink in {path.name} page {index}')
        outside, left, right = [], 0, 0
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    content = span['text'].strip()
                    if not content:
                        continue
                    x0, y0, x1, y1 = span['bbox']
                    if x0 < -1 or y0 < -1 or x1 > page.rect.width + 1 or y1 > page.rect.height + 1:
                        outside.append(content)
                    if 10.9 <= span['size'] <= 11.1 and len(content) > 25 and y0 > 130:
                        if x1 < page.rect.width / 2 + 2:
                            left += 1
                        elif x0 > page.rect.width / 2 - 2:
                            right += 1
        if outside:
            raise ValueError(f'Text outside page {index}: {outside}')
        if abs(page.rect.width - 595.28) > 2 or abs(page.rect.height - 841.89) > 2:
            raise ValueError('ACL paper must use A4 pages')
        image_path = out / f'{path.stem}-{index:02}.png'
        page.get_pixmap(dpi=130).save(image_path)
        thumb = Image.open(image_path).convert('RGB')
        thumb.thumbnail((297, 421))
        tile = Image.new('RGB', (315, 452), '#e9ebee')
        tile.paste(thumb, ((315 - thumb.width) // 2, 5))
        ImageDraw.Draw(tile).text((10, 433), f'{path.stem} p{index}', fill='black')
        thumbs.append(tile)
        pages.append({'page': index, 'words': len(text.split()), 'body_spans_left': left,
                      'body_spans_right': right, 'text_outside_page': outside,
                      'preview_sha256': sha(image_path)})
    if not any(p['body_spans_left'] > 15 and p['body_spans_right'] > 15 for p in pages):
        raise ValueError(f'Unable to verify two-column 11pt body: {path.name}')
    for first in range(0, len(thumbs), 6):
        sheet = Image.new('RGB', (945, 904), 'white')
        for offset, tile in enumerate(thumbs[first:first + 6]):
            sheet.paste(tile, ((offset % 3) * 315, (offset // 3) * 452))
        sheet.save(out / f'{path.stem}-contact-{first // 6 + 1}.png')
    return {'file': path.name, 'bytes': path.stat().st_size, 'sha256': sha(path),
            'page_count': len(document), 'metadata': metadata, 'pages': pages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tex-bin')
    parser.add_argument('--skip-compile', action='store_true')
    parser.add_argument('--out', default='runs/submission-review')
    args = parser.parse_args()
    folder, out = ROOT / 'research/submission', ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    template = json.loads((folder / 'ACL_TEMPLATE_SOURCE.json').read_text(encoding='utf-8'))
    for entry in template['files']:
        if sha(folder / entry['file']) != entry['sha256']:
            raise ValueError('Official ACL template changed: ' + entry['file'])
    numbers = numeric_sources(folder)
    pairs = [('manuscript', 'Mahurat_Manuscript'), ('supplement', 'Mahurat_Supplement')]
    if not args.skip_compile:
        for stem, job in pairs:
            compile_tex(folder, stem, job, out, args.tex_bin)
    aux = (folder / 'Mahurat_Manuscript.aux').read_text(encoding='utf-8')
    match = re.search(r'\\newlabel\{lastmain\}\{\{[^}]*\}\{(\d+)\}', aux)
    if not match or int(match.group(1)) > 8:
        raise ValueError('Main content must have a lastmain label and fit within 8 ACL pages')
    report = {'passed': True, 'main_text_pages': int(match.group(1)), 'numeric_sources': numbers,
              'documents': [inspect_pdf(folder / (job + '.pdf'), out) for _, job in pairs],
              'sources': {str(p.relative_to(folder)): sha(p) for p in folder.rglob('*')
                          if p.is_file() and p.suffix in ('.tex', '.bib', '.sty', '.bst')},
              'scope': 'Numeric-source, page-budget, anonymity-pattern and geometry checks; rendered pages require actual inspection. Not independent scientific or human material review.'}
    (folder / 'BUILD_VALIDATION.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'passed': True, 'main_text_pages': report['main_text_pages'],
                      'documents': [{k: d[k] for k in ('file', 'page_count', 'sha256')} for d in report['documents']],
                      'used_numeric_macros': numbers['used_numeric_macros']}, indent=2))


if __name__ == '__main__':
    main()
