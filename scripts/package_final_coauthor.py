"""Build the checksummed coauthor ZIP for the final edition with the fresh-edition packager.

Same deterministic archive and per-member verification as scripts/package_fresh_coauthor.py, with
the final outputs and the follow-up evidence added. Cloud per-run analyses, SQLite checkpoints and the
earlier edition's PDFs stay out of the archive; they are in the repository or the private bucket.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('pfc', ROOT / 'scripts/package_fresh_coauthor.py')
pfc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pfc)

OUT = 'V2 outputs/final-20261108'
RES = 'V2 results/fresh-gemini-20261105'
ADD = 'V2 results/heldout-boundary-20261107'
pfc.PREFIX = 'MAHURAT_Final_Coauthor_Package/'
pfc.INCLUDE = [
    f'{OUT}/README.md', f'{OUT}/paper', f'{OUT}/figures', f'{OUT}/previews', f'{OUT}/verification',
    f'{RES}/README.md', f'{RES}/CAMPAIGN.json', f'{RES}/COLLECTION_PLAN.json', f'{RES}/ANALYSIS_CAMPAIGN.json',
    f'{RES}/COLLECTION_STATUS.json', f'{RES}/evidence', f'{RES}/tables', f'{RES}/permission', f'{RES}/comparison',
    f'{RES}/verification', f'{RES}/validation', f'{RES}/final-preparation', f'{RES}/permission-preparation',
    ADD, 'research/protocols', 'research/tables/final', 'research/datasets', 'auspicious', 'scripts', 'tests',
    'examples', 'data', 'pyproject.toml', 'research/reproducibility/requirements-analysis.txt', 'README.md', 'GUIDE.md',
]
pfc.REPRODUCE = """# Reproducing the final MAHURAT edition

Authors: Arnav Panda and Amrit Lahari. Exploratory author version; not independently reviewed or
accepted. Nothing here calls a model or needs cloud credentials.

1. Python 3.12 on Linux/macOS/WSL (the collector package imports fcntl):
   `python -m pip install -r research/reproducibility/requirements-analysis.txt`
2. Verify the 5 November observations: `python -B scripts/verify_fresh_evidence.py --out /tmp/audit.json`
3. Verify and analyse the 7 November follow-ups (8,544 observations):
   `python -B scripts/analyze_heldout_runs.py --out /tmp/heldout`
4. Figures, traced numbers and PDFs (pdfLaTeX + BibTeX):
   `python -B scripts/plot_final_figures.py --out /tmp/figures`
   `python -B scripts/build_final_design_figure.py --out /tmp/figures` (pdfLaTeX + poppler)
   `python -B scripts/build_final_paper_assets.py --out 'V2 outputs/final-20261108/paper/generated'`
   `python -B scripts/build_fresh_paper.py --paper 'V2 outputs/final-20261108/paper' --figures 'V2 outputs/final-20261108/figures' --root 'V2 outputs/final-20261108' --job-prefix MAHURAT_Final`

Read `V2 outputs/final-20261108/README.md` for findings and limitations and `MANIFEST.json` for every
member's SHA256. The authors reviewed the permission and boundary materials and all translations
(`research/protocols/author-materials-review.json`).
"""
sys.argv += ['--zip', str(ROOT / 'runs/final-20261108/package/MAHURAT_Final_Coauthor_Package.zip'),
             '--receipt', str(ROOT / OUT / 'coauthor-package/PACKAGE.json')]
pfc.main()
