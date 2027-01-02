"""Makes src/rumours.png and src/rumours.json: every line of Island Rumours drawn with the game's handwriting font, at twice the size of a 1080 screen.

The font is art/2dart/fonts/quikhand.ttf in the game files. Run after a patch that adds lines: python tools/rumours.py <quikhand.ttf>
"""
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC = pathlib.Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(SRC))
import rumours

SIZE, PAD = 23.5, 3     # font size and edge at 1080, measured on grabs

font, rows, at, y = ImageFont.truetype(sys.argv[1], SIZE * 4), [], {}, 0
for text in rumours.RUMOURS:
    x0, y0, x1, y1 = font.getbbox(text)
    w, h = (-(-(n + PAD * 8) // 4) * 4 for n in (x1 - x0, y1 - y0))
    art = Image.new('L', (w, h))
    ImageDraw.Draw(art).text((PAD * 4 - x0, PAD * 4 - y0), text, 255, font=font)
    rows.append(cv2.resize(np.array(art), (w // 2, h // 2), interpolation=cv2.INTER_AREA))
    at[text] = y, w // 2, h // 2
    y += h // 2
width = max(r.shape[1] for r in rows)
cv2.imwrite(str(SRC / 'rumours.png'), np.vstack([np.pad(r, ((0, 0), (0, width - r.shape[1]))) for r in rows]))
(SRC / 'rumours.json').write_text(json.dumps(at, indent=0) + '\n', encoding='utf-8')
