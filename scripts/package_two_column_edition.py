"""Deliver the presentation locally, retaining the earlier complete study archive.

The source ZIP is a rendering bundle with frozen numeric tables, not a duplicate
of the raw scientific campaign. Every member is verified after packaging.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    root = Path(__file__).resolve().parents[1]
    destination = root.parent / 'research-deliverables/two-column-edition'
    destination.mkdir(parents=True, exist_ok=True)
    paper = root / 'research/paper'
    validation = json.loads((paper / 'FINAL_VALIDATION.json').read_text())
    if not validation['passed']:
        raise ValueError('Current final validation must pass before packaging')
    for name, wanted in validation['artifact_hashes'].items():
        if sha(root / name) != wanted:
            raise ValueError('Validated artifact changed: ' + name)

    sources = []
    for folder, suffixes in [
        ('research/paper', {'.tex', '.pdf', '.json', '.md'}),
        ('research/figures', {'.pdf', '.svg', '.png', '.json', '.tex', '.tikz', '.gv', '.dat'}),
        ('research/tables/final', {'.csv', '.json'}),
        ('research/reproducibility', {'.md', '.txt'}),
        ('auspicious', {'.py'}),
    ]:
        sources += [p for p in (root / folder).rglob('*') if p.is_file() and p.suffix in suffixes]
    script_names = [
        'plot_validation_campaign.py', 'build_publication_visuals.py',
        'analyze_validation_campaign.py', 'verify_paper_claims.py', 'build_paper_assets.py',
        'build_quality_report.py', 'inspect_publication_layout.py',
        'Build-PublicationVisuals.ps1', 'Build-TwoColumnPaper.ps1', 'package_two_column_edition.py',
    ]
    sources += [root / 'scripts' / name for name in script_names]
    sources += [root / 'research/campaign.json', root / 'research/protocols/QUALITY_RUBRIC.md']
    for name in ['LICENSE', 'pyproject.toml', 'GUIDE.md']:
        if (root / name).is_file():
            sources.append(root / name)
    members = {'repository/' + p.relative_to(root).as_posix(): p for p in sorted(set(sources))}
    checksums = {name: sha(p) for name, p in members.items()}
    archive = destination / 'Mahurat_Two_Column_Source.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
        for name, path in members.items():
            bundle.write(path, name)
        bundle.writestr('SHA256SUMS.json', json.dumps(checksums, indent=2) + '\n')
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None or len(bundle.namelist()) != len(checksums) + 1:
            raise ValueError('Source ZIP integrity/count failed')
        for name, wanted in checksums.items():
            if hashlib.sha256(bundle.read(name)).hexdigest() != wanted:
                raise ValueError('Source ZIP member differs: ' + name)

    exports = {
        'Mahurat_Paper.pdf': paper / 'Mahurat_Paper.pdf',
        'Research_Figures.pdf': root / 'research/figures/final/Research_Figures.pdf',
        'Research_Quality_Report.pdf': paper / 'Research_Quality_Report.pdf',
        'Research_Quality_Report.md': paper / 'Research_Quality_Report.md',
        'READ_ME_FIRST.md': root / 'research/reproducibility/FINAL_DELIVERY_README.md',
        'FINAL_VALIDATION.json': paper / 'FINAL_VALIDATION.json',
        'TWO_COLUMN_LAYOUT.json': paper / 'TWO_COLUMN_LAYOUT.json',
    }
    exports.update({'Graphical_Abstract.' + suffix: root / 'research/figures/diagrams' / ('00_graphical_abstract.' + suffix)
                    for suffix in ['pdf', 'svg', 'png']})
    for name, source in exports.items():
        shutil.copy2(source, destination / name)
        if sha(source) != sha(destination / name):
            raise ValueError('Delivery copy differs: ' + name)
    delivery_hashes = {name: sha(destination / name) for name in sorted(exports)}
    delivery_hashes[archive.name] = sha(archive)
    (destination / 'SHA256SUMS.json').write_text(json.dumps(delivery_hashes, indent=2) + '\n', encoding='utf-8', newline='\n')
    revision = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    receipt = {
        'delivered_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'edition': 'two-column-publication', 'status': 'Validated and delivered locally',
        'research_artifact_revision': revision, 'local_branch': 'research/validation-and-paper',
        'local_delivery_directory': str(destination),
        'previous_delivery': 'deliveries/20261024-publication-edition.json',
        'paper_pages': validation['documents'][0]['pages'], 'paper_format': 'A4, 10 pt Times, two columns',
        'statistical_figures': 12, 'explanatory_visuals': 4, 'figure_book_pages': 16,
        'analysis_manifest_sha256': validation['analysis_manifest_sha256'],
        'analysis_and_raw_data_unchanged': True,
        'document_validation_sha256': sha(paper / 'FINAL_VALIDATION.json'),
        'archive': {'name': archive.name, 'bytes': archive.stat().st_size, 'sha256': sha(archive),
                    'members': len(checksums) + 1, 'members_individually_verified': len(checksums),
                    'scope': 'Editable presentation, plotting code and frozen numeric tables. Raw responses remain in the preserved full study archive.'},
        'files_sha256': delivery_hashes, 'cloud_upload_performed': False,
        'scope': 'Presentation revision only. Prior publication delivery and its full research archive are preserved unchanged.'}
    for path in [root / 'research/DELIVERY.json', root / 'research/deliveries/20261024-two-column-edition.json',
                 destination / 'DELIVERY.json']:
        path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8', newline='\n')
    status_path = root / 'research/STATUS.json'
    status = json.loads(status_path.read_text())
    status['checked_at_utc'] = receipt['delivered_at_utc']
    status['phase'] = 'Two-column presentation complete; paper, vector figures and source bundle delivered locally'
    status['visual_edition'] = {'paper_pages': receipt['paper_pages'], 'paper_format': 'two columns',
        'statistical_figures': 12, 'explanatory_visuals': 4, 'analysis_unchanged': True}
    status_path.write_text(json.dumps(status, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'directory': str(destination), 'paper_pages': receipt['paper_pages'],
                      'archive_bytes': archive.stat().st_size, 'verified_members': len(checksums)}, indent=2))


if __name__ == '__main__':
    main()
