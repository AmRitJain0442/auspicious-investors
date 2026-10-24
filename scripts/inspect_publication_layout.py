"""Render current publication pages and audit page bounds and body columns.

This produces evidence for visual inspection; it does not certify readability
or record a visual review automatically. Requires PyMuPDF and Pillow.
"""
import argparse
import hashlib
import json
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default='runs/two-column-review')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = root / args.out
    out.mkdir(parents=True, exist_ok=True)
    path = root / 'research/paper/Mahurat_Paper.pdf'
    pages, thumbnails = [], []
    with pymupdf.open(path) as doc:
        for index, page in enumerate(doc, 1):
            outside, crossings, left, right = [], [], 0, 0
            gutter_left, gutter_right = page.rect.width / 2 - 8.64, page.rect.width / 2 + 8.64
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    for span in line['spans']:
                        text = span['text'].strip()
                        if not text:
                            continue
                        x0, y0, x1, y1 = span['bbox']
                        if x0 < -1 or y0 < -1 or x1 > page.rect.width + 1 or y1 > page.rect.height + 1:
                            outside.append(text)
                        # Body paragraphs use 10 pt Times. Full-width abstract,
                        # table/figure captions and diagrams have different sizes.
                        if (9.9 <= span['size'] <= 10.1 and len(text) > 30 and
                                y0 > 140 and 'NimbusRomNo9L-Regu' in span['font']):
                            # microtype intentionally protrudes punctuation and
                            # glyph edges slightly beyond the nominal column.
                            if x1 <= gutter_left + 2.5:
                                left += 1
                            elif x0 >= gutter_right - 2.5:
                                right += 1
                            else:
                                crossings.append({'text': text, 'bbox': span['bbox']})
            preview = out / f'paper-{index:02}.png'
            page.get_pixmap(dpi=144).save(preview)
            thumb = Image.open(preview).convert('RGB')
            thumb.thumbnail((310, 440))
            tile = Image.new('RGB', (330, 475), '#E7E9EC')
            tile.paste(thumb, ((330 - thumb.width) // 2, 8))
            ImageDraw.Draw(tile).text((12, 451), f'Page {index}', fill='black')
            thumbnails.append(tile)
            extracted = page.get_text()
            pages.append({'page': index, 'words': len(extracted.split()),
                          'text_outside_page': outside, 'body_spans_left': left,
                          'body_spans_right': right, 'body_gutter_crossings': crossings,
                          'preview_sha256': hashlib.sha256(preview.read_bytes()).hexdigest()})
    for first in range(0, len(thumbnails), 6):
        sheet = Image.new('RGB', (990, 950), 'white')
        for offset, tile in enumerate(thumbnails[first:first + 6]):
            sheet.paste(tile, ((offset % 3) * 330, (offset // 3) * 475))
        sheet.save(out / f'pages-{first+1:02}-{min(first+6, len(thumbnails)):02}.png')
    report = {'paper_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'optical_margin_tolerance_pt': 2.5,
              'pages': pages, 'scope': 'Automated geometry plus rendered previews; inspect images separately.'}
    (out / 'LAYOUT_REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    problems = [p for p in pages if p['text_outside_page'] or p['body_gutter_crossings'] or p['words'] < 20]
    if problems:
        raise ValueError('Inspect page geometry: ' + repr(problems))
    if not any(p['body_spans_left'] > 20 and p['body_spans_right'] > 20 for p in pages):
        raise ValueError('Could not verify actual two-column body text')
    print(f'Rendered {len(pages)} pages; no page overflow, body-column crossing or near-empty page.')


if __name__ == '__main__':
    main()
