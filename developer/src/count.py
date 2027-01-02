"""Stack count in the top left corner of an item. Digit shapes and score limits are from Path Of Everything (MIT, see LICENSE)."""
import cv2
import numpy as np

CELL = 52.67            # cell size the shapes were measured at
W, H = 46, 22           # corner that holds the count, at that size
SURE, GAP = .72, .05    # score of a digit; lead over the next best shape at the same place
MAYBE = .68             # something like a digit is here: the count cannot be trusted
FLAT = 50               # variance below this: no strokes here
GROW = 1, 1.025          # special stash tabs draw the count a little larger
NEXT = .6               # the same for a digit after another one: 12 must not become 1
FIRST = 6               # the first digit starts at 4-6 px: further right it is the second one
LEAST = 2               # votes needed
# brightness 0-f of each pixel, with the dark outline
SHAPES = {
    '0': '00000000000 00005b80000 000cfbff700 00ae006fd00 00ea020bf50 06f80008f80 09e90000f80 07fa0007f70 00fc020af00 00cf700e900 010dfddb020 00106700000 00000000000',
    '1': '000000 000770 08efe0 087ee0 000ee0 000ee0 000ee0 000ee0 000ee0 000ee0 000de0 000000',
    '2': '00000000 09ddc700 0f90de00 0000cf00 0000ce00 0000f900 000cc000 00ae0000 07c00000 0fffff90 00000000',
    '3': '000000000 009ddd700 00fa0ee00 00000be00 00000e900 0000fe700 00000df00 000009f80 00000af70 00000ed00 06bceb000 008700000 000000000',
    '4': '000000000 00000da00 0000dfb00 0008cfb00 000e0fc00 00cb0fb00 00e00fb00 0bebbfec0 0abbbfe90 00000fa00 00000fb00 000009600 000000000',
    '5': '00000000 09eeed00 0bcbb800 0b800000 0cdb6000 068df900 0000df00 0000cf80 0000cf00 0000fc00 0acfb000 08900000 00000000',
    '6': '000000000 0009eee70 007fa0070 00cd00000 00fa08000 08fccef70 08f900fd0 08f800de0 06fa00dc0 00de00f80 008edeb00 000080000 000000000',
    '7': '00000000 0ffffee0 03775ca0 00003e40 00009c00 0002e500 0007d100 000c8000 005e2000 00ba0000 05f30000 06500000 00000000',
    '8': '00000000 05853880 0bc007e0 0bf70ab0 05ffcc00 008ffd00 06e6dfe0 0ca00df0 0d8000f0 0db00af0 06eede90 00077000 00000000',
    '9': '000000000 0126c8300 02ed8ef40 0ad106fc0 0fa011bf0 0fb010af0 0fe3009f0 0bfd55df0 01acd8cf0 010000bf0 000006f70 09646dd10 07edf9210 000000000'}


def prepare(art):
    """(shape, mask, pixels in the mask): only the digit and its dark outline count, so glowing art behind it does not."""
    a = np.array([[int(c, 16) for c in row] for row in art.split()], np.float32)
    mask = cv2.dilate((a >= 5).astype(np.float32), np.ones((3, 3), np.uint8))
    a = (a - (a * mask).sum() / mask.sum()) * mask
    return a / np.sqrt((a * a).sum()), mask, mask.sum()


SHAPES = {d: prepare(art) for d, art in SHAPES.items()}


def best(a, xs, ys):
    """(score, next best score, digit, x, y, width) of the digit that starts inside xs, ys."""
    found = []
    x0, y0 = max(xs[0], 0), max(ys[0], 0)
    for d, (shape, mask, n) in SHAPES.items():
        h, w = shape.shape
        part = a[y0:ys[1] + h, x0:xs[1] + w]
        if part.shape[0] < h or part.shape[1] < w:
            continue
        fit, total, squares = (cv2.matchTemplate(p, t, cv2.TM_CCORR) for p, t in ((part, shape), (part, mask), (part * part, mask)))
        spread = squares - total * total / n
        _, v, _, (x, y) = cv2.minMaxLoc(np.where(spread > FLAT * n, fit / np.sqrt(np.maximum(spread, 1)), 0))
        found.append((v, d, x + x0, y + y0, w))
    found.sort(reverse=True)
    return (found[0][0], found[1][0] if len(found) > 1 else 0, *found[0][1:]) if found else (0, 0, '', 0, 0, 0)


def digits(a):
    f = best(a, (2, 8), (1, 8))
    if f[0] >= SURE and f[3] > 5:       # the clearest digit can be the second one
        left = best(a, (2, f[3] - 4), (f[4] - 4, f[4] + 3))
        if left[0] >= MAYBE and abs(left[3] + left[5] - 2 - f[3]) <= 2:
            f = left
    out = []
    while len(out) < 4 and f[0] >= (NEXT if out else MAYBE):
        if f[0] - f[1] < GAP:           # the next best can be the digit after this one
            f = best(a, (f[3] - 1, f[3] + 1), (1, 8))
        out.append(f)
        end = f[3] + f[5] - 2
        a[:, :end + 1] = 0
        f = best(a, (end - 1, end + 2), (f[4] - 3, f[4] + 4))
    return out


def value(got):
    """The number, None when a digit is in doubt or the first one is missing."""
    if not got or any(d[0] < SURE or d[0] - d[1] < GAP for d in got) or got[0][2] == '0' or got[0][3] > FIRST:
        return None
    return int(''.join(d[2] for d in got))


def read(img, x, y, cell, bare=1):
    """Stack count of the item whose cell starts at x, y; `bare` when there is none, None when it cannot be read.
    Strokes are 1-2 px wide and blur when half a pixel off, so several shifts and sizes vote."""
    left, top = max(round(x) - 2, 0), max(round(y) - 2, 0)
    dark = img[top:round(y + H * cell / CELL) + 6, left:round(x + W * cell / CELL) + 6].min(2).astype(np.float32)
    votes = []
    for grow in GROW:
        step = cell * grow / CELL
        for dx, dy in (0, 0), (.5, .5), (.5, 0), (0, .5):
            m = np.float32([[step / 2, 0, x - left + (dx + .25) * step - .5], [0, step / 2, y - top + (dy + .25) * step - .5]])
            fine = cv2.warpAffine(dark, m, (W * 2, H * 2), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            got = digits(cv2.resize(fine, (W, H), interpolation=cv2.INTER_AREA))
            votes.append((value(got), len(got)))
    if not any(n for _, n in votes):
        return bare
    sure = [v for v, _ in votes if v is not None]
    tally = sorted(((sure.count(v), v) for v in set(sure)), reverse=True)
    most = max(n for _, n in votes)
    if not tally or tally[0][0] < LEAST or len(tally) > 1 and tally[1][0] * 2 > tally[0][0]:
        return None
    if len(str(tally[0][1])) < most and sum(n == most for _, n in votes) * 3 >= len(votes):     # many saw one digit more
        return None
    return tally[0][1]
