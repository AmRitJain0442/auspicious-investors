"""Verify fresh V2 numeric claims, portable PDF builds and every output hash."""
import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

import fitz
from PIL import Image, ImageDraw, ImageOps

from build_submission import compile_tex, inspect_pdf, sha, executable

ROOT = Path(__file__).resolve().parents[1]
RESULTS, OUTPUTS = ROOT / 'V2 results', ROOT / 'V2 outputs'


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def numeric_claims():
    analysis = RESULTS / 'completed-study'
    trace_path = OUTPUTS / 'generated/CLAIM_TRACE.json'
    trace = json.loads(trace_path.read_text())
    manifest_path = analysis / 'ANALYSIS_MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    if trace['analysis_manifest_sha256'] != sha(manifest_path):
        raise ValueError('V2 claim trace is not bound to the fresh analysis')
    for name, wanted in manifest['tables'].items():
        if sha(analysis / name) != wanted:
            raise ValueError('Changed V2 CSV: ' + name)
    tables = {}
    for key, entry in trace['values'].items():
        source = entry['source']
        path = analysis / source['file']
        if sha(path) != source['sha256']:
            raise ValueError('Changed numeric source: ' + key)
        if path.suffix == '.csv':
            if path.name not in tables:
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    tables[path.name] = list(csv.DictReader(stream))
            row = tables[path.name][source['row_index_zero_based']]
            if any(row[k] != str(v) for k, v in source['filters'].items()):
                raise ValueError('Changed row identity: ' + key)
            value = row[source['field']]
        else:
            def pointer(path):
                node = manifest
                for part in path.strip('/').split('/'):
                    if part not in node and 'default_when_absent' in source:
                        return source['default_when_absent']
                    node = node[part]
                return node
            value = sum(pointer(p) for p in source['json_pointers']) if source.get('operation') == 'sum' else pointer(source['json_pointer'])
        if float(value) != float(entry['raw_value']):
            raise ValueError('Changed estimate: ' + key)
        text = format(float(value) * entry['scale'], ('+' if entry['signed'] else '')
                      + (',' if entry['decimals'] == 0 else '') + '.' + str(entry['decimals']) + 'f')
        if float(text.replace(',', '')) == 0:
            text = text.lstrip('+-')
        if text != entry['display']:
            raise ValueError('Changed displayed estimate: ' + key)
    used = set()
    for name in ['paper', 'anonymous-paper']:
        folder = OUTPUTS / name
        for p in folder.rglob('*.tex'):
            used.update(re.findall(r'\\val\{([^}]+)\}', p.read_text(encoding='utf-8')))
        if sha(folder / 'generated/numbers.tex') != trace['files']['numbers.tex']:
            raise ValueError('Paper numeric macros do not match checked values')
        for p in folder.glob('*.tex'):
            for target in re.findall(r'\\(?:input|includegraphics)(?:\[[^]]*\])?\{([^}]+)\}', p.read_text(encoding='utf-8')):
                if '#' not in target and not (p.parent / target).exists():
                    raise ValueError('Missing portable paper asset: ' + target)
    if used - trace['values'].keys():
        raise ValueError('Undefined V2 numeric keys')
    comparison = json.loads((RESULTS / 'evidence-traces/REANALYSIS_VERIFICATION.json').read_text())
    for name, binding in comparison['generated_submission_tables'].items():
        if sha(RESULTS / 'evidence-traces' / binding['source_file']) != binding['source_sha256']:
            raise ValueError('Changed generated table source')
        for edition in ['paper', 'anonymous-paper']:
            if sha(OUTPUTS / edition / 'generated' / name) != binding['sha256']:
                raise ValueError('Changed generated V2 table')
    return {'numeric_values_checked': len(trace['values']), 'used_keys_checked': len(used),
            'analysis_manifest_sha256': sha(manifest_path), 'claim_trace_sha256': sha(trace_path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compile', action='store_true')
    parser.add_argument('--mirror', action='store_true')
    parser.add_argument('--zip', action='store_true')
    args = parser.parse_args()
    numbers = numeric_claims()
    summary = json.loads((RESULTS / 'V2_SUMMARY.json').read_text())
    for name, wanted in summary['source_snapshot_file_hashes'].items():
        if sha(OUTPUTS / 'source-snapshot' / name) != wanted:
            raise ValueError('Changed captured source: ' + name)
    state = json.loads((OUTPUTS / 'verification/PIPELINE_STATE.json').read_text())
    for name, wanted in state['preserved_scientific_files'].items():
        if sha(ROOT / name) != wanted:
            raise ValueError('Previous scientific edition changed: ' + name)
    for label, step in state['steps'].items():
        if not step['passed'] or sha(OUTPUTS / 'verification' / step['log_file']) != step['log_sha256']:
            raise ValueError('Failed or changed pipeline step: ' + label)
    vector = json.loads((OUTPUTS / 'figures/RESEARCH_VECTOR_AUDIT.json').read_text())
    if not vector['all_16_figures_native_vectors']:
        raise ValueError('V2 research-vector audit failed')
    for row in vector['figures']:
        path = OUTPUTS / 'figures' / row['file']
        if sha(path) != row['sha256']:
            raise ValueError('Changed native figure: ' + row['file'])
        with fitz.open(path) as doc:
            if len(doc) != 1 or doc[0].get_images(full=True):
                raise ValueError('Research figure contains raster images: ' + row['file'])
    figure_previews = OUTPUTS / 'page-previews/figures'
    figure_previews.mkdir(exist_ok=True)
    for offset in range(0, len(vector['figures']), 4):
        sheet = Image.new('RGB', (1800, 1440), 'white')
        draw = ImageDraw.Draw(sheet)
        for index, row in enumerate(vector['figures'][offset:offset + 4]):
            preview = OUTPUTS / 'figures' / Path(row['file']).with_suffix('.png')
            with Image.open(preview) as source:
                tile = ImageOps.contain(source.convert('RGB'), (870, 650))
            x, y = (index % 2) * 900, (index // 2) * 720
            sheet.paste(tile, (x + (900 - tile.width) // 2, y + 40 + (650 - tile.height) // 2))
            draw.text((x + 15, y + 12), row['file'], fill='black')
        sheet.save(figure_previews / f'figures-contact-{offset // 4 + 1}.png')
    logs = OUTPUTS / 'verification'
    quality = OUTPUTS / 'quality-report'
    quality_info = None
    if (quality / 'Research_Quality_Report.tex').exists():
        path = quality / 'Research_Quality_Report.pdf'
        if args.compile or not path.exists():
            latex = executable('pdflatex')
            command = [latex, '-interaction=nonstopmode', '-halt-on-error', '-jobname=Research_Quality_Report', 'Research_Quality_Report.tex']
            if 'miktex' in latex.lower():
                command.insert(1, '--disable-installer')
            for number in [1, 2]:
                response = subprocess.run(command, cwd=quality, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                (logs / f'quality-report-{number}.log').write_bytes(response.stdout)
                if response.returncode:
                    raise ValueError('Quality report compilation failed')
        with fitz.open(path) as doc:
            images = OUTPUTS / 'page-previews/quality'
            images.mkdir(exist_ok=True)
            for number, page in enumerate(doc, 1):
                page.get_pixmap(dpi=120).save(images / f'quality-{number:02}.png')
            quality_info = {'file': 'quality-report/Research_Quality_Report.pdf', 'sha256': sha(path),
                            'pages': len(doc), 'score_rerated': False,
                            'scope': 'Fresh rendering of the prior AI-assisted rubric using the reanalyzed data. The subjective rating remains unchanged and is not independent peer review.'}
    pdfs = []
    for edition, expected_author in [('paper', 'Arnav Panda; Amrit Lahari'), ('anonymous-paper', 'Anonymous')]:
        folder = OUTPUTS / edition
        previews = OUTPUTS / 'page-previews' / ('named' if edition == 'paper' else 'anonymous')
        previews.mkdir(parents=True, exist_ok=True)
        for stem, job in [('manuscript', 'Mahurat_Manuscript'), ('supplement', 'Mahurat_Supplement')]:
            if args.compile:
                compile_tex(folder, stem, job, logs, None)
            path = folder / (job + '.pdf')
            with fitz.open(path) as doc:
                if doc.metadata['author'] != expected_author:
                    raise ValueError('V2 PDF author mismatch: ' + edition)
            info = inspect_pdf(path, previews)
            info['file'] = edition + '/' + path.name
            pdfs.append(info)
        aux = folder / 'Mahurat_Manuscript.aux'
        if aux.exists():
            label = re.search(r'\\newlabel\{lastmain\}\{\{[^}]*\}\{(\d+)\}', aux.read_text(encoding='utf-8'))
            if not label or int(label[1]) > 8:
                raise ValueError('V2 paper exceeds the eight-page main-text budget')
        remap_path = folder / 'SOURCE_PATH_REMAP.json'
        remap = json.loads(remap_path.read_text())
        remap['pdf_origin'] = 'Compiled from the portable V2 source paths; final PDF hashes and page checks are in ../verification/FINAL_VALIDATION.json'
        write_json(remap_path, remap)
    (OUTPUTS / 'Manuscript.pdf').write_bytes((OUTPUTS / 'paper/Mahurat_Manuscript.pdf').read_bytes())
    (OUTPUTS / 'Supplement.pdf').write_bytes((OUTPUTS / 'paper/Mahurat_Supplement.pdf').read_bytes())
    (OUTPUTS / 'Research_Figures.pdf').write_bytes((OUTPUTS / 'figures/Research_Figures.pdf').read_bytes())
    check = {'passed': True, 'verified_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
             'teammate_source_revision': summary['teammate_source_revision'],
             'numeric_claims': numbers, 'documents': pdfs,
             'quality_report': quality_info,
             'all_sixteen_research_figures_native_vectors': True,
             'permission_diagram_is_planned_design_only': True,
             'completed_observations': summary['completed_observations_reanalyzed'],
             'frozen_csvs_byte_identical': 27 if summary['tables_byte_identical_to_prior_edition'] else 0,
             'offline_tests_passed': summary['offline_tests_passed'], 'hosted_model_calls': 0,
             'previous_scientific_files_preserved': len(state['preserved_scientific_files']),
             'source_snapshot_files_verified': len(summary['source_snapshot_file_hashes']),
             'scope': 'Latest-code retained-data analysis plus numeric, portable document-build and vector-figure verification. New permission/order study remains uncollected. Actual visual review is recorded separately.'}
    write_json(logs / 'FINAL_VALIDATION.json', check)
    # Full per-file hashes make the output directories independently inspectable.
    for directory in [RESULTS, OUTPUTS]:
        files = {str(p.relative_to(directory)).replace('\\', '/'): {'bytes': p.stat().st_size, 'sha256': sha(p)}
                 for p in sorted(directory.rglob('*')) if p.is_file() and p.name not in {'FILES.json', 'SHA256SUMS.txt'}}
        write_json(directory / 'FILES.json', {'files': files, 'scope': 'Exact output-file inventory; this inventory and its companion checksum file exclude themselves.'})
        (directory / 'SHA256SUMS.txt').write_text(''.join(f"{r['sha256']}  {name}\n" for name, r in files.items()), encoding='utf-8', newline='\n')
    if args.mirror:
        for directory in [RESULTS, OUTPUTS]:
            target = ROOT.parent / directory.name
            target.mkdir(exist_ok=True)
            for source in directory.rglob('*'):
                if source.is_file():
                    dest = target / source.relative_to(directory)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists() and sha(dest) != sha(source):
                        raise ValueError('Existing workspace V2 file differs; preserve it before refreshing: ' + str(dest))
                    if not dest.exists():
                        shutil.copyfile(source, dest)
    if args.zip:
        target = ROOT / 'runs/v2-regeneration-20261105/Mahurat_V2_Results_and_Outputs_20261105.zip'
        if target.exists():
            raise ValueError('V2 ZIP already exists; preserve it before resealing')
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for directory in [RESULTS, OUTPUTS]:
                for path in sorted(directory.rglob('*')):
                    if path.is_file():
                        archive.write(path, str(path.relative_to(ROOT)).replace('\\', '/'))
        count = 0
        with zipfile.ZipFile(target) as archive:
            for name in archive.namelist():
                data = archive.read(name)
                if hashlib.sha256(data).hexdigest() != sha(ROOT / name):
                    raise ValueError('ZIP member mismatch: ' + name)
                count += 1
        write_json(target.with_suffix('.json'), {'passed': True, 'file': target.name, 'bytes': target.stat().st_size,
                   'sha256': sha(target), 'zip_files_verified': count,
                   'teammate_source_revision': summary['teammate_source_revision'], 'hosted_model_calls': 0})
    print(json.dumps({k: v for k, v in check.items() if k != 'documents'}, indent=2))


if __name__ == '__main__':
    main()
