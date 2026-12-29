"""Price labels over the Ritual Favours window, the Expedition rune book, the special stash tabs, the Currency Exchange list and the item under the mouse in the inventory in Path of Exile 2. Run: python src/app.py

Only looks at screen pixels: no game memory, no game files, no clicks or keys sent to the game.
"""
import ctypes
import os

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')   # before numpy loads: leave the CPU to the game

import pathlib
import time
import traceback
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes

import cv2
import numpy as np
from PIL import Image, ImageGrab

import exchange
import expedition
import inventory
import match as M
import paint
import stash

TITLE = 'Path of Exile 2'
HOTKEY, HOTKEY_NAME = 0x75, 'F6'    # virtual key code
TICK = 400                          # ms between looks at the screen
OPEN, SETTLE = 200, 60              # the same while the Favours window is open, and while something in it still changes
HOVER, BUSY = 80, 1200              # the same for the item under the mouse in the inventory, and for the windows meanwhile
CERTAIN = .9                        # match score that needs no comparison with other item sizes
UNITS = {'d': 'Divine Orb', 'c': 'Chaos Orb', 'x': 'Exalted Orb'}     # by the last letter of price_text()
KEY = '#010203'                     # this colour is see-through
ANCHOR = (283, 137, 40)             # x, y, size at 1080: the round "i" button of the Favours window
LIST_X, LIST_ROWS = 980, 10         # left edge at 1080 of the ranked list, between the Favours window and the inventory; rows at most
INVENTORY = 664                     # width at 1080 of the inventory, on the right edge of the game window
MOVES = ((0, 0), (-84, 42), (-158, 42))   # the Favours window with keyboard, with a controller, and with a controller at 16:10 (measured on grabs)

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]


def game_rect():
    """Client area (x, y, w, h) of the game in screen px, or None when it is not the window in front."""
    h = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(64)
    user32.GetWindowTextW(wintypes.HWND(h), buf, 64)
    if buf.value != TITLE:
        return None
    r, p = wintypes.RECT(), wintypes.POINT(0, 0)
    user32.GetClientRect(wintypes.HWND(h), ctypes.byref(r))
    user32.ClientToScreen(wintypes.HWND(h), ctypes.byref(p))
    return (p.x, p.y, r.right, r.bottom) if r.bottom > 400 else None


def mouse(rect):
    """Mouse position in the game window."""
    p = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x - rect[0], p.y - rect[1]


def price_text(chaos, divine, exalted):
    if chaos >= divine:
        return f'{chaos / divine:.1f}d', '#ffd24a'
    if chaos >= 1:
        return f'{chaos:.0f}c' if chaos >= 10 else f'{chaos:.1f}c', '#ffffff' if chaos >= 5 else '#b8c4d0'
    return f'{chaos / exalted:.0f}ex' if chaos >= exalted / 2 else '<1ex', '#7d8894'


