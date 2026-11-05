"""Regenerate V2 results and outputs in isolation from all frozen editions.

Windows orchestrates the retained-data analysis through POSIX Python in WSL;
pdfLaTeX/BibTeX use the native toolchain. No provider/client is instantiated.
Each step logs its command and content hashes; interrupted runs can resume.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'V2 results'
OUTPUTS = ROOT / 'V2 outputs'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def copy_tree(source, target, suffixes=None):
    for path in sorted(Path(source).rglob('*')):
        if not path.is_file() or (suffixes is not None and path.suffix not in suffixes):
            continue
        destination = Path(target) / path.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)


def wsl_path(path, distro):
    return subprocess.check_output(['wsl', '-d', distro, '--exec', 'wslpath', '-a', str(Path(path).resolve())], text=True).strip()


def scientific_files():
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    prefixes = ('research/evidence/', 'research/tables/', 'research/paper/', 'research/figures/',
                'research/authored/', 'research/submission/', 'research/deliveries/')
    return {name: sha(ROOT / name) for name in tracked if name and name.startswith(prefixes) and (ROOT / name).is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', default='runs/v2-regeneration-20261105/source')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--skip-analysis', action='store_true', help='Use an already executed staging runs/v2-tables analysis')
    parser.add_argument('--wsl-python', default='/home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3')
    parser.add_argument('--wsl-distro', default='Ubuntu')
    parser.add_argument('--stop-after', choices=['assets', 'documents', 'export'])
    args = parser.parse_args()
    stage = (ROOT / args.stage).resolve()
    if not stage.is_relative_to(ROOT / 'runs'):
        raise ValueError('Build staging must stay within the repository runs directory')
    RESULTS.mkdir(exist_ok=True)
    OUTPUTS.mkdir(exist_ok=True)
    logs = OUTPUTS / 'verification'
    logs.mkdir(exist_ok=True)
    state_path = logs / 'PIPELINE_STATE.json'
    if state_path.exists():
        if not args.resume:
            raise ValueError('V2 already has pipeline state; use --resume or preserve it before choosing a new edition')
        state = json.loads(state_path.read_text())
    else:
        source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
        if not stage.exists():
            stage.mkdir(parents=True)
            tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
            for name in tracked:
                if name and not name.startswith(('V2 results/', 'V2 outputs/')):
                    target = stage / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, target)
            write_json(stage.parent / 'SOURCE.json', {'source_revision': source})
        source = json.loads((stage.parent / 'SOURCE.json').read_text())['source_revision']
        state = {'schema_version': 1, 'source_revision': source,
                 'started_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                 'preserved_scientific_files': scientific_files(), 'steps': {},
                 'hosted_model_calls': 0, 'stage_relative_path': str(stage.relative_to(ROOT)).replace('\\', '/')}
    # V2 wrapper code has its own recorded hashes; original analysis modules stay
    # at the fetched teammate revision inside the staging snapshot.
    for name in ['v2_prepare_permission.py']:
        shutil.copyfile(ROOT / 'scripts' / name, stage / 'scripts' / name)
    state['wrapper_sha256'] = sha(__file__)
    state['permission_wrapper_sha256'] = sha(ROOT / 'scripts/v2_prepare_permission.py')
    write_json(state_path, state)
    stage_wsl = wsl_path(stage, args.wsl_distro) if os.name == 'nt' else str(stage)

    def run(label, arguments, *, native=False, cwd=None):
        if state['steps'].get(label, {}).get('passed'):
            print('Previously completed:', label, flush=True)
            return
        log = logs / (label + '.log')
        if native:
            command = [sys.executable, '-X', 'utf8', '-B', *arguments]
        elif os.name == 'nt':
            command = ['wsl', '-d', args.wsl_distro, '--cd', stage_wsl, '--exec', args.wsl_python, '-B', *arguments]
        else:
            command = [sys.executable, '-B', *arguments]
        print('Running:', label, flush=True)
        with log.open('wb') as stream:
            process = subprocess.run(command, cwd=cwd or stage, stdout=stream, stderr=subprocess.STDOUT)
        entry = {'command': command, 'exit_code': process.returncode, 'passed': process.returncode == 0,
                 'log_file': log.name, 'log_sha256': sha(log)}
        state['steps'][label] = entry
        write_json(state_path, state)
        if process.returncode:
            print(log.read_text(encoding='utf-8', errors='replace')[-6000:], flush=True)
            raise RuntimeError('V2 step failed: ' + label)

    if args.skip_analysis:
        if not (stage / 'runs/v2-tables/ANALYSIS_MANIFEST.json').exists():
            raise ValueError('No completed staging analysis to reuse')
        log = logs / 'raw-reanalysis.log'
        state['steps']['raw-reanalysis'] = {'passed': True, 'reused_completed_current_revision_run': True,
                                           'log_file': log.name, 'log_sha256': sha(log)}
        write_json(state_path, state)
    else:
        run('raw-reanalysis', ['scripts/analyze_validation_campaign.py', '--out', 'runs/v2-tables'])
    run('full-offline-tests', ['-m', 'unittest', 'discover', '-s', 'tests'])
    run('finqa-execution-audit', ['scripts/verify_finqa_predictions.py'])
    run('original-recovery-audit', ['scripts/verify_original_recovery.py'])
    run('completed-evidence-traces', ['scripts/verify_publishability_evidence.py', '--reanalysis-dir', 'runs/v2-tables'])
    # Only the isolated staging tree receives regenerated canonical-path files.
    copy_tree(stage / 'runs/v2-tables', stage / 'research/tables/final')
    run('numeric-assets', ['scripts/build_paper_assets.py'])
    run('paired-examples', ['scripts/export_paired_examples.py'])
    run('numeric-claim-check', ['scripts/verify_paper_claims.py'])
    run('statistical-reference-figures', ['scripts/plot_validation_campaign.py'])
    run('research-statistical-figures', ['scripts/plot_research_edition.py'])
    run('permission-design-preflight', ['scripts/v2_prepare_permission.py', '--out', 'runs/v2-permission',
                                       '--figures', 'runs/v2-permission-figures'])
    run('native-research-diagrams', ['scripts/build_research_diagrams.py'], native=True)
    if args.stop_after == 'assets':
        return
    run('named-paper-and-supplement', ['scripts/build_author_edition.py'], native=True)
    run('anonymous-paper-and-supplement', ['scripts/build_submission.py'], native=True)
    run('quality-report-source', ['scripts/build_quality_report.py'])
    if args.stop_after == 'documents':
        return

    copy_tree(stage / 'runs/v2-tables', RESULTS / 'completed-study')
    copy_tree(stage / 'research/review-response/evidence', RESULTS / 'evidence-traces')
    copy_tree(stage / 'runs/v2-permission', RESULTS / 'permission-study')
    for name in ['FINQA_PREDICTION_AUDIT.json', 'ORIGINAL_RECOVERY_AUDIT.json', 'finqa-prediction-execution-audit.csv']:
        path = RESULTS / 'audits' / name
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(stage / 'research/validation' / name, path)
    copy_tree(stage / 'research/authored/figures', OUTPUTS / 'figures')
    copy_tree(stage / 'runs/v2-permission-figures', OUTPUTS / 'permission-study-design')
    copy_tree(stage / 'runs/author-edition/pages', OUTPUTS / 'page-previews/named')
    copy_tree(stage / 'runs/submission-review', OUTPUTS / 'page-previews/anonymous')
    quality = OUTPUTS / 'quality-report'
    quality.mkdir(exist_ok=True)
    for name in ['Research_Quality_Report.md', 'Research_Quality_Report.tex', 'QUALITY_RATINGS.json', 'QUALITY_PROVENANCE.json']:
        shutil.copyfile(stage / 'research/paper' / name, quality / name)
    for edition, destination in [('authored', 'paper'), ('submission', 'anonymous-paper')]:
        target = OUTPUTS / destination
        target.mkdir(exist_ok=True)
        for path in (stage / 'research' / edition).iterdir():
            if path.is_file() and path.suffix in {'.tex', '.bib', '.sty', '.bst'}:
                content = path.read_text(encoding='utf-8')
                if path.suffix == '.tex':
                    content = content.replace('../paper/generated/numbers.tex', 'generated/numbers.tex')
                    content = content.replace('../figures/final/', '../figures/')
                    content = content.replace('{figures/', '{../figures/')
                (target / path.name).write_text(content, encoding='utf-8', newline='\n')
        copy_tree(stage / 'research/paper/generated', target / 'generated')
        copy_tree(stage / 'research' / edition / 'generated', target / 'generated')
        for name in ['Mahurat_Manuscript.pdf', 'Mahurat_Supplement.pdf']:
            shutil.copyfile(stage / 'research' / edition / name, target / name)
        shutil.copyfile(stage / 'research' / edition / 'BUILD_VALIDATION.json', logs / (destination + '-staging-build.json'))
        if edition == 'authored':
            for name in ['AUTHORS.json', 'SOURCE_TRANSFORM.json', 'VISUAL_STYLE.md']:
                shutil.copyfile(stage / 'research' / edition / name, target / name)
        aux = stage / 'research' / edition / 'Mahurat_Manuscript.aux'
        label = re.search(r'\\newlabel\{lastmain\}\{\{[^}]*\}\{(\d+)\}', aux.read_text(encoding='utf-8'))
        write_json(target / 'SOURCE_PATH_REMAP.json', {
            'source_edition': 'research/' + edition,
            'path_changes': ['Numeric input uses generated/numbers.tex', 'Figure PDF paths use ../figures/'],
            'all_other_scientific_source_content_unchanged': True,
            'pdf_origin': 'Fresh staging build with identical scientific sources; portable source paths are remapped only after compilation',
            'main_text_pages': int(label[1]),
            'source_files': {p.name: sha(p) for p in target.iterdir() if p.is_file() and p.suffix in {'.tex', '.bib', '.sty', '.bst'}}})
    # Keep fresh claim and diagram bindings at the locations used in their traces.
    copy_tree(stage / 'research/paper/generated', OUTPUTS / 'generated')
    snapshots = OUTPUTS / 'source-snapshot'
    for directory in ['auspicious', 'scripts', 'tests', 'data', 'examples', 'docs', 'cloud', 'research/protocols', 'research/reproducibility']:
        copy_tree(stage / directory, snapshots / directory,
                  suffixes={'.py', '.json', '.md', '.txt', '.toml', '.ps1', '.yaml', '.yml', '.sh'})
    for name in ['pyproject.toml', 'README.md', 'GUIDE.md']:
        shutil.copyfile(stage / name, snapshots / name)
    # Wrapper functions must accompany a reproducible source snapshot too.
    for name in ['regenerate_v2.py', 'v2_prepare_permission.py', 'verify_v2_delivery.py']:
        shutil.copyfile(ROOT / 'scripts' / name, snapshots / 'scripts' / name)
    comparison = json.loads((RESULTS / 'evidence-traces/REANALYSIS_VERIFICATION.json').read_text())
    permission = json.loads((RESULTS / 'permission-study/COLLECTION_STATUS.json').read_text())
    manifest = json.loads((RESULTS / 'completed-study/ANALYSIS_MANIFEST.json').read_text())
    source_hashes = {str(p.relative_to(snapshots)).replace('\\', '/'): sha(p) for p in snapshots.rglob('*') if p.is_file()}
    tests = (logs / 'full-offline-tests.log').read_text(encoding='utf-8', errors='replace')
    match = re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK', tests)
    if not match:
        raise ValueError('Full test log does not show a successful complete suite')
    summary = {'schema_version': 1, 'generated_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
               'teammate_source_revision': state['source_revision'],
               'regeneration_wrapper_sha256': sha(__file__), 'hosted_model_calls': 0,
               'completed_observations_reanalyzed': comparison['n_planned_observations'],
               'tables_regenerated': len(manifest['tables']),
               'tables_byte_identical_to_prior_edition': comparison['all_27_frozen_tables_unchanged'],
               'changed_analysis_modules': [name for name, value in manifest['analysis_module_hashes'].items()
                                            if value != json.loads((ROOT / 'research/tables/final/ANALYSIS_MANIFEST.json').read_text())['analysis_module_hashes'][name]],
               'offline_tests_passed': int(match[1]), 'test_seconds': float(match[2]),
               'permission_study': permission,
               'source_snapshot_file_hashes': source_hashes,
               'scope': 'Latest-code retained-data rerun and regenerated native figures/papers. New permission/order study is uncollected and has no empirical estimates. No prior edition is overwritten.'}
    write_json(RESULTS / 'V2_SUMMARY.json', summary)
    if args.stop_after == 'export':
        return
    for name, value in state['preserved_scientific_files'].items():
        if sha(ROOT / name) != value:
            raise ValueError('Frozen edition changed during regeneration: ' + name)
    state['preservation_check_passed'] = True
    state['completed_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
    write_json(state_path, state)
    print(json.dumps({key: value for key, value in summary.items() if key not in {'source_snapshot_file_hashes', 'permission_study'}}, indent=2))


if __name__ == '__main__':
    main()
