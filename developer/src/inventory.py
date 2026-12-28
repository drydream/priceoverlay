"""The item under the mouse in the inventory: the game colours its cells green, so its size is known and one look at its icon is enough."""
import pathlib

import cv2
import numpy as np

import match as M

COLS, ROWS = 12, 5
RIGHT, TOP = 649.6, 590.3       # left edge of the grid from the right of the game window, and its top, at 1080
WIDEST = 950                    # px at 1080 from the start of a tooltip to the middle of its item, at most (900 on a grab, at the screen edge)
GREEN = .035                    # share of green in a cell under the mouse: measured .041 and up, others up to .002
# left end of a tooltip's title bar, cut at 1440: (picture, middle of the first line below the top of the bar at 1080)
TITLES = (('title-item.png', 54), ('title-unique.png', 77))
FIT = .65                       # match score of a title bar: measured .80 and up, without a tooltip up to .50


def green(core):
    """Share of the background the game draws under the mouse."""
    b, g, r = (core[..., i].astype(np.int16) for i in range(3))
    return ((g > 25) & (g < 75) & (b < 22) & (r < 22) & (g > r + 15) & (g > b + 15)).mean()


def plain_name(name):
    return name.removeprefix('Greater ').removeprefix('Perfect ')


class Bag:
    def __init__(self):
        self.titles = [(M.imread(pathlib.Path(__file__).parent / f, 0), y) for f, y in TITLES]
        self.h = None
        self.forget()

    def forget(self):
        """The mouse left the item."""
        self.area = self.hit = self.spot = self.look = None

    def resize(self, h, matchers):
        """matchers: {(w, h) in cells: match.Matcher} for this screen height."""
        self.k, self.cell, self.matchers = h / 1080, M.CELL * h / 1080, matchers
        self.small = [cv2.resize(t, None, fx=self.k * 3 / 8, fy=self.k * 3 / 8, interpolation=cv2.INTER_AREA) for t, _ in self.titles]    # half size
        self.forget()
        self.h = h      # last: the window's thread looks at it

    def grid(self, w):
        return w - RIGHT * self.k, TOP * self.k

    def under(self, x, y, w):
        """The cell (column, row) at x, y in a game window w px wide, or None."""
        gx, gy = self.grid(w)
        c, r = int((x - gx) // self.cell), int((y - gy) // self.cell)
        return (c, r) if 0 <= c < COLS and 0 <= r < ROWS else None

    def box(self, w):
        """Part of the game window to grab: the grid and a little around it."""
        gx, gy = self.grid(w)
        return round(gx) - 8, round(gy) - 8, min(w, round(gx + COLS * self.cell) + 8), round(gy + ROWS * self.cell) + 8

    def read(self, img, at, w):
        """match() of the item under the mouse in cell `at`, or None. img: a grab of box(w)."""
        gx, gy = (a - b for a, b in zip(self.grid(w), self.box(w)))
        e, n = max(2, round(3 * self.k)), self.cell

        def lit(c, r):
            x, y = gx + c * n, gy + r * n
            return 0 <= c < COLS and 0 <= r < ROWS and green(img[round(y) + e:round(y + n) - e, round(x) + e:round(x + n) - e]) > GREEN
        area, todo = set(), [at]
        while todo:
            c, r = todo.pop()
            if (c, r) not in area and lit(c, r):
                area.add((c, r))
                todo += (c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)
        if not area:
            self.forget()
            return None
        x0, y0, x1, y1 = (f(a[i] for a in area) for f in (min, max) for i in (0, 1))
        area = x0, y0, x1 + 1, y1 + 1
        if area != self.area:
            self.forget()
            self.area = area
        look = cv2.resize(img[round(gy + y0 * n):round(gy + area[3] * n), round(gx + x0 * n):round(gx + area[2] * n)], (12, 12), interpolation=cv2.INTER_AREA).astype(np.int16)
        if self.look is None or np.abs(look - self.look).mean() > 3:
            self.look = look
            m = self.matchers.get((area[2] - x0, area[3] - y0))
            hit = m and m.match(img, gx + x0 * n, gy + y0 * n)
            # the key hints beside the mouse can cover a numeral: they do not change the tier of an item already read
            if M.sure(hit) and not (self.hit and plain_name(hit[0]) == plain_name(self.hit[0])):
                self.hit, self.spot = hit, None
        return self.hit

    def title_box(self, w):
        """Part of the game window where the tooltip of the item under the mouse can start, with its first line."""
        middle = self.grid(w)[0] + (self.area[0] + self.area[2]) / 2 * self.cell
        return max(0, round(middle - WIDEST * self.k)), 0, round(middle + 60 * self.k), self.h

    def title(self, img, w, unique):
        """(x, y) where a price ends left of the first line of the tooltip in img, a grab of title_box(w); None without a tooltip."""
        grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        half = cv2.resize(grey, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(half, self.small[unique], cv2.TM_CCOEFF_NORMED))
        if score < FIT:
            return None
        x, y, r = 2 * x + 6 * self.k, 2 * y + self.titles[unique][1] * self.k, round(7 * self.k)
        text = np.flatnonzero((grey[max(0, round(y) - r):round(y) + r, round(x):] > 105).sum(0) >= 2)
        return (self.title_box(w)[0] + x + text[0] - 8 * self.k, y) if len(text) else None

    def label_spot(self, w):
        """Where the price goes when no tooltip was found: the bottom of the item."""
        gx, gy = self.grid(w)
        x0, _, x1, y1 = self.area
        return gx + (x0 + x1) / 2 * self.cell, gy + y1 * self.cell - 1