class Reader:
    """Turns a screen grab of the grid into labels; re-reads only the cells with a look not seen before."""

    def __init__(self, items, names=None):
        """items: prices.load(), names: prices.by_name()"""
        self.items = items
        self.book = expedition.Book(names or {})
        self.tabs = {stash.PART[t]: stash.Tab(items, places, stash.FRAMES_OWN.get(t, stash.FRAMES)) for t, places in stash.LAYOUT.items()}     # {part: Tab}
        self.market = exchange.Exchange(items)
        self.bag = inventory.Bag()
        self.divine, self.exalted = items['Divine Orb']['chaos'], items['Exalted Orb']['chaos']
        self.h = None

    def resize(self, h):
        self.h = h
        self.book.resize(h)
        for t in self.tabs.values():
            t.resize(h)
        self.market.resize(h)
        self.last = None     # parts, small copy and labels of the last stash grab
        self.k = h / 1080
        self.gx, self.gy, self.cell = M.grid(h)
        sizes = {}
        for n, i in self.items.items():
            sizes.setdefault(tuple(i.get('size', (1, 1))), {})[n] = i['icon']
        self.matchers = {s: M.Matcher(icons, self.cell, s) for s, icons in sizes.items()}
        self.bag.resize(h, self.matchers)
        a = M.imread(pathlib.Path(__file__).parent / 'anchor.png', 0)
        n = round(ANCHOR[2] * self.k)
        self.anchor = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
        n = round(self.cell)
        self.empty = cv2.resize(M.imread(pathlib.Path(__file__).parent / 'empty.png', 0), (n, n), interpolation=cv2.INTER_AREA)
        self.move = MOVES[0]
        self.forget()

    def forget(self):
        """The Favours window closed or moved."""
        self.looks = {}     # {cell: [(small copy, holds an item)]} every look it had while the window is open
        self.memo = {}      # {(cell, size, looks of its cells): (hit, deferred)}: a tooltip that leaves costs no new reading
        self.before, self.states, self.moving = {}, None, False     # small copies of the last grab, which look each cell has, some cell still changes
        self.dim, self.shown = {}, []
        self.known = {}     # {(column, row): (size, hit)} of every item seen, also under a tooltip now

    def box(self):
        """Part of the game window to grab: anchor button down to the last grid row."""
        m = 12
        dx, dy = [min(v) * self.k for v in zip(*MOVES)]
        ex, ey = [max(v) * self.k for v in zip(*MOVES)]
        return (round(ANCHOR[0] * self.k + dx) - m, round(ANCHOR[1] * self.k + dy) - m,
                round(self.gx + ex + M.COLS * self.cell) + m, round(self.gy + ey + M.ROWS * self.cell) + m)

    def open(self, img):
        """The Favours window is open; sets self.move to where it is."""
        n = self.anchor.shape[0] + 24
        x0, y0 = self.box()[:2]
        for move in MOVES:
            x, y = round((ANCHOR[0] + move[0]) * self.k) - 12 - x0, round((ANCHOR[1] + move[1]) * self.k) - 12 - y0
            part = img[y:y + n, x:x + n]
            if min(part.shape[:2]) >= self.anchor.shape[0] and \
                    cv2.matchTemplate(cv2.cvtColor(part, cv2.COLOR_BGR2GRAY), self.anchor, cv2.TM_CCOEFF_NORMED).max() > .7:
                if move != self.move:
                    self.move = move
                    self.forget()
                return True
        # a tooltip can cover the button: the window is still there while empty cells are
        return bool(self.known) and sum(self.is_empty(img, x, y) for x, y in self.places().values()) >= 6

    def places(self):
        """{(column, row): top left of that cell in a grab of box()}"""
        x0, y0 = self.box()[:2]
        x0, y0 = x0 - self.move[0] * self.k, y0 - self.move[1] * self.k
        return {(c, r): (self.gx + c * self.cell - x0, self.gy + r * self.cell - y0) for r in range(M.ROWS) for c in range(M.COLS)}

    def is_empty(self, img, x, y):
        """The cell at x, y shows the game's empty cell, not an item or a tooltip."""
        x, y, n = round(x), round(y), self.empty.shape[0]
        part = cv2.cvtColor(img[max(0, y - 3):y + n + 3, max(0, x - 3):x + n + 3], cv2.COLOR_BGR2GRAY)
        return min(part.shape) >= n and part.std() > 2.5 and cv2.matchTemplate(part, self.empty, cv2.TM_CCOEFF_NORMED).max() > .8

    def read(self, img):
        """[(column, row, width, text, colour)] for a grab of box(), or [] when the Favours window is closed."""
        if not self.open(img):
            self.forget()
            return []
        s, at = round(self.cell), self.places()
        states, self.moving = {}, False
        for k, (x, y) in at.items():
            core = img[round(y):round(y) + s, round(x):round(x) + s]
            now = cv2.resize(core, (12, 12), interpolation=cv2.INTER_AREA).astype(np.int16)
            looks = self.looks.setdefault(k, [])
            states[k] = next((i for i, (old, _) in enumerate(looks) if np.abs(now - old).mean() <= 3), None)
            if states[k] is None:       # new here: read it once it stays the same for two looks, not while it fades or scrolls
                if k in self.before and np.abs(now - self.before[k]).mean() <= 3:
                    states[k] = len(looks)
                    looks.append((now, M.occupied(core[6:-6, 6:-6].astype(np.float32))))
                else:
                    self.moving = True
            self.before[k] = now
        if states == self.states:
            return self.shown
        self.states = states
        # every place where an item of each size fits, then keep the best ones that do not overlap
        hits, claimed = {}, set()
        for k, (x, y) in at.items():
            for size, m in self.matchers.items():
                area = cover(k, size)
                if k in claimed:
                    break
                if not claimed.isdisjoint(area) or not all(a in at and states[a] is not None and self.looks[a][states[a]][1] for a in area):
                    continue
                key = k, size, tuple(states[a] for a in sorted(area))
                if key not in self.memo:
                    hit = m.match(img, x, y)
                    self.memo[key] = hit, M.sure(hit) and m.grey(img, x, y, hit[0])
                hits[k, size], self.dim[k, size] = self.memo[key]
                if M.sure(hits[k, size]) and hits[k, size][1] >= CERTAIN:
                    claimed |= area     # nothing else can be here: saves most of the work
        taken, out, seen = set(), [], {}
        for (k, size), hit in sorted(((a, h) for a, h in hits.items() if M.sure(h)), key=lambda p: -p[1][1]):
            area = cover(k, size)
            if taken.isdisjoint(area):
                taken |= area
                if self.dim[k, size]:
                    continue
                seen[k] = size, hit
                out.append((k[0], k[1] + size[1] - 1, size[0], *self.label(hit)))
        self.shown = sorted(out)
        # an item no longer read is still there when something covers it, and gone when its cells are in plain view
        for k, (size, hit) in self.known.items():
            area = cover(k, size)
            if taken.isdisjoint(area) and not all(self.clear(img, *at[a]) for a in area):
                seen[k] = size, hit
        self.known = seen
        return self.shown

    def clear(self, img, x, y):
        s = round(self.cell)
        return M.shows(img[round(y) + 4:round(y) + s - 4, round(x) + 4:round(x) + s - 4].astype(np.float32)) or self.is_empty(img, x, y)

    def board(self, width):
        """Frames and the ranked list for the last favours(), see paint.picture(); None without items. width: of the game window."""
        if not self.known:
            return None
        gx, gy = self.gx + self.move[0] * self.k, self.gy + self.move[1] * self.k
        order = sorted(self.known, key=lambda k: (-self.items[self.known[k][1][0]]['chaos'], k))
        seen, frames, rows = {(c, r) for c, r, *_ in self.shown}, [], {}
        for k in order:
            (w, h), hit = self.known[k]
            text, colour = self.label(hit)
            rows.setdefault(hit[0], []).append((text, colour))
            if (k[0], k[1] + h - 1) in seen and (k == order[0] or colour in (paint.GOLD, paint.WHITE)):
                x, y = gx + k[0] * self.cell, gy + k[1] * self.cell
                frames.append((round(x) + 1, round(y) + 1, round(x + w * self.cell) - 1, round(y + h * self.cell) - 1, k == order[0]))
        rows = [(name, len(v), *v[0]) for name, v in rows.items()]
        x = round((LIST_X + self.move[0]) * self.k)
        # shortcut: no list where it would cover the inventory (narrower than 16:9), upgrade when someone plays at 16:10
        place = (x, round(gy)) if x + paint.PANEL_W * self.cell <= width - INVENTORY * self.k else None
        return frames, place, rows[:LIST_ROWS], max(0, len(rows) - LIST_ROWS)

    def favours(self, img):
        """read() as [(x, bottom y, text, colour, anchor)] in the game window."""
        got = self.read(img)
        gx, gy = self.gx + self.move[0] * self.k, self.gy + self.move[1] * self.k
        return [(gx + (c + w / 2) * self.cell, gy + (r + 1) * self.cell - 1, text, colour, 's') for c, r, w, text, colour in got]

    def expedition(self, img):
        """The same for the rune book: price of the whole reward, (of one), and its name to compare with the row."""
        out = []
        for y, rewards in self.book.read(img):
            parts, best = [], None
            for name, count, chaos in rewards:
                text = '-'
                if chaos is not None:
                    text = price_text(chaos * count, self.divine, self.exalted)[0]
                    if count > 1:
                        text += f' ({price_text(chaos, self.divine, self.exalted)[0]})'
                    best = max(best or 0, chaos * count)
                parts.append(f'{text}  {name}')
            colour = '#7d8894' if best is None else price_text(best, self.divine, self.exalted)[1]
            out.append((expedition.EDGE * self.k, y + self.cell * .17, '  /  '.join(parts), colour, 'sw'))
        return out

    def stash_box(self, parts):
        """The left of the game window, where the special stash tabs can be; None when they are all off."""
        if any(parts.get(p, True) for p in self.tabs):
            return 0, 0, round(stash.WIDTH * self.k), self.h

    def stash(self, img, parts):
        """The same for the special stash tabs, img a grab of stash_box(parts): price of one."""
        small = cv2.resize(img, (96, 90), interpolation=cv2.INTER_AREA).astype(np.int16)
        if self.last is not None and self.last[0] == tuple(parts.items()) and np.abs(small - self.last[1]).max() < 12:
            return self.last[2]     # nothing moved
        e, out = stash.edges(img, self.k), []
        for p, t in self.tabs.items():
            if parts.get(p, True):
                found = t.read(img, e)
                if found:
                    out = [(x, y, *price_text(self.items[name]['chaos'], self.divine, self.exalted), 's') for name, x, y in found]
                    break
        self.last = tuple(parts.items()), small, out
        return out

    def exchange(self, img):
        """The same for the item list of the Currency Exchange, img a grab of market.box(): price of one."""
        return [(x, y, *self.label(hit), 's') for hit, x, y in self.market.read(img)]

    def hover(self, grab, mouse, width):
        """The same for the inventory item under the mouse: price of one, in its tooltip. grab(box): that part of the game window."""
        at = self.bag.under(*mouse, width)
        hit = at and self.bag.read(grab(self.bag.box(width)), at, width)
        if not hit:
            return []
        if not self.bag.spot:       # the tooltip fades in after the cell turns green
            self.bag.spot = self.bag.title(grab(self.bag.title_box(width)), width, bool(self.items[hit[0]].get('unique')))
        if self.bag.spot:
            x, y = self.bag.spot
            spot, anchor = (x, y + self.cell * .18), 'se'
        else:
            spot, anchor = self.bag.label_spot(width), 's'
        text, colour = self.label(hit)
        return [(*spot, text, colour, anchor, UNITS[text.strip('?')[-1]])]

    def label(self, hit):
        name, _, gap, other = hit
        it = self.items[name]
        text, colour = price_text(it['chaos'], self.divine, self.exalted)
        if it.get('unique'):
            text = '~' + text       # average of that unique: rolls can change it a lot
        # two look-alikes with very different prices: show the doubt
        if other and gap > M.TIE and not .5 < (self.items[other]['chaos'] + .1) / (it['chaos'] + .1) < 2:
            text += '?'
        return text, colour


