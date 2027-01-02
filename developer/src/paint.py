"""Draws the price labels and the ranked list. Pure image code, shared by the overlay and tools/examples.py."""
from functools import lru_cache

import cv2
from PIL import Image, ImageDraw, ImageFont

GOLD, WHITE = '#ffd24a', '#ffffff'      # prices worth a frame, see overlay.price_text()
PILL, PANEL, BEST, LINE, DIM = '#101014', '#12151d', '#3a2f14', '#2b3040', '#7d8894'
PANEL_W, HEAD, ROW = 5.2, .62, .52     # panel width, its heading and one row, in grid cells
ANCHORS = {'s': 'md', 'sw': 'ld', 'se': 'rd'}       # label anchors in PIL's words


@lru_cache(None)
def font(size, bold=True, thai=False):
    return ImageFont.truetype('LeelaUIb.ttf' if thai else 'segoeuib.ttf' if bold else 'seguisb.ttf', size)     # Segoe UI has no Thai


def fit(text, f, width):
    """text, cut with ... when it is wider than width px."""
    if f.getlength(text) <= width:
        return text
    while text and f.getlength(text + '…') > width:
        text = text[:-1]
    return text.rstrip() + '…'


def panel_size(rows, more, cell):
    return round(PANEL_W * cell), round((HEAD + ROW * (len(rows) + bool(more)) + .12) * cell)


def shrunk(icon, n):
    """A BGRA icon as a PIL picture that fits in n x n px."""
    art = cv2.cvtColor(icon, cv2.COLOR_BGRA2RGBA)
    k = n / max(art.shape[:2])
    return Image.fromarray(cv2.resize(art, (max(1, round(art.shape[1] * k)), max(1, round(art.shape[0] * k))), interpolation=cv2.INTER_AREA))


def panel(d, img, x, y, rows, more, cell, icons):
    """The list, most expensive first. rows: [(name, count, price text, colour)]; more: how many did not fit."""
    w, h = panel_size(rows, more, cell)
    f, bold, n, pad = font(round(cell * .24), False), font(round(cell * .24)), round(cell * .38), round(cell * .12)
    d.rounded_rectangle((x, y, x + w, y + h), round(cell * .1), PANEL, LINE)
    d.text((x + pad, y + HEAD * cell / 2), 'Ritual', WHITE, font(round(cell * .29)), 'lm')
    d.line((x + pad, y + HEAD * cell - 2, x + w - pad, y + HEAD * cell - 2), LINE)
    for i, (name, count, text, colour) in enumerate(rows):
        top = y + (HEAD + i * ROW) * cell
        mid = top + ROW * cell / 2
        if not i:
            d.rounded_rectangle((x + pad / 2, top + 1, x + w - pad / 2, top + ROW * cell - 1), round(cell * .07), BEST)
        d.text((x + pad + cell * .1, mid), str(i + 1), GOLD if not i else DIM, font(round(cell * .2)), 'mm')
        art = shrunk(icons[name], n)
        left = round(x + pad + cell * .24)
        img.paste(art, (left + (n - art.width) // 2, round(mid - art.height / 2)), art)
        d.text((x + w - pad, mid), text, GOLD if not i or colour == GOLD else '#e6e8ee', bold, 'rm')
        left += n + round(cell * .07)
        times = f' ×{count}' if count > 1 else ''
        room = x + w - pad - bold.getlength(text) - cell * .12 - left - f.getlength(times)
        d.text((left, mid), fit(name, f, room) + times, GOLD if not i else '#e6e8ee', f, 'lm')
    if more:
        d.text((x + w / 2, y + (HEAD + (len(rows) + .5) * ROW) * cell), f'+{more}', DIM, bold, 'mm')


def ranking(rows, more, cell, icons):
    """The list alone, as an RGBA image."""
    w, h = panel_size(rows, more, cell)
    img = Image.new('RGBA', (w + 1, h + 1))
    panel(ImageDraw.Draw(img), img, 0, 0, rows, more, cell, icons)
    return img


def picture(labels, cell, board=None, icons=None, scale=1):
    """(RGBA image, x, y of its top left in the game window) for labels [(x, y, text, colour, anchor[, name of the icon before the text])].

    board: None or (frames, place, rows, more): frames [(x0, y0, x1, y1, is the best)] around items, place (x, y) of the list or None, rows and more see panel().
    scale: size of the label texts.
    """
    size, edge = round(cell * .27 * scale), max(1, round(cell * .035))
    face = lambda text: font(size, thai=any('\u0e00' <= c <= '\u0e7f' for c in text))
    n, pills = round(cell * .32 * scale), []
    for x, y, text, colour, anchor, *unit in labels:
        a, more_w = face(text).getbbox(text, anchor=ANCHORS[anchor]), (n + 3) * len(unit)
        left = x + a[0] - 4 - more_w * {'s': .5, 'sw': 0, 'se': 1}[anchor]
        pills.append((left, y - size * 1.32, left + a[2] - a[0] + 8 + more_w, y))
    frames, place, rows, more = board or ((), None, (), 0)
    boxes = pills + [b[:4] for b in frames]
    if place:
        w, h = panel_size(rows, more, cell)
        boxes.append((*place, place[0] + w, place[1] + h))
    x0, y0 = (int(min(b[i] for b in boxes)) - 3 for i in (0, 1))
    x1, y1 = (int(max(b[i] for b in boxes)) + 4 for i in (2, 3))
    img = Image.new('RGBA', (x1 - x0, y1 - y0))
    d = ImageDraw.Draw(img)
    for a, b, c, e, best in frames:
        d.rounded_rectangle((a - x0, b - y0, c - x0, e - y0), round(cell * .09), None, GOLD if best else '#c9cfda', edge * 2 if best else edge)
    for (a, b, c, e), (x, y, text, colour, anchor, *unit) in zip(pills, labels):
        best = any(q[4] and q[0] < x < q[2] and q[1] < y <= q[3] + 2 for q in frames)
        if best:    # inside the gold frame
            b, e, colour = b - edge * 2, e - edge * 2, GOLD
        d.rounded_rectangle((a - x0, b - y0, c - x0, e - y0), round(cell * .08), PILL, colour if colour in (GOLD, WHITE) and not best else None)
        for name in unit:
            art = shrunk(icons[name], n)
            img.paste(art, (round(a + 4 - x0 + (n - art.width) / 2), round((b + e) / 2 - y0 - art.height / 2)), art)
            a += n + 3
        d.text((a + 4 - x0, (b + e) / 2 - y0), text, colour, face(text), 'lm')
    for a, b, c, e, best in frames:
        if best:
            tag = font(round(cell * .22))
            w = tag.getlength('#1') + cell * .14
            d.rounded_rectangle((a - x0, b - y0, a - x0 + w, b - y0 + cell * .3), round(cell * .07), GOLD)
            d.text((a - x0 + w / 2, b - y0 + cell * .15), '#1', PILL, tag, 'mm')
    if place:
        panel(d, img, place[0] - x0, place[1] - y0, rows, more, cell, icons)
    return img, x0, y0
