"""Build the final edition's design diagram (fig01_design) from the 5 November TikZ source.

Only the footer note changes: the final edition records that the authors reviewed the panel-c
materials. Compiles with pdfLaTeX, then pdftocairo (SVG) and pdftoppm (300 dpi PNG); MiKTeX on
Windows ships all three. The 5 November figure files are left unchanged.

    python -B scripts/build_final_design_figure.py --out 'V2 outputs/final-20261108/figures'
"""
import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRESH_SOURCE = ROOT / 'V2 outputs/fresh-gemini-20261105/figures/source/fig01_design.tex'
OLD_NOTE = ('Panel c materials are AI-drafted and unreviewed; their collection was user-authorized as '
            'exploratory. 444 engineering-smoke outputs are excluded.')
NEW_NOTE = 'Panel c materials were reviewed by the authors. 444 engineering-smoke outputs are excluded.'


def tool(name):
    found = shutil.which(name)
    if found:
        return found
    miktex = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/MiKTeX/miktex/bin/x64' / f'{name}.exe'
    if miktex.is_file():
        return str(miktex)
    raise SystemExit(f'{name} not found')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    out = Path(ap.parse_args().out).resolve()
    text = FRESH_SOURCE.read_text(encoding='utf-8')
    if text.count(OLD_NOTE) != 1:
        raise SystemExit('Footer note not found exactly once in the 5 November source')
    text = text.replace(OLD_NOTE, NEW_NOTE)
    (out / 'source').mkdir(parents=True, exist_ok=True)
    (out / 'source/fig01_design.tex').write_text(text, encoding='utf-8', newline='\n')
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / 'fig01_design.tex').write_text(text, encoding='utf-8', newline='\n')
        subprocess.run([tool('pdflatex'), '-interaction=nonstopmode', '-halt-on-error', 'fig01_design.tex'],
                       cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        shutil.copy2(tmp / 'fig01_design.pdf', out / 'fig01_design.pdf')
        subprocess.run([tool('pdftocairo'), '-svg', 'fig01_design.pdf', str(out / 'fig01_design.svg')], cwd=tmp, check=True)
        subprocess.run([tool('pdftoppm'), '-png', '-r', '300', '-singlefile', 'fig01_design.pdf', str(out / 'fig01_design')],
                       cwd=tmp, check=True)
    print('fig01_design built')


if __name__ == '__main__':
    main()