def cover(k, size):
    return {(k[0] + i, k[1] + j) for i in range(size[0]) for j in range(size[1])}


class Overlay:
    """The see-through window over the game. `status` says what it is doing, for the control window."""

    def __init__(self, root):
        self.reader, self.on, self.shown, self.down, self.next = None, True, None, False, 0
        self.over = None                # inventory cell under the mouse
        self.base = None                # what the last look at the windows found, see look()
        self.worker, self.job = ThreadPoolExecutor(1), None      # reading takes up to seconds: not in the window's thread, F6 must work
        self.status, self.count = 'nogame', 0
        self.parts = {}                 # {'favours' | 'expedition' | 'exchange' | a stash.PART value: False} hides that one
        self.root = tk.Toplevel(root)
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True, '-transparentcolor', KEY)
        self.canvas = tk.Canvas(self.root, bg=KEY, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.root.geometry('1x1+0+0')
        self.root.update()
        h = user32.GetAncestor(self.root.winfo_id(), 2)
        # layered, click-through, no taskbar button, never takes focus from the game
        user32.SetWindowLongPtrW(h, -20, user32.GetWindowLongPtrW(h, -20) | 0x80000 | 0x20 | 0x80 | 0x08000000)
        # keep our labels out of the screen grab: a label over an icon hides it, so labels would blink on and off
        if not user32.SetWindowDisplayAffinity(wintypes.HWND(h), 0x11):
            raise OSError('needs Windows 10 version 2004 or later')
        self.loop()

    def toggle(self):
        self.on = not self.on
        self.next = 0

    def loop(self):
        down = bool(user32.GetAsyncKeyState(HOTKEY) & 0x8000)
        if down and not self.down:
            self.toggle()
        self.down = down
        try:
            self.tick()
        except Exception as e:    # screen grab fails while the PC is locked or switching display mode
            print('screen grab failed:', e, traceback.format_exc())
            self.status = 'error'
            self.draw(None, [])
            self.next = time.monotonic() + TICK / 1000
        self.root.after(40, self.loop)

    def tick(self):
        """Show what the last look found and start the next one."""
        rect, rd = game_rect() if self.on and self.reader else None, self.reader
        if not rect:
            self.status = 'off' if not self.on else 'back' if user32.FindWindowW(None, TITLE) else 'nogame'
            self.draw(None, [])
        if self.job and self.job[1].done():
            (seen, job), self.job = self.job, None
            labels, board, self.next = job.result()
            if seen == (rect, rd):      # not when the game window moved, closed or got other prices meanwhile
                self.status, self.count = 'show' if labels or board else 'wait', len(rd.known) if board else len(labels)
                self.draw(rect[:2], labels, board)
        over = rect and rd.bag.h == rect[3] and self.parts.get('hover', True) and rd.bag.under(*mouse(rect), rect[2])
        if over != self.over:       # do not wait for the next look when the mouse goes to another item
            self.over, self.next = over, 0
        if rect and not self.job and time.monotonic() >= self.next:
            self.job = (rect, rd), self.worker.submit(self.look, rect, rd, dict(self.parts))

    def look(self, rect, rd, parts):
        """(labels, board, time of the next look) of the game window at rect. Runs in the worker thread."""
        x, y, w, h = rect
        if rd.h != h:
            rd.resize(h)

        def grab(b):
            return cv2.cvtColor(np.array(ImageGrab.grab((x + b[0], y + b[1], x + b[2], y + b[3]), all_screens=True)), cv2.COLOR_RGB2BGR)
        at = mouse(rect)
        over = parts.get('hover', True) and rd.bag.under(*at, w)
        item, extra = rd.bag.area, []
        if over:
            extra = rd.hover(grab, at, w)
        else:
            rd.bag.forget()
        # the windows are read at their own pace, not at the quick one of the mouse
        key = rect, rd, parts
        if not self.base or self.base[0] != key or time.monotonic() >= self.base[3] and (not over or item == rd.bag.area):     # a new item shows its price first
            labels, board, wait = self.windows(grab, rd, parts, w)
            if over and not rd.moving:
                wait = max(wait, BUSY)
            self.base = key, labels, board, time.monotonic() + wait / 1000
        _, labels, board, due = self.base
        return labels + extra, board, min(due, time.monotonic() + HOVER / 1000) if over else due

    @staticmethod
    def windows(grab, rd, parts, w):
        """(labels, board, ms until the next look) of the window that is open."""
        labels, board = [], None
        grabs = [(rd.box(), rd.favours) if parts.get('favours', True) else None,
                 (rd.book.box(), rd.expedition) if parts.get('expedition', True) else None,
                 (rd.stash_box(parts), lambda img: rd.stash(img, parts)) if rd.stash_box(parts) else None,
                 (rd.market.box(), rd.exchange) if parts.get('exchange', True) else None]
        for b, read in filter(None, grabs):
            labels = read(grab(b))
            if read == rd.favours:
                board = rd.board(w)
                if board or rd.moving:
                    return labels, board, SETTLE if rd.moving else OPEN
            if labels:
                break
        return labels, board, TICK

    def draw(self, origin, labels, board=None):
        if (origin, labels, board) == self.shown:
            return
        self.shown = origin, labels, board
        self.canvas.delete('all')
        if not labels and not (board and (board[0] or board[1])):
            return self.root.geometry('1x1+0+0')
        names = [r[0] for r in board[2]] if board else []
        icons = {n: self.reader.items[n]['icon'] for n in names + [n for a in labels for n in a[5:]]}
        img, x, y = paint.picture(labels, self.reader.cell, board, icons)
        # the window has no half see-through pixels: each is ours or the game's
        page = Image.new('RGB', img.size, KEY)
        page.paste(img.convert('RGB'), mask=img.getchannel('A').point(lambda a: 255 * (a > 127)))
        self.photo = tk.PhotoImage(data=b'P6 %d %d 255 ' % page.size + page.tobytes())      # kept, or Tk shows nothing
        self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        self.root.geometry(f'{page.width}x{page.height}+{origin[0] + x}+{origin[1] + y}')
