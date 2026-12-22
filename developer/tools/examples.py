"""Makes src/example-*.png, the pictures the control window shows when a part is ticked: a test sample with the labels drawn on it.

Run after python src/prices.py: python tools/examples.py
"""
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import overlay
import prices

SAMPLES = ROOT / 'tests' / 'samples'
WIDTH = 520     # px of the saved picture


def draw(page, labels, size, crop):
    """Labels as overlay.Overlay.draw() makes them, on page (BGR, game window px); returns crop (x0, y0, x1, y1) of it, grown to hold every label."""
    img = Image.fromarray(cv2.cvtColor(page, cv2.COLOR_BGR2RGB))
    crop = list(crop)
    d, font = ImageDraw.Draw(img), ImageFont.truetype('segoeuib.ttf', size)
    for x, y, text, colour, anchor in labels:
        box = d.textbbox((x, y), text, font=font, anchor={'s': 'md', 'sw': 'ld'}[anchor])
        d.rectangle((box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2), fill='#101014', outline=colour)
        d.text((x, y), text, fill=colour, font=font, anchor={'s': 'md', 'sw': 'ld'}[anchor])
        crop = [min(crop[0], box[0] - 10), min(crop[1], box[1] - 10), max(crop[2], box[2] + 10), max(crop[3], box[3] + 10)]
    img = img.crop(crop)
    return img.resize((WIDTH, round(img.height * WIDTH / img.width)), Image.LANCZOS)


def main():
    rd = overlay.Reader(prices.load(offline=True), prices.by_name())

    # Favours: the sample is box() at 1440
    rd.resize(1440)
    snip = cv2.imread(str(SAMPLES / 'real0.png'))
    x0, y0, x1, y1 = rd.box()
    page = np.zeros((y1, x1, 3), np.uint8)
    page[y0:y0 + snip.shape[0], x0:x0 + snip.shape[1]] = snip
    out = [draw(page, rd.favours(snip), round(rd.cell * .27), (x0, y0, x0 + snip.shape[1], y0 + snip.shape[0]))]

    # rune book and Abyss tab: put on a 1080 screen where the tests put them
    rd.resize(1080)
    for name, at, read, box in (('book.png', (3, 57), rd.expedition, rd.book.box()), ('abyss.png', (40, 240), rd.stash, rd.abyss.box())):
        snip = cv2.imread(str(SAMPLES / name))
        page = np.zeros((1080, 1920, 3), np.uint8)
        (x, y), (h, w) = at, snip.shape[:2]
        page[y:y + h, x:x + w] = snip
        labels = read(page[box[1]:box[3], box[0]:box[2]])
        assert labels, name
        out.append(draw(page, labels, round(rd.cell * .27), (x, y, x + w, y + h)))

    for part, img in zip(('favours', 'expedition', 'abyss'), out):
        img.save(ROOT / 'src' / f'example-{part}.png', optimize=True)
        print(part, img.size)


if __name__ == '__main__':
    main()
