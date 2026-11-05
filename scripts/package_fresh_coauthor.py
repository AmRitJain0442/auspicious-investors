"""Build the checksummed coauthor review ZIP for the fresh Gemini edition.

Contents: PDFs; editable LaTeX sources, generated macros and figures (PDF/SVG/PNG,
TikZ); fresh result tables, permission tables, audits and comparisons; fresh
compressed raw observations and rosters for all scientific and smoke runs;
campaign/plan/specification files and frozen protocols; analysis code and tests;
the prior frozen tables needed for the fresh/prior comparison; and REPRODUCE.md.
The 477 MB cloud per-run analyses are excluded (derived, redundant; retained in
the repository and private bucket). Every member is listed with its SHA256 in
MANIFEST.json inside the archive; the archive hash is written to PACKAGE.json.
Deterministic: fixed member order and timestamps.
"""
import argparse
import datetime as dt
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = 'V2 results/fresh-gemini-20261105'
OUT = 'V2 outputs/fresh-gemini-20261105'
PREFIX = 'MAHURAT_Fresh_Coauthor_Package/'
INCLUDE = [
    f'{OUT}/README.md', f'{OUT}/paper', f'{OUT}/figures', f'{OUT}/previews', f'{OUT}/verification',
    f'{RES}/README.md', f'{RES}/CAMPAIGN.json', f'{RES}/COLLECTION_PLAN.json', f'{RES}/ANALYSIS_CAMPAIGN.json',
    f'{RES}/COLLECTION_STATUS.json', f'{RES}/evidence', f'{RES}/tables', f'{RES}/permission', f'{RES}/comparison',
    f'{RES}/verification', f'{RES}/validation', f'{RES}/final-preparation', f'{RES}/permission-preparation',
    'research/protocols', 'research/tables/final', 'research/datasets', 'auspicious', 'scripts', 'tests', 'examples',
    'data', 'pyproject.toml', 'research/reproducibility/requirements-analysis.txt', 'README.md', 'GUIDE.md',
]
SKIP_SUFFIX = ('.aux', '.log', '.out', '.blg', '.pyc', '.synctex.gz')
FIXED_TIME = (2026, 11, 6, 0, 0, 0)

REPRODUCE = """# Reproducing the fresh MAHURAT edition

Authors: Arnav Panda and Amrit Lahari. Exploratory coauthor draft; not
independently reviewed or accepted. Nothing here calls a model or needs cloud
credentials.

1. Python 3.12 on Linux/macOS/WSL (the collector package imports fcntl):
   `python -m pip install -r research/reproducibility/requirements-analysis.txt`
2. Verify every archived observation:
   `python -B scripts/verify_fresh_evidence.py --out /tmp/audit.json`
   (expects 56,568 recorded: 56,552 valid, 15 invalid, 1 error).
3. Recollection analysis (47,352 observations; compare with the shipped tables):
   `python -B scripts/analyze_validation_campaign.py --campaign 'V2 results/fresh-gemini-20261105/ANALYSIS_CAMPAIGN.json' --evidence-root 'V2 results/fresh-gemini-20261105/evidence' --out /tmp/tables`
4. Permission/order study (9,216, separate):
   `python -B scripts/analyze_fresh_permission.py --out /tmp/permission`
   (the cloud comparison needs the repository's per-run-analysis folder; the
   shipped `permission/tables` are the reference).
5. FinQA execution audit and fresh/prior joins:
   `python -B scripts/verify_finqa_predictions.py --campaign 'V2 results/fresh-gemini-20261105/CAMPAIGN.json' --evidence-root 'V2 results/fresh-gemini-20261105/evidence' --out /tmp/finqa`
   `python -B scripts/compare_fresh_prior.py --out /tmp/comparison`
6. Figures, traced numbers and PDFs (pdfLaTeX + BibTeX, TikZ):
   `python -B scripts/plot_fresh_campaign.py --out /tmp/figures`
   `python -B scripts/build_fresh_paper_assets.py --out 'V2 outputs/fresh-gemini-20261105/paper/generated'`
   `python -B scripts/build_fresh_paper.py`

Read `V2 outputs/fresh-gemini-20261105/README.md` for findings and limitations,
and `MANIFEST.json` for every member's SHA256. The permission/order materials are
AI-drafted and unreviewed; `empirical_use_permitted` remains false.
"""


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def members():
    files = []
    for item in INCLUDE:
        path = ROOT / item
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files += [p for p in path.rglob('*') if p.is_file() and not p.name.endswith(SKIP_SUFFIX)
                      and '__pycache__' not in p.parts]
        else:
            raise FileNotFoundError(item)
    return sorted(set(files), key=lambda p: p.relative_to(ROOT).as_posix())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--zip', default=str(ROOT / 'runs' / 'fresh-gemini-20261105' / 'package' /
                                         'MAHURAT_Fresh_Coauthor_Package.zip'))
    ap.add_argument('--receipt', default=str(ROOT / OUT / 'coauthor-package' / 'PACKAGE.json'))
    a = ap.parse_args()
    target = Path(a.zip)
    target.parent.mkdir(parents=True, exist_ok=True)
    files = members()
    manifest = {p.relative_to(ROOT).as_posix(): {'sha256': sha(p), 'bytes': p.stat().st_size} for p in files}
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, text in (('REPRODUCE.md', REPRODUCE), ('MANIFEST.json', json.dumps(
                {'scope': __doc__.strip(), 'files': manifest}, indent=1) + '\n')):
            info = zipfile.ZipInfo(PREFIX + name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, text)
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(PREFIX + rel, FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED if p.suffix in ('.gz', '.zip', '.png', '.pdf') else zipfile.ZIP_DEFLATED
            with open(p, 'rb') as f:
                z.writestr(info, f.read())
    # verify by re-reading every member
    with zipfile.ZipFile(target) as z:
        bad = [n for n, m in manifest.items() if hashlib.sha256(z.read(PREFIX + n)).hexdigest() != m['sha256']]
        count = len(z.namelist())
    if bad:
        raise ValueError(f'ZIP member mismatch: {bad[:3]}')
    receipt = {'archive': target.name, 'bytes': target.stat().st_size, 'sha256': sha(target), 'members': count,
               'payload_files': len(manifest), 'built_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
               'verified_member_hashes': True, 'excluded': 'per-run cloud analyses (derived, 477 MB); LaTeX aux/log; bytecode',
               'authors': ['Arnav Panda', 'Amrit Lahari'],
               'status': 'Exploratory coauthor draft; not independent review, preregistration or venue acceptance.'}
    out = Path(a.receipt)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    (out.parent / 'MANIFEST.json').write_text(json.dumps({'files': manifest}, indent=1) + '\n', encoding='utf-8')
    (out.parent / 'SHA256SUMS').write_text(f"{receipt['sha256']}  {target.name}\n", encoding='utf-8')
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
