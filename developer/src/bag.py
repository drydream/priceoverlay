"""Finds the grid of the inventory and of ordinary stash tabs by its thin lines, wherever the panel is (keyboard or controller UI, tab in a folder)."""
import cv2
import numpy as np

LINE = 4        # how much brighter than both sides a grid line is, of 255
EDGE = 2        # the same for the outer lines, which touch the frame of the panel (3 on a grab of the controller UI)
MISSING = 6     # one line in this many may be hidden by items
# {part: (x from, x to, y from, y to, columns, rows)} at 1080: where to look, x from the right edge when negative.
# The y range is inside the grid wherever the panel is, so every row of it crosses all the upright lines.
PLACES = {'bag': (-960, 0, 600, 810, 12, 5), 'tab': (0, 1150, 260, 640, 12, 12)}


def ridge(part, axis):
    """For every column (axis 0) or row (axis 1) of a grey picture: how much brighter it is than what is beside it."""
    p = part if axis == 0 else part.T
    p = p.astype(np.int16)
    out = np.zeros(p.shape[1], np.float32)
    out[2:-2] = np.median(np.minimum(p[:, 2:-2] - p[:, :-4], p[:, 2:-2] - p[:, 4:]), 0)
    return out


def comb(line, pitch, n):
    """Start of n + 1 lines `pitch` apart, or None. The outer two must show."""
    near = cv2.dilate(line.reshape(1, -1), np.ones((1, 3), np.uint8)).ravel()     # a line may be a px off
    at = np.round(np.arange(n + 1) * pitch).astype(int)
    if len(line) <= at[-1]:
        return None
    hits = np.stack([near[a:len(near) - at[-1] + a] for a in at])
    on = hits > LINE
    on[[0, -1]] = hits[[0, -1]] > EDGE
    score = on.sum(0) + np.minimum(hits, 30).mean(0) / 100 + np.stack([line[a:len(line) - at[-1] + a] for a in at]).clip(0, 30).mean(0) / 100
    score[~(on[0] & on[-1])] = 0
    best = int(score.argmax())
    return best if score[best] >= n + 1 - n // MISSING else None


def find(img, k, cell, part):
    """(x, y) in the game window of the grid's top-left corner, or None. img: grab of area(part)."""
    _, _, y0, y1, cols, rows = PLACES[part]
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    x = comb(ridge(grey[round(y0 * k):round(y1 * k)], 0), cell, cols)
    if x is None:
        return None
    y = comb(ridge(grey[:, x:x + round(cols * cell)], 1), cell, rows)
    return None if y is None else (x, y)


def area(part, w, h):
    """Part of a game window of w x h px to grab: full height, so find() gives y in the window and x in the grab."""
    x0, x1 = (round(v * h / 1080) for v in PLACES[part][:2])
    return (max(0, w + x0), 0, w, h) if x0 < 0 else (0, 0, min(w, x1), h)
