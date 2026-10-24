"""Validate delivered data, figures, numeric traces and compiled documents offline.

This checks retained artifacts, not scientific truth or external peer review.
The optional visual-review flag records inspection performed by the coding agent;
it does not simulate a human reviewer or inspect image meaning automatically.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

import pymupdf

from analyze_validation_campaign import progress, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-visual-review', action='store_true')
    parser.add_argument('--visual-review-file', default='research/paper/VISUAL_REVIEW.json')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    paper = root / 'research/paper'

    def read(relative):
        return json.loads((root / relative).read_text(encoding='utf-8-sig'))

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    campaign = read('research/campaign.json')
    analysis_path = root / 'research/tables/final/ANALYSIS_MANIFEST.json'
    analysis = read('research/tables/final/ANALYSIS_MANIFEST.json')
    require(analysis['all_planned_rosters_accounted_for'], 'Incomplete analysis')
    require(all(r['ready'] for r in progress(campaign, root / 'research/evidence')),
            'Scientific terminal archive gate failed')
    require(sha(root / 'research/campaign.json') == analysis['campaign_sha256'],
            'Campaign changed after analysis')
    require(sha(root / 'scripts/analyze_validation_campaign.py') == analysis['analysis_script_sha256'],
            'Analysis code changed')
    for name, wanted in analysis['analysis_module_hashes'].items():
        require(sha(root / 'auspicious' / name) == wanted, 'Analysis module changed: ' + name)
    totals = {'planned': 0, 'recorded': 0, 'ok': 0, 'invalid': 0, 'error': 0, 'blocked': 0}
    for run, snapshot in analysis['input_snapshots'].items():
        folder = root / 'research/evidence' / run
        require(sha(folder / 'records.jsonl.gz') == snapshot['compressed_records_sha256'],
                'Compressed raw records changed: ' + run)
        require(sha(folder / 'trials.jsonl.gz') == snapshot['compressed_roster_sha256'],
                'Compressed roster changed: ' + run)
        require(snapshot['planned_trials'] == snapshot['recorded_trials'] == sum(snapshot['counts'].values()),
                'Roster/status accounting mismatch: ' + run)
        done = json.loads((folder / 'download-complete.json').read_text(encoding='utf-8-sig'))
        require(done['checksums_verified'], 'Unverified archive: ' + run)
        totals['planned'] += snapshot['planned_trials']
        totals['recorded'] += snapshot['recorded_trials']
        for status, count in snapshot['counts'].items():
            require(status in totals, 'Unexpected response status: ' + status)
            totals[status] += count
    require(totals['planned'] == 2400 + 28800 + campaign['follow_up_planned_trials'],
            'Campaign denominator mismatch')
    for name, wanted in analysis['tables'].items():
        require(sha(analysis_path.parent / name) == wanted, 'Final table changed: ' + name)

    figures = read('research/figures/final/FIGURE_MANIFEST.json')
    require(figures['analysis_manifest_sha256'] == sha(analysis_path), 'Figure analysis changed')
    require(figures['plot_script_sha256'] == sha(root / 'scripts/plot_validation_campaign.py'),
            'Figure code changed')
    require(len(figures['figures']) == 12, 'Expected twelve figures')
    for name, wanted in figures['files'].items():
        require(sha(root / 'research/figures/final' / name) == wanted, 'Figure changed: ' + name)
    layout = read('research/figures/final/LAYOUT_AUDIT.json')
    require(len(layout) == 12 and all(not r['text_outside_canvas'] for r in layout),
            'Figure text extends beyond its canvas')
    diagrams = read('research/figures/diagrams/DIAGRAM_MANIFEST.json')
    require(len(diagrams['diagrams']) == 4 and diagrams['analysis_manifest_sha256'] == sha(analysis_path),
            'Explanatory diagram analysis/count changed')
    require(diagrams['generator_sha256'] == sha(root / 'scripts/build_publication_visuals.py') and
            diagrams['numeric_figure_manifest_sha256'] == sha(root / 'research/figures/final/FIGURE_MANIFEST.json'),
            'Explanatory visual code or numeric figures changed')
    for name, wanted in diagrams['files'].items():
        require(sha(root / 'research/figures/diagrams' / name) == wanted, 'Diagram changed: ' + name)
    require(sha(root / 'research/figures/final/Research_Figures.pdf') == diagrams['figure_book_sha256'],
            'Combined figure book changed')
    visual_data = read('research/figures/diagrams/VISUAL_DATA_TRACE.json')
    require(visual_data['analysis_manifest_sha256'] == sha(analysis_path) and
            visual_data['total_planned'] == totals['planned'], 'Graphical abstract denominator changed')
    source_rows = {}
    for lookup in visual_data['table_lookups']:
        source = analysis_path.parent / lookup['table']
        require(sha(source) == lookup['sha256'], 'Visual numeric source changed')
        if source.name not in source_rows:
            source_rows[source.name] = list(csv.DictReader(source.open(encoding='utf-8-sig')))
        row = source_rows[source.name][lookup['row_index_zero_based']]
        require(all(row[k] == str(v) for k, v in lookup['filters'].items()) and
                row[lookup['field']] == lookup['raw_value'], 'Visual data lookup changed')
    native_data = list(csv.DictReader((root / 'research/figures/diagrams/14_baseline_comparison.dat').open(), delimiter=' '))
    require(len(native_data) == 3 and all(abs(float(row['contrast_pp']) - 100 * float(lookup['raw_value'])) < 1e-10
            for row, lookup in zip(native_data, visual_data['table_lookups'][:3])), 'PGFPlots data do not match verified contrasts')

    claims = read('research/paper/generated/CLAIM_VALIDATION.json')
    trace = read('research/paper/generated/CLAIM_TRACE.json')
    require(claims['passed'] and claims['analysis_manifest_sha256'] == sha(analysis_path),
            'Numeric claim validation failed')
    require(claims['claim_trace_sha256'] == sha(paper / 'generated/CLAIM_TRACE.json'),
            'Claim trace changed')
    require(claims['validator_sha256'] == sha(root / 'scripts/verify_paper_claims.py'),
            'Claim validator changed')
    used = set()
    for path in paper.rglob('*.tex'):
        used.update(re.findall(r'\\val\{([^}]+)\}', path.read_text()))
    require(used <= trace['values'].keys(), 'Undefined manuscript result macro')
    require(len(used) == claims['referenced_keys_checked'], 'Claim references changed')
    for name, wanted in trace['files'].items():
        require(sha(paper / 'generated' / name) == wanted, 'Generated claim source changed: ' + name)

    recovery = read('research/validation/ORIGINAL_RECOVERY_AUDIT.json')
    require(recovery['passed'] and recovery['exact_records_preserved'] == 14800,
            'Original recovery audit failed')
    benchmark = read('research/validation/FINQA_PREDICTION_AUDIT.json')
    require(sum(r['records'] for r in benchmark['summaries']) == 600 and all(
        r['execution_disagreements'] == r['credit_disagreements'] == 0
        for r in benchmark['summaries']), 'FinQA prediction audit failed')
    tests_path = root / 'research/logs/final-offline-tests.txt'
    tests = tests_path.read_text()
    require(re.search(r'Ran 224 tests in [\d.]+s\s+OK\s*$', tests) is not None,
            'Expected successful complete offline-test log')
    ratings = read('research/paper/QUALITY_RATINGS.json')
    quality = read('research/paper/QUALITY_PROVENANCE.json')
    score = sum(r['score'] for r in ratings['ratings']) / 32 * 10
    require(len(ratings['ratings']) == 8 and score == ratings['overall_score_10'] == quality['score_10'],
            'Quality score does not follow rubric')
    require(quality['analysis_manifest_sha256'] == sha(analysis_path) and
            quality['ratings_sha256'] == sha(paper / 'QUALITY_RATINGS.json') and
            quality['renderer_sha256'] == sha(root / 'scripts/build_quality_report.py') and
            quality['rubric_sha256'] == sha(root / 'research/protocols/QUALITY_RUBRIC.md'),
            'Quality provenance changed')

    documents = []
    for filename in ['Mahurat_Paper.pdf', 'Research_Quality_Report.pdf', 'Research_Figures.pdf']:
        path = (root / 'research/figures/final' if filename == 'Research_Figures.pdf' else paper) / filename
        doc = pymupdf.open(path)
        text = '\n'.join(page.get_text() for page in doc)
        require(all(len(page.get_text().split()) >= 20 for page in doc), 'Empty PDF page: ' + filename)
        require(not re.search(r'\?\?|\[\?\]|\bTODO\b|\bTBD\b|PLACEHOLDER', text),
                'Unresolved placeholder/reference: ' + filename)
        outside = []
        for index, page in enumerate(doc, 1):
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    for span in line['spans']:
                        if not span['text'].strip():
                            continue
                        x0, y0, x1, y1 = span['bbox']
                        if x0 < -1 or y0 < -1 or x1 > page.rect.width + 1 or y1 > page.rect.height + 1:
                            outside.append({'page': index, 'text': span['text']})
        require(not outside, 'Text extends outside PDF page: ' + filename + repr(outside[:3]))
        if filename != 'Research_Figures.pdf':
            require(doc.metadata.get('author') == 'Anonymous', 'Nonanonymous PDF author metadata')
            require(not re.search(r'amrit|anubis|@gmail\.com|C:\\Users|/mnt/c/Users', text, re.I),
                    'Identifying local metadata in anonymous report')
            log = (paper / filename.replace('.pdf', '.log')).read_text(errors='replace')
            require(not re.search(r'Overfull|undefined|Missing character|Warning|^!', log, re.M),
                    'Unresolved TeX warning/error: ' + filename)
        documents.append({'file': filename, 'pages': len(doc), 'words_extracted': len(text.split()),
                          'author_metadata': doc.metadata.get('author'),
                          'unresolved_references_or_placeholders': False, 'text_outside_page': outside,
                          'extracted_text_sha256': hashlib.sha256(text.encode()).hexdigest()})
    columns = read('research/paper/TWO_COLUMN_LAYOUT.json')
    require(columns['paper_sha256'] == sha(paper / 'Mahurat_Paper.pdf') and
            len(columns['pages']) == documents[0]['pages'], 'Column audit is not for the current paper')
    require(all(not p['text_outside_page'] and not p['body_gutter_crossings'] and p['words'] >= 20
                for p in columns['pages']), 'Page or body-column geometry failed')
    require(any(p['body_spans_left'] > 20 and p['body_spans_right'] > 20 for p in columns['pages']),
            'Two-column body text was not verified')
    require(args.record_visual_review, 'Record actual agent visual inspection before final delivery')
    review = read(args.visual_review_file)
    require(review['paper_pages_total'] == documents[0]['pages'] and documents[1]['pages'] == 3 and
            documents[2]['pages'] == diagrams['figure_book_pages'] == 16,
            'Document page counts changed; inspect current rendering')
    require(set(review['figure_pngs_reviewed']) == {r['name'] for r in figures['figures'] + diagrams['diagrams']},
            'The sixteen current figure exports have not all been visually reviewed')
    require(1 in review['paper_pages_reviewed'] and documents[0]['pages'] in review['paper_pages_reviewed'] and
            all(1 <= p <= documents[0]['pages'] for p in review['paper_pages_reviewed']),
            'Invalid or insufficient current PDF review page list')
    for name, wanted in review['reviewed_artifact_hashes'].items():
        require(sha(root / name) == wanted, 'Visually reviewed artifact changed: ' + name)
    relative_files = [
        'research/tables/final/ANALYSIS_MANIFEST.json', 'research/figures/final/FIGURE_MANIFEST.json',
        'research/logs/final-offline-tests.txt', 'scripts/validate_final_delivery.py',
        'research/reproducibility/REPRODUCE.md', 'research/reproducibility/FINAL_DELIVERY_README.md',
        'research/protocols/QUALITY_RUBRIC.md',
        'research/figures/diagrams/DIAGRAM_MANIFEST.json', 'research/figures/final/Research_Figures.pdf',
        'scripts/build_publication_visuals.py', 'scripts/Build-PublicationVisuals.ps1',
        'research/reproducibility/requirements-analysis.txt',
        'research/reproducibility/VISUAL_DESIGN.md',
        'scripts/Build-TwoColumnPaper.ps1', 'scripts/inspect_publication_layout.py',
        'scripts/package_two_column_edition.py',
    ]
    relative_files += [str(path.relative_to(root)) for path in paper.iterdir()
                       if path.is_file() and path.suffix in ['.tex', '.pdf', '.md', '.json']
                       and path.name != 'FINAL_VALIDATION.json']
    relative_files += [str(path.relative_to(root)) for path in (paper / 'generated').iterdir() if path.is_file()]
    relative_files += ['research/figures/final/' + name for name in figures['files']]
    relative_files += ['research/figures/diagrams/' + name for name in diagrams['files']]
    relative_files += ['research/validation/' + name for name in
                       ['ORIGINAL_RECOVERY_AUDIT.json', 'FINQA_PREDICTION_AUDIT.json', 'REPLICATION_MATCH_AUDIT.json']]
    report = {
        'passed': True, 'validated_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'analysis_manifest_sha256': sha(analysis_path), 'scientific_observation_totals': totals,
        'final_tables_hash_checked': len(analysis['tables']), 'statistical_figures': 12, 'explanatory_visuals': 4, 'figures': 16,
        'numeric_values_checked': claims['numeric_values_checked'], 'referenced_keys_checked': len(used),
        'offline_tests_passed': 224, 'exact_recovered_records_preserved': 14800,
        'official_prediction_execution_disagreements': 0, 'quality_score_10': score,
        'documents': documents,
        'two_column_layout_sha256': sha(paper / 'TWO_COLUMN_LAYOUT.json'),
        'visual_review': review,
        'artifact_hashes': {name: sha(root / name) for name in sorted(set(relative_files))},
        'scope': 'Retained data integrity, numeric-source traces, document/rendering checks and explicit AI-assisted visual inspection. No external peer review, population inference, or public-release anonymization audit is implied.'
    }
    (paper / 'FINAL_VALIDATION.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'artifact_hashes'}, indent=2))


if __name__ == '__main__':
    main()
