"""The item list of the Currency Exchange ("I Have" / "I Want"): boxes in three columns that scroll, each with an icon and a name.

The columns stay in place; the rows are found by the outline of their boxes, then icons name the items.
"""
import cv2
import numpy as np

import match as M

COLS, BOX, ICON = (404.5, 627.3, 850), (215.3, 39.4), 39    # left of each column, box size and icon size at 1080
TOP, BOTTOM = 136, 906      # the part of the panel that shows rows
ROW = 47                    # rows are never closer than this
Q = .5                      # boxes are found on a copy this small, at 1080
SEEN = .38                  # fit of a box outline: open lists gave .45 to .8 in the best column of each row; icons decide after that
OPEN = .45                  # the best box with a known item must fit this well: open lists gave .7, an item of a stash tab in the same spot .40
EDGE = 5                    # px of panel kept around the box in its picture
BACK = np.array([15, 15, 15], np.float32)   # behind the icons (BGR)
COUNTS = .25, .75           # width of a stack count of one digit, and of up to four: hiding more than needed hides what tells Bloodvials apart
CLEAR, BETTER = .92, .04    # match scores: good enough with the narrow count; lead that the wide one needs
LEAST = .78                 # match score: an item without a price, seen as another one, gave .75; the worst right one .81


def frame():
    """Picture of an empty box and a mask that leaves its inside out, at Q of 1080."""
    s = 8
    w, h = (round((v + 2 * EDGE) * s) for v in BOX)
    p, line = EDGE * s, 6
    pic, mask = np.full((h, w), 85, np.uint8), np.full((h, w), 255, np.uint8)
    pic[p - line:line - p, p - line:line - p] = 110     # bright line, dark line, inside
    pic[p:-p, p:-p] = 20
    pic[p + line:-p - line, p + line:-p - line] = 55
    pic[p:-p, p:p + ICON * s] = 17
    mask[p + 32:-p - 32, p + 32:-p - 32] = 0
    size = round(w * Q / s), round(h * Q / s)
    return cv2.resize(pic, size, interpolation=cv2.INTER_AREA), cv2.resize(mask, size, interpolation=cv2.INTER_NEAREST)


class Exchange:
    def __init__(self, items):
        """items: prices.load()"""
        self.icons = {n: i['icon'] for n, i in items.items() if not i.get('unique')}
        self.frame, self.mask = frame()

    def resize(self, h):
        self.k = h / 1080
        self.matchers = [M.Matcher(self.icons, ICON * self.k, back=BACK, count=c) for c in COUNTS]
        self.last, self.small, self.shown = None, None, []

    def box(self):
        """Part of the game window to grab."""
        m = EDGE + 5
        return tuple(round(v * self.k) for v in (COLS[0] - m, TOP - m, COLS[-1] + BOX[0] + m, BOTTOM + m))

    def rows(self, img):
        """[(top y at 1080, fit of the box in each column)] of the rows that are fully in view."""
        x0, y0 = (v / self.k for v in self.box()[:2])
        g = cv2.cvtColor(cv2.resize(img, None, fx=Q / self.k, fy=Q / self.k, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        w, fits = self.frame.shape[1], []
        for x in COLS:
            at = round((x - EDGE - x0) * Q)
            part = g[:, max(0, at - 2):at + w + 2]
            f = cv2.matchTemplate(part, self.frame, cv2.TM_CCOEFF_NORMED, mask=self.mask)
            fits.append(np.where(np.isfinite(f), f, 0).max(1))
        fits = np.array(fits)
        fit, out, gap = fits.max(0), [], int((ROW - 6) * Q)
        while fit.max() > SEEN:
            at = int(fit.argmax())
            a, b, c = fit[max(at - 1, 0)], fit[at], fit[min(at + 1, len(fit) - 1)]
            y = (at + (a - c) / (2 * min(a - 2 * b + c, -1e-6)) * (0 < at < len(fit) - 1)) / Q + EDGE + y0     # top of the curve through the peak
            out.append((y, fits[:, max(at - 1, 0):at + 2].max(1)))
            fit[max(0, at - gap):at + gap + 1] = 0
        return sorted(out, key=lambda r: r[0])

    def match(self, img, x, y):
        """Matcher.match() of the box whose top left is at x, y in img."""
        hit = self.matchers[0].match(img, x, y)
        if hit and hit[1] < CLEAR:      # maybe digits in the way
            wide = self.matchers[1].match(img, x, y)
            if wide and wide[1] > hit[1] + BETTER:
                return wide
        return hit

    def read(self, img):
        """[(match.Matcher hit, centre x, bottom y in the game window)] for a grab of box(); [] when the list is closed or still scrolling."""
        small = cv2.resize(img, (96, 90), interpolation=cv2.INTER_AREA).astype(np.int16)
        if self.small is not None and np.abs(small - self.small).max() < 12:
            return self.shown       # nothing moved
        rows, last = self.rows(img), self.last
        self.last, self.small, self.shown = rows, None, []
        if last is None or len(last) != len(rows) or any(abs(a - b) > 1 for (a, _), (b, _) in zip(last, rows)):
            return []               # labels would land beside rows that move; read at the next look
        x0, y0 = self.box()[:2]
        best = 0
        for y, fits in rows:
            for x, fit in zip(COLS, fits):
                hit = self.match(img, x * self.k - x0, y * self.k - y0)
                if M.sure(hit) and hit[1] > LEAST:
                    best = max(best, fit)
                    self.shown.append((hit, (x + ICON / 2) * self.k, (y + ICON) * self.k))
        if best < OPEN:
            self.shown = []
        self.small = small
        return self.shown
