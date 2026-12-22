"""Abyss stash tab: every item has its own fixed place, so a place gets a price once its icon is really there."""
import cv2
import numpy as np

import match as M

SIZE = 52       # px of an icon at 1080
SEEN = .62      # match score; the item must also be the one that belongs there
# centre of each place at 1080. shortcut: the unknown place at 333, 210 is left out, add it when someone owns that item;
# a tab inside a folder may sit lower, then nothing matches and no label shows
ABYSS = {'Preserved Cranium': (333, 310),
         'Gnawed Jawbone': (266, 377), 'Preserved Jawbone': (333, 377), 'Ancient Jawbone': (399, 377),
         'Gnawed Collarbone': (234, 443), 'Preserved Collarbone': (300, 443), 'Ancient Collarbone': (366, 443), 'Altered Collarbone': (433, 443),
         'Gnawed Rib': (266, 509), 'Preserved Rib': (333, 509), 'Ancient Rib': (399, 509),
         'Preserved Vertebrae': (333, 576),
         'Omen of Abyssal Echoes': (102, 674), 'Omen of the Sovereign': (168, 674), 'Omen of the Liege': (234, 674), 'Omen of the Blackblooded': (301, 674),
         'Omen of Putrefaction': (367, 674), 'Omen of Light': (433, 674), 'Omen of Sinistral Necromancy': (499, 674), 'Omen of Dextral Necromancy': (565, 674)}


def owned(core):
    """An owned item lies on blue (green under the mouse); an empty place shows a faint icon on grey or brown."""
    n = len(core)
    e, w = round(n * .1), round(n * .2)
    b, g, r = np.median(np.concatenate([core[e:w, n // 2:-e].reshape(-1, 3), core[-w:-e, e:-e].reshape(-1, 3)]), 0)
    return max(b, g) - r > 8


class Tab:
    def __init__(self, items, places=ABYSS):
        self.icons = {n: items[n]['icon'] for n in places if n in items}
        self.places = {n: places[n] for n in self.icons}

    def resize(self, h):
        self.k = h / 1080
        self.size = SIZE * self.k
        self.matcher = M.Matcher(self.icons, self.size) if self.icons else None
        self.last, self.found = None, []

    def box(self):
        xs, ys = zip(*(self.places or ABYSS).values())
        m = SIZE
        return tuple(round(v * self.k) for v in (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m))

    def read(self, img):
        """[(name, x, bottom y in the game window)] of the owned items, or [] when the tab is not open."""
        now = cv2.resize(img, (120, 108), interpolation=cv2.INTER_AREA).astype(np.int16)
        if self.last is not None and np.abs(now - self.last).max() < 12:
            return self.found
        self.last, found, n = now, [], round(self.size)
        x0, y0 = self.box()[:2]
        for name, (x, y) in self.places.items():
            cx, cy = x * self.k, y * self.k
            left, top = round(cx - self.size / 2 - x0), round(cy - self.size / 2 - y0)
            if owned(img[top:top + n, left:left + n]):
                hit = self.matcher.match(img, left, top)
                if hit and hit[0] == name and hit[1] > SEEN:
                    found.append((hit[1], (name, cx, cy + self.size / 2)))
        # one weak match can be chance
        self.found = [f for _, f in found] if len(found) > 1 or found and found[0][0] > M.SURE else []
        return self.found
