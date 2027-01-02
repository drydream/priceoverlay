"""Island Rumours of the Uncharted Waters window (the ship icons on the Atlas sea): which island each line means and how good it is.

There are only 20 lines, always in the same handwriting, so each line on screen is compared with pictures of all of them.
Ratings are from PoE Price Check (MIT, see LICENSE); island names checked against poe2db.
"""
import json
import pathlib

import cv2
import numpy as np

import match as M

HERE = pathlib.Path(__file__).parent
COLOURS = {'S': '#ffd24a', 'A': '#6fd08c', 'B': '#7db7ff', 'C': '#b8c4d0', 'D': '#d9a066', 'F': '#ff7b72', '-': '#b8c4d0'}
# line in the game: (rating, island, what is there)
RUMOURS = {
    'Fallen stars...': ('S+', 'Moor of Fallen Skies', 'Remnant 8-10 ช่อง rune'),
    'Cold as ice...': ('A+', 'Frigid Bluffs', 'Expedition แบบเก่า'),
    'All that glitters...': ('A', 'Castaway', 'ทองเยอะมาก'),
    'Endless cliffs...': ('A', 'Craggy Peninsula', 'Rarity, Rogue Exile'),
    "Nothin' to drink...": ('A', 'Stagnant Basin', 'บ่อน้ำมัน ระเบิดกว้างขึ้น'),
    'Origin of the fall...': ('A', 'Obscure Island', 'บอส Olroth'),
    'Reflective waters...': ('A', 'The Fractured Lake', 'ฐานแหวนพิเศษ'),
    'Sulphite!': ('A', 'Scorched Cay', 'Rarity เพิ่ม'),
    "Somethin' fishy...": ('B+', 'Barren Atoll', 'ทองเยอะ'),
    'End of the circle...': ('B', 'Sprawling Jungle', 'บอส Medved'),
    'The last to fall...': ('B', 'Mournful Cliffside', 'บอส Vorana'),
    'Stardrinker...': ('B', 'Secluded Temple', 'บอส Uhtred'),
    'Unknown ruins...': ('B', 'Exhumed Ruins', 'Precursor Leyline ได้ region ฟรี'),
    'Wild roaming free...': ('B', 'Lush Isle', 'Exp, Beyond'),
    'A good fellow...': ('C', 'Moment of Zen', 'Nameless Seer ให้ unique สุ่ม'),
    'Almost paradise.': ('C', 'Untainted Paradise', 'Exp อย่างเดียว ไม่ดรอปของ'),
    'Warm but risky...': ('D', 'Grazed Prairie', 'Azmeri wisp, Beyond'),
    "It's dry at least...": ('D', 'Sloughed Gully', 'มอนแรงขึ้น layout แย่'),
    'Bleak and awful...': ('F', 'Bleached Shoals', 'Strongbox'),
    'Crazed Chieftain...': ('-', 'The Jade Isles', 'บอส Manoki ลุ้น Lineage Support')}
Q = .5                      # the title is searched on a copy this small, at 1080
TITLE = .75                 # match of the title "Island Rumours", both softened: .81-.97 on grabs, at most .67 on other screens
FIT = .95, .985, 1.02, 1.055    # the window is not always exactly the same size; 1 is the grab the title was cut from
LINE, LEAD = .65, .1        # match of a line: .72-.94 when right, next best at most .60, an empty row .26
SIZES = .985, 1, 1.015, 1.035, 1.055, 1.075     # the letters are not always exactly the same size
ROWS = 38, 80, 122          # px at 1080 from the middle of the title to each line
HALF, UP, DOWN = 165, 24, 26    # px at 1080 around a line that hold it
EDGE = 185                  # px at 1080 from the middle to the outside of the window


class Rumours:
    def __init__(self):
        self.seen = {}          # {pixels of a line: what it says}, only of the last look
        self.title = M.imread(HERE / 'rumours-title.png', 0)
        sheet = M.imread(HERE / 'rumours.png', 0)       # lines at twice the size of 1080, made by tools/rumours.py
        self.lines = {t: sheet[y:y + h, :w] for t, (y, w, h) in json.loads((HERE / 'rumours.json').read_text(encoding='utf-8')).items()}

    def resize(self, h):
        self.k = k = h / 1080
        scale = lambda a, f: cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
        soft = lambda a, f: cv2.GaussianBlur(scale(a, f), (0, 0), 1)
        self.titles = [(soft(self.title, .75 * Q * f), soft(self.title, .75 * k * f)) for f in FIT]      # the title was cut at 1440
        self.arts = {t: [scale(a, k / 2 * s) for s in SIZES] for t, a in self.lines.items()}

    def find(self, img):
        """Middle (x, y) of the title "Island Rumours" in a grab of the whole game window, or None."""
        soft = lambda a: cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (0, 0), 1)
        best = lambda a, b: cv2.minMaxLoc(cv2.matchTemplate(a, b, cv2.TM_CCOEFF_NORMED))[1::2]
        g = soft(cv2.resize(img, None, fx=Q / self.k, fy=Q / self.k, interpolation=cv2.INTER_AREA))
        (_, (x, y)), big = max(((best(g, small), big) for small, big in self.titles), key=lambda b: b[0][0])
        f, m, (h, w) = self.k / Q, round(5 * self.k), big.shape
        x, y = max(round(x * f) - m, 0), max(round(y * f) - m, 0)
        part = img[y:y + h + 2 * m, x:x + w + 2 * m]
        if part.shape[0] < h or part.shape[1] < w:
            return None
        score, (dx, dy) = best(soft(part), big)
        return (x + dx + w / 2, y + dy + h / 2) if score > TITLE else None

    def read(self, img):
        """[(line, middle x, middle y)] of the open window, or []."""
        at, out, old = self.find(img), [], self.seen
        self.seen = {}
        if not at:
            return out
        for d in ROWS:
            x0, y0 = max(round(at[0] - HALF * self.k), 0), round(at[1] + (d - UP) * self.k)
            ink = 255 - img[y0:round(at[1] + (d + DOWN) * self.k), x0:round(at[0] + HALF * self.k)].max(2)
            if any(n < m for a in self.arts.values() for n, m in zip(ink.shape, a[-1].shape)):      # partly outside the screen
                continue
            key = ink.shape, ink.tobytes()
            if key not in old:
                old[key] = self.line(ink)
            self.seen[key] = old[key]
            if old[key]:
                out.append((old[key], at[0], at[1] + d * self.k))
        return out

    def line(self, ink):
        """The line in this picture of dark ink, or None."""
        fits = sorted(((max(cv2.matchTemplate(ink, a, cv2.TM_CCOEFF_NORMED).max() for a in sizes), t) for t, sizes in self.arts.items()), reverse=True)
        return fits[0][1] if fits[0][0] > LINE and fits[0][0] - fits[1][0] > LEAD else None

    def labels(self, img):
        """read() as overlay labels beside the window, on the side that has room."""
        out = []
        for line, x, y in self.read(img):
            rating, island, what = RUMOURS[line]
            right = x < img.shape[1] * .6
            out.append((x + (EDGE if right else -EDGE) * self.k, y + 10 * self.k, f'{rating}  {island}: {what}', COLOURS[rating[0]], 'sw' if right else 'se'))
        return out
