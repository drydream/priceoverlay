"""Makes src/example-*.png, the pictures the control window shows when a part is ticked: a test sample with the labels drawn on it.

Run after python src/prices.py: python tools/examples.py [part ...]
"""
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import bag
import overlay
import paint
import prices

SAMPLES = ROOT / 'tests' / 'samples'
WIDTH = 520     # px of the saved picture


def draw(page, labels, rd, crop, board):
    """Labels as overlay.Overlay.draw() makes them, on page (BGR, game window px); returns crop (x0, y0, x1, y1) of it, grown to hold every label."""
    img = Image.fromarray(cv2.cvtColor(page, cv2.COLOR_BGR2RGB))
    top, x, y = paint.picture(labels, rd.cell, board, {n: i['icon'] for n, i in rd.items.items()})
    img.paste(top, (x, y), top)
    img = img.crop((min(crop[0], x - 7), min(crop[1], y - 7), max(crop[2], x + top.width + 7), max(crop[3], y + top.height + 7)))
    width = round(WIDTH * img.width / (crop[2] - crop[0]))      # the list beside the window makes it wider, not smaller
    return img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)


def main():
    rd = overlay.Reader(prices.load(offline=True), prices.by_name())
    # (picture, sample, screen height it was cut at, its top left there, reader); -pad: the controller UI
    kbd = (round(overlay.ANCHOR[0] * 4 / 3) - 12, round(overlay.ANCHOR[1] * 4 / 3) - 12)     # the Favours grab box at 1440 when the samples were cut
    shots = [('favours', 'real0.png', 1440, kbd, 'favours'), ('favours-pad', 'favours-pad.png', 1080, (187, 125), 'favours'),
             ('expedition', 'book.png', 1080, (3, 57), 'expedition'), ('expedition-pad', 'book-pad.png', 1080, (0, 180), 'expedition'),
             ('abyss', 'abyss.png', 1080, (40, 240), 'stash'), ('abyss-pad', 'abyss-pad.png', 1080, (210, 90), 'stash'),
             ('ritual_tab', 'ritual_tab.png', 1080, (92, 134), 'stash'), ('ritual_tab-pad', 'ritual_tab-pad.png', 1080, (314, 176), 'stash'),
             ('essence', 'essence.png', 1080, (25, 123), 'stash'), ('essence-pad', 'essence-pad.png', 1080, (248, 165), 'stash'),
             ('delirium', 'delirium.png', 1080, (65, 165), 'stash'), ('delirium-pad', 'delirium-pad.png', 1080, (288, 206), 'stash'),
             ('expedition_tab', 'expedition_tab.png', 1080, (0, 161), 'stash'), ('expedition_tab-pad', 'expedition_tab-pad.png', 1080, (222, 202), 'stash'),
             ('fragment', 'fragment.png', 1440, (40, 287), 'stash'), ('fragment-pad', 'fragment-pad.png', 1440, (337, 343), 'stash'),
             ('rune', 'rune.png', 1440, (30, 240), 'stash'), ('rune-pad', 'rune-pad.png', 1440, (330, 296), 'stash'),
             ('exchange', 'exchange.png', 1440, (525, 172), 'exchange'),
             ('bag', 'bag.png', 1440, (1660, 740), 'bag'), ('bag-pad', 'bag-pad.png', 1080, (1090, 530), 'bag'),
             ('rumours', 'rumours2.png', 1080, (200, 200), 'rumours')]
    for part, name, h, (x, y), how in shots:
        if sys.argv[1:] and part not in sys.argv[1:]:
            continue
        rd.resize(h)
        snip = cv2.imread(str(SAMPLES / name))
        page = np.zeros((h, h * 16 // 9, 3), np.uint8)
        sh, sw = snip.shape[:2]
        page[y:y + sh, x:x + sw] = snip
        b = {'favours': rd.box, 'expedition': rd.book.box, 'stash': lambda: rd.stash_box({}), 'exchange': rd.market.box, 'bag': lambda: bag.area('bag', h * 16 // 9, h), 'rumours': lambda: (0, 0, h * 16 // 9, h)}[how]()
        grab = page[b[1]:b[3], b[0]:b[2]]
        if how in ('exchange', 'favours'):
            getattr(rd, how)(grab)      # the first look only notes what is there
        rd.totals = []
        labels = {'favours': rd.favours, 'expedition': rd.expedition, 'stash': lambda g: rd.stash(g, {}), 'exchange': rd.exchange, 'bag': lambda g: rd.grid(g, 'bag', b[0]), 'rumours': rd.rumours.labels}[how](grab)
        assert labels, name
        img = draw(page, labels + rd.totals, rd, (x, y, x + sw, y + sh), rd.board(page.shape[1]) if how == 'favours' else None)
        img.save(ROOT / 'src' / f'example-{part}.png', optimize=True)
        print(part, len(labels), img.size)


if __name__ == '__main__':
    main()
