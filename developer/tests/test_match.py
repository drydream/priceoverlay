"""Self-check: python tests/test_match.py. Needs downloaded prices: run python src/prices.py once before.

Each cached icon, degraded like a screen grab, must be read back as itself.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'    # the parts run side by side
import hashlib
import json
import pathlib
import re
import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from types import SimpleNamespace

import cv2
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / 'src'))
import bag
import exchange
import expedition
import finder
import inventory
import match as M
import overlay
import paint
import rumours
import prices
import report
import stash
import update
from prices import load

SHARDS = 5


def icons(cell, shard):
    """(tries, misreads, wrongly deferred) for every SHARDS-th icon, matched against all of them."""
    cv2.setNumThreads(1)
    items = load(offline=True)
    rng = np.random.default_rng(1 + shard)
    bad, n, hidden = [], 0, 0
    for size in sorted({tuple(i.get('size', (1, 1))) for i in items.values()}):
        group = {k: i['icon'] for k, i in items.items() if tuple(i.get('size', (1, 1))) == size}
        m = M.Matcher(group, cell, size)
        w, h = m.size
        for name, icon in list(group.items())[shard::SHARDS]:
            if name.startswith(('Greater ', 'Perfect ')) and 'Orb' in name:
                continue    # same art as the base orb; numeral() is checked below
            for _ in range(2):
                sc = np.full((h + 20, w + 20, 3), (14, 10, 10), np.float32)
                dx, dy = rng.integers(-3, 4, 2)
                sc[10 + dy:10 + dy + h, 10 + dx:10 + dx + w] = M.prepare(icon, m.size, size)[2] * rng.uniform(.7, 1.1)
                sc = cv2.GaussianBlur(sc, (0, 0), rng.uniform(.3, 1)) + rng.normal(0, 5, sc.shape)
                sc = np.clip(sc, 0, 255).astype(np.uint8)
                cv2.putText(sc, '1', (12, 24), 0, .5, (255, 255, 255), 1)
                got = m.match(sc, 10, 10)
                n += 1
                hidden += M.sure(got) and m.grey(sc, 10, 10, got[0])
                if not M.sure(got) or got[0] != name:
                    bad.append((name, got[0] if M.sure(got) else None, got and round(got[1], 2), got and got[2]))
    return n, bad, hidden


def check_icons(cell, parts):
    items = load(offline=True)
    n, bad, hidden = sum(p[0] for p in parts), sum((p[1] for p in parts), []), sum(p[2] for p in parts)
    wrong = [b for b in bad if b[1] and b[3] <= M.TIE and abs(items[b[0]]['chaos'] - items[b[1]]['chaos']) > 1]
    print(f'cell {cell}: {n - len(bad)}/{n} right, {len(wrong)} wrong by more than 1 chaos without a ? mark', wrong[:12])
    print('  not read or misread uniques:', [b for b in bad if items[b[0]].get('unique')][:12])
    assert len(wrong) <= n * .01, wrong
    print('  wrongly taken for deferred:', hidden)
    assert hidden <= n * .01, hidden


def check_real():
    items = load(offline=True)
    # real 2560x1440 grabs of the Favours window: deferred items (gold frame + stamp), and in 2 a tooltip and a hovered cell
    B, S, D, G, R, L, F = ('Omen of ' + n for n in ('Bartering', 'the Blessed', 'Dextral Exaltation', 'Gambling', 'Resurgence', 'Amelioration', 'Refreshment'))
    WANT = [{(0, 0): B, (0, 1): S, (0, 2): D, (0, 3): G, (0, 4): S, (0, 5): D, (1, 8): R, (1, 9): B},
            {(0, 0): B, (0, 1): S, (0, 2): D, (0, 3): G, (0, 4): S, (0, 5): D, (0, 6): R, (0, 7): B, (1, 7): L},
            {(0, 0): B, (0, 7): B, (1, 7): L},
            {(0, 0): B, (0, 1): S, (0, 2): D, (0, 3): G, (0, 4): D, (0, 5): R, (0, 6): B, (0, 7): L, (3, 6): F}]
    # uniques, checked by eye: top-left cell -> name without its base type
    UNIQ = [{(0, 6): 'Mask of the Sanguimancer', (0, 8): "Ungil's Harmony", (0, 9): 'Bonemeld', (1, 0): 'Leer Cast', (1, 2): 'Ligurium Talisman',
             (1, 3): 'Crown of the Pale King', (1, 5): 'Blackheart'},
            {(0, 8): "Atziri's Disdain", (1, 0): "Empire's Grasp", (1, 2): 'Revered Resin', (1, 3): 'Revered Resin', (1, 4): 'The Sunken Vessel',
             (2, 2): 'The Everlasting Gaze', (2, 7): 'The Sunken Vessel'},
            {(0, 8): "Atziri's Disdain", (2, 7): 'The Sunken Vessel'},
            {(0, 8): "Calgyra's Arc", (1, 3): 'Radiant Grief', (1, 5): 'Gloamgown', (2, 8): 'Black Sun Crest', (3, 0): 'Briskwrap', (3, 3): 'Deathrattle'}]
    for want, uniq in zip(WANT, UNIQ):
        want.update({at: next(k for k in items if items[k].get('unique') and k.startswith(u + ' ')) for at, u in uniq.items()})
    rd = overlay.Reader(items)
    rd.resize(1440)

    def read(img):
        rd.read(img)        # the first look only notes what is there
        return rd.read(img)

    def grab(name, move=(0, 0)):
        """A sample cut at the keyboard window's grab box, put where it sits in today's box(), moved by move at 1080."""
        snip, (x0, y0, x1, y1) = cv2.imread(f'{HERE}/samples/{name}'), rd.box()
        img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
        x = round((overlay.ANCHOR[0] + move[0]) * rd.k) - 12 - x0
        y = round((overlay.ANCHOR[1] + move[1]) * rd.k) - 12 - y0
        h, w = snip.shape[:2]
        img[y:y + h, x:x + w] = snip[:y1 - y0 - y, :x1 - x0 - x]
        return img
    for n, want in enumerate(WANT):     # in order: the hovered cell in 2 keeps its label from 1
        got = [(c, r, text) for c, r, _, text, _ in read(grab(f'real{n}.png'))]
        exp = []
        for (c, r), w in want.items():      # labels sit on the bottom row of an item
            u = items[w].get('unique')
            exp.append((c, r + (items[w]['size'][1] - 1 if u else 0), '~' * bool(u) + overlay.price_text(items[w]['chaos'], rd.divine, rd.exalted)[0]))
        assert sorted(got) == sorted(exp), (n, got, exp)
        # 2 is 1 with a tooltip over most items: the list keeps them; 1 and 3 are rerolls: nothing of the window before stays
        assert {k: hit[0] for k, (_, hit) in rd.known.items()} == (WANT[1] if n == 2 else want), (n, rd.known)
    print('real grabs ok:', sum(map(len, WANT)), 'items')

    # the list: dearest first, same items on one row; no list where the inventory would be under it
    frames, place, rows, more = rd.board(2560)
    worth = [items[r[0]]['chaos'] for r in rows]
    assert worth == sorted(worth, reverse=True) and len(rows) + more == len(set(WANT[3].values())) and sum(f[4] for f in frames) == 1, (frames, rows, more)
    assert place and not rd.board(2304)[1]
    pic, x, y = paint.picture(rd.favours(grab('real3.png')), rd.cell, (frames, place, rows, more), {r[0]: items[r[0]]['icon'] for r in rows})
    assert x + pic.width <= 2560 - overlay.INVENTORY * rd.k + 4 and pic.getpixel((place[0] - x + 20, place[1] - y + 9))[3] == 255
    # the list fades while the mouse is on an item, not beside one
    spot = lambda c, r: (rd.gx + (c + .5) * rd.cell, rd.gy + (r + .5) * rd.cell)
    used = {a for k, (size, _) in rd.known.items() for a in overlay.cover(k, size)}
    assert all(rd.favour(*spot(c, r)) == ((c, r) in used) for c in range(-1, M.COLS + 1) for r in range(-1, M.ROWS + 1)) and used
    assert paint.ranking(rows, more, rd.cell, {r[0]: items[r[0]]['icon'] for r in rows}).getpixel((20, 9))[3] == 255
    # a tooltip over the round button is not a closed window
    img, b = grab('real3.png'), rd.box()
    img[:round(rd.gy - b[1]) - 9, :round(rd.gx - b[0]) + 99] = 8
    assert len(read(img)) == len(WANT[3]) and rd.read(np.zeros_like(img)) == [] and not rd.known and rd.board(2560) is None
    # while the window fades in nothing is read, and a tooltip that leaves needs no reading at all
    full, match = grab('real1.png'), M.Matcher.match
    for part in (.3, .5, .7, .9):
        assert rd.read(cv2.convertScaleAbs(full, alpha=part)) == [] and rd.moving, part
    want, tip = read(full), full.copy()
    tip[250:800, 60:600] = tip[250:800, 60:600] // 8
    assert len(want) == len(WANT[1]) and len(read(tip)) < len(want) and len(rd.known) == len(want) and not rd.moving
    M.Matcher.match = None
    try:
        assert rd.read(full) == want
    finally:
        M.Matcher.match = match
    rd.forget()
    print('ranked list ok')

    # deferred items lose their colour and must lose their label, not turn into another Omen of the same shape
    img = grab('real1.png')
    s, (x0, y0) = round(rd.cell), rd.box()[:2]
    for c, r in ((1, 7), (0, 2), (2, 2)):
        x, y = round(rd.gx + c * rd.cell - x0) + 2, round(rd.gy + r * rd.cell - y0) + 2
        cell = img[y:y + s - 4, x:x + s - 4]
        cell[:] = cv2.cvtColor(cv2.cvtColor(cell, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) * .6
    read(grab('real1.png'))
    got = {(c, r) for c, r, *_ in read(img)}
    assert not got & {(1, 7), (0, 2), (2, 2)} and len(got) == len(WANT[1]) - 3, got
    print('deferred items ok')
    rd.resize(1080)
    got = [(c, r) for c, r, *_ in read(grab('deferred.png'))]
    assert (0, 2) not in got and len(got) == 6, got     # the grey shield, rings, pillar and the rest stay unlabelled
    print('real deferred frame ok')
    rd.resize(1280)     # 16:10 with a controller
    got = {(c, r) for c, r, *_ in read(grab('favours-pad-1610.png', (-158, 42)))}
    assert got == {(0, 0), (1, 0), (0, 2), (0, 3), (1, 3), (0, 4), (0, 7), (0, 8), (0, 9)}, got
    print('16:10 controller ok')


def check_abyss():
    """User's Abyss stash tab: 13 owned items, 8 empty places, also moved as in a folder or the controller UI; nothing on a blank screen."""
    tab = stash.Tab(load(offline=True))
    page = np.zeros((1080, 1920, 3), np.uint8)
    page[240:740, 40:630] = cv2.imread(f'{HERE}/samples/abyss.png')
    empty = {"Kulemak's Invitation", 'Preserved Cranium', 'Ancient Collarbone', 'Altered Collarbone', 'Ancient Rib', 'Preserved Vertebrae', 'Omen of Abyssal Echoes', 'Omen of Light'}
    for h in (900, 1080, 1440, 2160):
        img = cv2.resize(page, None, fx=h / 1080, fy=h / 1080, interpolation=cv2.INTER_AREA if h < 1080 else cv2.INTER_CUBIC)
        tab.resize(h)
        for dx, dy in ((0, 0), (0, 35), (224, 43), (278, 42)):
            moved = np.roll(img, (round(dy * h / 1080), round(dx * h / 1080)), (0, 1))
            assert {n for n, _, _ in tab.read(moved, stash.edges(moved, h / 1080))} == set(stash.ABYSS) - empty, (h, dx, dy)
            assert tab.shift == (dx, dy) or max(abs(tab.shift[0] - dx), abs(tab.shift[1] - dy)) < 4, (h, tab.shift, dx, dy)
        blank = np.full_like(img, 40)
        assert tab.read(blank, stash.edges(blank, h / 1080)) == []
    print('abyss tab ok')


def check_fragment():
    """User's Fragment stash tab: 7 owned items, one of them 2x2 places big, also moved as in a folder or the controller UI; no other tab reads as it."""
    tab = stash.Tab(load(offline=True), stash.LAYOUT['Fragment'])
    page = np.zeros((1440, 2560, 3), np.uint8)     # cut at 1440: the empty Origin Spark is bright enough to look owned only there
    snip = cv2.imread(f'{HERE}/samples/fragment.png')
    page[287:287 + snip.shape[0], 40:40 + snip.shape[1]] = snip
    want = {'Ancient Crisis Fragment', 'Faded Crisis Fragment', 'Cowardly Fate', 'Victorious Fate', 'Breach Splinter', 'An Audience with the King', 'Origin Cradle'}
    for h in (900, 1080, 1440, 2160):
        img = page if h == 1440 else cv2.resize(page, None, fx=h / 1440, fy=h / 1440, interpolation=cv2.INTER_AREA if h < 1440 else cv2.INTER_CUBIC)
        tab.resize(h)
        for dx, dy in ((0, 0), (0, 35), (224, 43)):
            moved = np.roll(img, (round(dy * h / 1080), round(dx * h / 1080)), (0, 1))
            assert {n for n, _, _ in tab.read(moved, stash.edges(moved, h / 1080))} == want, (h, dx, dy)
    pad = np.zeros((1440, 2560, 3), np.uint8)      # the controller UI
    snip = cv2.imread(f'{HERE}/samples/fragment-pad.png')
    pad[343:343 + snip.shape[0], 337:337 + snip.shape[1]] = snip
    tab.resize(1440)
    assert {n for n, _, _ in tab.read(pad, stash.edges(pad, 1440 / 1080))} == want
    tab.resize(1080)
    for name in ('abyss', 'ritual_tab', 'essence', 'delirium', 'expedition_tab'):
        page = np.zeros((1080, 1920, 3), np.uint8)
        snip = cv2.imread(f'{HERE}/samples/{name}.png')
        page[130:130 + snip.shape[0], 40:40 + snip.shape[1]] = snip
        assert tab.read(page, stash.edges(page, 1)) == [], name
    print('fragment tab ok')


def check_rune():
    """User's Rune stash tab. First page: 50 owned runes, 17 empty places, some with a faint purple icon; also moved as in a folder or the controller UI."""
    items = load(offline=True)
    tab = stash.Tab(items, stash.LAYOUT['Socketable'], stash.FRAMES_OWN['Socketable'])
    empty = {'Lesser Rebirth Rune', 'Rebirth Rune', 'Lesser Inspiration Rune', 'Inspiration Rune', 'Stone Rune', 'Lesser Robust Rune', 'Lesser Ward Rune',
             'Lesser Charging Rune', 'Greater Rune of Leadership', 'Greater Rune of Tithing', 'Greater Rune of Alacrity', 'Greater Rune of Nobility',
             "Lady Hestra's Rune of Winter", "Countess Seske's Rune of Archery", "Saqawal's Rune of Memory", "Farrul's Rune of Grace", "Farrul's Rune of the Chase"}
    want = {n for *_, n in tab.pages[0][4]} - empty
    assert len(want) >= 45      # 50 owned; now and then the site has no price for one
    page = np.zeros((1440, 2560, 3), np.uint8)
    snip = cv2.imread(f'{HERE}/samples/rune.png')
    page[240:240 + snip.shape[0], 30:30 + snip.shape[1]] = snip
    for h in (900, 1080, 1440, 2160):
        img = page if h == 1440 else cv2.resize(page, None, fx=h / 1440, fy=h / 1440, interpolation=cv2.INTER_AREA if h < 1440 else cv2.INTER_CUBIC)
        tab.resize(h)
        for dx, dy in ((0, 0), (0, 35), (224, 43)):
            moved = np.roll(img, (round(dy * h / 1080), round(dx * h / 1080)), (0, 1))
            got = {n for n, _, _ in tab.read(moved, stash.edges(moved, h / 1080))}
            assert got == want, (h, dx, dy, got ^ want)
    pad = np.zeros((1440, 2560, 3), np.uint8)      # the controller UI
    snip = cv2.imread(f'{HERE}/samples/rune-pad.png')
    pad[296:296 + snip.shape[0], 330:330 + snip.shape[1]] = snip
    tab.resize(1440)
    assert {n for n, _, _ in tab.read(pad, stash.edges(pad, 1440 / 1080))} == want
    # the other pages
    pages = {2: {'Warding Rune of Reinforcement', 'Warding Rune of Symbiosis', 'Warding Rune of Obsession', 'Warding Rune of Nourishment', 'Warding Rune of Salvaging',
                 'Warding Rune of Hollowing', 'Ancient Rune of Extraction', 'Ancient Rune of Splinters', 'Ancient Rune of Prowess', 'Ancient Rune of Control', 'Ancient Rune of Decay', 'Rune of the Hunt',
                 'Rune of Accumulation', 'Rune of Consistency', 'Rune of Reach', 'Betrayal of Aldur', "Uhtred's Sidereus", "Kolr's Hunt", 'Masterwork Rune'},
             3: {'Soul Core of Opiloti', 'Soul Core of Citaqualotl', 'Soul Core of Ticaba', 'Soul Core of Cholotl'},
             4: {'Stoat Idol', 'Hawk Idol', 'Snake Idol', 'Primate Idol', 'Owl Idol', 'Cat Idol', 'Wolf Idol', 'Stag Idol', 'Boar Idol', 'Bear Idol', 'Ox Idol', 'Idol of Grold', 'Idol of Egrin',
                 'Idol of the Martyr', 'Idol of Yeena'},
             5: {'Emergent Instinct'}}
    for h in (900, 1080, 1440, 2160):
        tab.resize(h)
        for number, want in pages.items():
            want = want & set(items)
            page[240:1005, 30:858] = cv2.imread(f'{HERE}/samples/rune{number}.png')
            img = page if h == 1440 else cv2.resize(page, None, fx=h / 1440, fy=h / 1440, interpolation=cv2.INTER_AREA if h < 1440 else cv2.INTER_CUBIC)
            got = {n for n, _, _ in tab.read(img, stash.edges(img, h / 1080))}
            assert got == want, (h, number, got ^ want)
    print('rune tab ok')


def check_bag():
    """User's inventory (two keyboard grabs) and one with the controller UI, then the same items laid out as a 12x12 stash tab; nothing on other windows."""
    items = load(offline=True)
    rd = overlay.Reader(items)
    read, stacks, label = [], [], rd.label
    rd.label = lambda hit, n=1: (read.append(hit[0]), stacks.append(n), label(hit, n))[2]
    orbs = {(0, 0): 'Orb of Augmentation', (1, 0): 'Orb of Alchemy', (2, 0): 'Exalted Orb', (0, 1): 'Orb of Transmutation', (2, 1): 'Regal Orb', (6, 1): "Blacksmith's Whetstone",
            (0, 2): 'Regal Orb', (1, 2): 'Scroll of Wisdom', (2, 2): 'Orb of Alchemy', (3, 2): 'Vaal Orb', (6, 2): "Gemcutter's Prism", (0, 3): 'Greater Desert Rune', (1, 3): 'Vaal Orb',
            (3, 3): 'Chaos Orb', (5, 3): 'Perfect Orb of Transmutation', (6, 3): 'Season of the Hunt Overseer Precursor Tablet', (0, 4): 'Exalted Orb', (1, 4): 'Chance Shard',
            (2, 4): 'Verisium', (3, 4): 'Orb of Chance', (6, 4): 'Greater Orb of Augmentation', (7, 4): "Medved's Crest of the Circle", (8, 4): "Armourer's Scrap", (9, 4): "Artificer's Orb",
            (10, 4): "Medved's Saga", (11, 0): 'Cracklecreep Ruby Ring', (7, 3): "Ako's Answer Barrier Quarterstaff"}
    want = {at: n for at, n in orbs.items() if n in items}

    def grab(page, h, part):
        img = page if h == page.shape[0] else cv2.resize(page, (h * 16 // 9, h), interpolation=cv2.INTER_AREA if h < page.shape[0] else cv2.INTER_CUBIC)
        b = bag.area(part, img.shape[1], h)
        rd.grids[part].clear()
        read.clear(), stacks.clear(), rd.totals.clear()
        return rd.grid(img[b[1]:b[3], b[0]:b[2]], part, b[0])
    for h in (900, 1080, 1440, 2160):
        rd.resize(h)
        page = np.zeros((1440, 2560, 3), np.uint8)
        page[740:1160, 1660:] = cv2.imread(f'{HERE}/samples/bag.png')
        got = grab(page, h, 'bag')
        names = [n.removeprefix('Greater ') if h == 900 and 'Orb' in n else n for n in want.values()]      # the II in the corner is too small to read at 900
        assert sorted(read) == sorted(names), (h, set(read) ^ set(names))
        # stack counts, by eye: never wrong, and all read at the size of the grab
        counts = {(0, 0): 40, (1, 0): 20, (2, 0): 5, (0, 1): 23, (2, 1): 3, (0, 2): 20, (1, 2): 27, (2, 2): 3, (0, 3): 4, (1, 3): 20, (5, 3): 3, (0, 4): 20, (2, 4): 442, (8, 4): 2}
        for at, n in rd.grids['bag'].counts.items():
            assert n == counts.get(at, 1) or n is None and h < 1440, (h, at, n)
        worth = sum(items[name]['chaos'] * (n or 1) for name, n in zip(read, stacks))
        (x, _, text, _, _), = rd.totals
        assert x < min(g[0] for g in got) and text.rstrip('+') == 'รวม ' + overlay.price_text(worth, rd.divine, rd.exalted)[0] and text.endswith('+') == (None in stacks), (h, text)
        # labels sit under their items
        spots = {(round(((x / h * 1080 - 1271) / M.CELL) - (1 if n.startswith("Ako's") else .5)), round((y / h * 1080 - 590) / M.CELL) - 1) for (x, y, *_), n in zip(got, [want[k] for k in sorted(want)])}
        assert len(got) == len(want) and spots <= {(c, r) for c, r in want}, (h, spots - set(want))
        page[740:1160, 1660:] = cv2.imread(f'{HERE}/samples/bag2.png')
        grab(page, h, 'bag')
        assert ({'Omen of Amelioration', 'Perfect Essence of the Infinite', 'Orb of Chance'} | ({'Perfect Orb of Augmentation'} if h > 900 else set())) & set(items) <= set(read), (h, read)
    # shortcut: no grab of an ordinary stash tab yet, so its rows come from the inventory; replace by a real one when there is one
    rows = cv2.imread(f'{HERE}/samples/bag.png')[47:398, 30:884]
    row = [round(i * 70.17) for i in range(6)]
    for x, y in ((21, 216), (21, 263), (320, 272)):        # at 1440: a tab, in a folder, controller UI
        page = np.zeros((1440, 2560, 3), np.uint8)
        for n in range(12):
            at = y + round(n * 70.17)
            part = rows[row[n % 5]:row[n % 5] + 72]
            page[at:at + len(part), x:x + part.shape[1]] = part
        rd.resize(1440)
        grab(page, 1440, 'tab')
        assert read.count('Regal Orb') == 5 and read.count('Chaos Orb') == 2 and len(read) > 50, (x, y, len(read))
    page = np.zeros((1080, 1920, 3), np.uint8)
    page[530:850, 1090:1790] = cv2.imread(f'{HERE}/samples/bag-pad.png')
    rd.resize(1080)
    grab(page, 1080, 'bag')
    assert {'Orb of Alchemy', 'Vaal Orb', 'Orb of Chance', 'Chaos Orb'} <= set(read), read
    for other in sorted((HERE / 'samples').glob('*.png')):
        if not other.stem.startswith('bag'):
            # Favours has the same 12 columns but is never on the right
            for x, y in ((40, 150), (330, 200), (1300, 200))[:2 if other.stem.startswith(('real', 'deferred', 'favours')) else 3]:
                page = np.zeros((1440, 2560, 3), np.uint8)
                snip = cv2.imread(str(other))[:1440 - y, :2560 - x]
                page[y:y + snip.shape[0], x:x + snip.shape[1]] = snip
                for part in bag.PLACES:
                    assert grab(page, 1440, part) == [], (other.stem, part, x, y)
    print('inventory and stash tabs ok')


def check_count():
    """Stack counts in the special stash tabs, read by eye from the grabs, in the order of Tab.read(): hardly ever wrong; over glowing art they may stay unread."""
    want = {'abyss': (1080, (40, 240), [33, 1, 3, 2, 9, 12, 2, 44, 2, 4, 24, 1, 10]), 'delirium': (1080, (65, 165), [13, 4, 2, 3, 2, 1, 1]),
            'essence': (1080, (25, 123), [2, 2, 2, 1, 38, 48, 54, 29, 30, 15, 30, 6, 20, 33, 21, 16, 1, 5, 1, 1, 1, 2, 1, 1, 1, 1, 18, 19, 26, 9, 9, 12, 8, 7, 12, 16, 8, 12, 1, 9, 9, 8,
                                          3, 1, 29, 8, 2, 32, 8, 33, 15, 16, 3, 8, 3, 2, 14, 4]),
            'expedition_tab': (1080, (0, 161), [None, 36, 47, 21, 3, 4, 1, 1, 1, 1, 1, 13, 1, 2, 1, 1, 1]),      # the first one says 31K
            'fragment': (1440, (40, 287), [1, 2, 1, 1, 305, 4, 2]), 'ritual_tab': (1080, (92, 134), [2, 9, 1, 2, 1, 1, 11, 3, 2, 2, 3]),
            'rune': (1440, (30, 240), [3, 1, 54, 5, 3, 55, 8, 2, 54, 8, 2, 44, 8, 2, 5, 1, 1, 12, 2, 3, 2, 6, 1, 15, 1, 1, 10, 3, 1, 17, 2, 3, 1, 3, 3, 1, 1, 2, 1, 1, 4, 2, 1, 2, 2, 1, 1, 1, 1, 3])}
    items = load(offline=True)
    rd, seen, unread, wrong = overlay.Reader(items), 0, 0, []
    for part, (h, (x, y), counts) in want.items():
        rd.resize(h)
        rd.totals = []
        page, snip = np.zeros((h, h * 16 // 9, 3), np.uint8), cv2.imread(f'{HERE}/samples/{part}.png')
        page[y:y + snip.shape[0], x:x + snip.shape[1]] = snip
        b = rd.stash_box({})
        rd.stash(page[b[1]:b[3], b[0]:b[2]], {})
        names = [f[0] for f in rd.tabs[part].found]
        got = [rd.stacks[n][1] for n in names]
        assert len(got) == len(counts), (part, len(got))
        worth = sum(items[n]['chaos'] * (c or 1) for n, c in zip(names, got))
        assert len(rd.totals) == 1 and rd.totals[0][2].rstrip('+') == 'รวม ' + overlay.price_text(worth, rd.divine, rd.exalted)[0], (part, rd.totals)
        seen, unread = seen + len(got), unread + got.count(None)
        wrong += [(part, n, c, g) for n, c, g in zip(names, counts, got) if g is not None and g != c]
    print(f'stack counts: {seen} seen, {unread} unread, wrong: {wrong}')
    assert len(wrong) <= 1 and unread <= seen * .2


def check_rumours():
    """Real windows, cut from grabs at 1080, anywhere on the screen and at other sizes; no other window is taken for it."""
    want = {'rumours': ['Unknown ruins...', 'Endless cliffs...', 'Bleak and awful...'], 'rumours2': ['End of the circle...', 'Stardrinker...', 'A good fellow...'],
            'rumours3': ['Cold as ice...', 'A good fellow...'], 'rumours4': ["Nothin' to drink..."],
            'rumours5': ['Wild roaming free...', 'A good fellow...', 'Origin of the fall...'], 'rumours6': ['A good fellow...', 'Warm but risky...', 'Wild roaming free...'],
            'rumours-1440': ['Unknown ruins...', 'Reflective waters...']}
    r = rumours.Rumours()
    assert set(r.lines) == set(rumours.RUMOURS)
    for h in (900, 1080, 1440, 2160):
        r.resize(h)
        for (name, lines), (x, y) in zip(want.items(), ((0, 0), (1550, 0), (700, 300), (1550, 700), (13, 701), (901, 77), (0, 0))):
            page, snip = np.full((1080, 1920, 3), (60, 50, 10), np.uint8), cv2.imread(f'{HERE}/samples/{name}.png')
            if name.endswith('1440'):
                snip = cv2.resize(snip, None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA)
            page[y:y + snip.shape[0], x:x + snip.shape[1]] = snip
            img = cv2.resize(page, (h * 16 // 9, h), interpolation=cv2.INTER_AREA if h < 1080 else cv2.INTER_CUBIC)
            assert [line for line, *_ in r.read(img)] == lines, (h, name, r.read(img))
            assert all((side == 'sw') == (x < 1000) for *_, side in r.labels(img)), (h, name)
    r.resize(1440)
    for other in sorted((HERE / 'samples').glob('*.png')):
        if not other.stem.startswith('rumours'):
            page, snip = np.zeros((1440, 2560, 3), np.uint8), cv2.imread(str(other))[:1440, :2560]
            page[:snip.shape[0], :snip.shape[1]] = snip
            assert r.read(page) == [], other.stem
    print('island rumours ok')


def check_finder():
    """Each pattern finds its own mod and no other one, and every lowest roll splits the rolls at the right place."""
    hit = lambda q, t: all(re.search(p.removeprefix('!'), t, re.I | re.M) is None if p[0] == '!' else re.search(p, t, re.I | re.M) for p in re.findall('"([^"]+)"', q))
    texts = {k: (HERE / f'samples/{k}-mods.txt').read_text(encoding='utf-8').splitlines() for k in ('tablet', 'waystone')}
    roll = lambda t, n: t.replace('##%', '30%').replace('up to #%', 'up to 100%').replace('#', str(n))
    plain = lambda t: re.sub(r'(#|an) additional|s\b', '', t)       # one and many of the same mod
    for mods, kind in (((*finder.COMMON, *sum(finder.TABLETS.values(), ())), 'tablet'), (finder.AVOID, 'waystone')):
        for m in mods:
            own = [t for t in texts[kind] if re.search(finder.pattern(m), roll(t, 7), re.I)]
            assert len({plain(t) for t in own}) == 1, (m, own)
            for least in range(m[2], m[3] + 1) if len(m) > 2 else ():
                for n in range(m[2], m[3] + 1):
                    t = roll(own[0], n) if n > 1 or len(own) == 1 else 'Ritual Altars in Map allow rerolling Favours an additional time'
                    assert bool(re.search(finder.pattern(m, least), t, re.I)) == (n >= least), (m, least, n, finder.pattern(m, least))
    names = ('Item Rarity', 'Pack Size', 'Monster Rarity', 'Monster Effectiveness', 'Waystone Drop Chance')
    page = lambda tier, rolls, extra='': f'Waystone (Tier {tier})\nRevives Available: 0\n' + '\n'.join(f'{n}: +{v}%' for n, v in zip(names, rolls)) + '\n' + extra
    for i, m in enumerate(finder.WAYSTONE):
        assert m[0] == names[i]
        for least in (*range(2, 130), 200):
            for n in (1, 5, 9, 10, 19, 20, 99, 100, 101, 109, 110, 119, 120, 199, 200, 250, least - 1, least, least + 1):
                v = [1] * 5
                v[i] = n
                assert hit(finder.search('Waystone', want=[(m, least)]), page(15, v)) == (n >= least), (m, least, n, finder.pattern(m, least))
    for least in range(1, 17):
        assert [n for n in range(1, 17) if hit(finder.search('Waystone', [(finder.TIER, least)]), page(n, [5] * 5))] == list(range(least, 17)), least
    # a whole search: all, any one, and not with a mod to avoid
    a, b = (finder.TABLETS['Abyss'][0], 15), (finder.COMMON[0], 12)
    tab = lambda d, e: f'Abyss Tablet\n10 uses remaining\nAbysses in Map have {d}% increased chance to lead to an Abyssal Depths\nMonsters have {e}% increased Effectiveness'
    both, one = (finder.search('Abyss', [(finder.NEW, None)], [a, b], every=e) for e in (True, False))
    assert [hit(both, tab(*v)) for v in ((15, 12), (14, 12), (15, 11))] == [True, False, False] and [hit(one, tab(*v)) for v in ((15, 11), (14, 12), (14, 11))] == [True, True, False]
    assert not hit(one, tab(20, 15).replace('Abyss Tablet', 'Ritual Tablet')) and not hit(one, tab(20, 15).replace('10 uses', '9 uses'))
    chaos = finder.search('Waystone', want=[(finder.WAYSTONE[0], 40)], avoid=finder.AVOID[:4])
    assert hit(chaos, page(15, [40] * 5)) and not hit(chaos, page(15, [40] * 5, 'Monsters deal 20% of Damage as Extra Chaos')), chaos
    print('stash search ok')


def check_start():
    """The program from a cold start: a reader that has read nothing yet, a real book on the screen, then prices."""
    page, book = np.zeros((1080, 1920, 3), np.uint8), cv2.imread(f'{HERE}/samples/book.png')
    page[57:57 + book.shape[0], 3:3 + book.shape[1]] = book
    rd = overlay.Reader(load(offline=True), prices.by_name())
    o = object.__new__(overlay.Overlay)
    o.reader, o.on, o.over, o.base, o.job, o.next, o.stale, o.turn, o.sea, o.parts, o.faint = rd, True, None, None, None, 0, False, 0, False, {}, None
    o.worker, o.side, o.status, drawn = ThreadPoolExecutor(1), SimpleNamespace(attributes=lambda *a: None), '', []
    o.draw = lambda origin, labels, board=None: drawn.append(labels)
    real = overlay.game_rect, overlay.mouse, overlay.ImageGrab
    overlay.game_rect, overlay.mouse = lambda: (0, 0, 1920, 1080), lambda rect: (1000, 300)
    overlay.ImageGrab = SimpleNamespace(grab=lambda b, all_screens: Image.fromarray(page[..., ::-1].copy()).crop(b))
    try:
        o.tick()
        o.job[1].result()
        o.tick()
        assert o.status == 'show' and len(drawn[-1]) == 6, (o.status, drawn)
    finally:
        overlay.game_rect, overlay.mouse, overlay.ImageGrab = real
        o.worker.shutdown()
    print('cold start ok')


def check_look():
    """Every unit gives a short text, and a changed unit reaches labels that were already read."""
    want = {'auto': ['2.0d', '30c', '1.0c', '5ex', '<1ex'], 'divine': ['2.0d', '0.60d', '0.02d', '0.01d', '<.01d'],
            'chaos': ['100c', '30c', '1.0c', '0.50c', '<.01c'], 'exalted': ['1000ex', '300ex', '10ex', '5.0ex', '0.01ex']}
    try:
        for unit, texts in want.items():
            overlay.LOOK['unit'] = unit
            assert [overlay.price_text(c, 50, .1)[0] for c in (100, 30, 1, .5, .001)] == texts, unit
        rd = overlay.Reader(load(offline=True))
        overlay.LOOK['unit'] = 'chaos'
        each, all5 = (rd.label(('Divine Orb', 1, 0, None), n)[0] for n in (None, 5))
        overlay.LOOK['stack'] = 'one'
        assert each.endswith('+') and rd.label(('Divine Orb', 1, 0, None), 5)[0] == each[:-1] != all5, (each, all5)
    finally:
        overlay.LOOK.update(unit='auto', stack='all')
    print('label settings ok')


def check_exchange():
    """User's Currency Exchange list: every priced item of two scroll positions and the Conquerors page, no labels while it scrolls, nothing on other windows."""
    items = load(offline=True)
    ex = exchange.Exchange(items)
    orbs = [t + o for o in ('Orb of Augmentation', 'Orb of Transmutation', 'Regal Orb') for t in ('', 'Greater ', 'Perfect ')]
    want = {'exchange': orbs + ['Exalted Orb', 'Greater Exalted Orb', 'Chaos Orb', 'Greater Chaos Orb', 'Perfect Chaos Orb', 'Vaal Orb', 'Orb of Alchemy', 'Divine Orb',
                                'Orb of Chance', 'Orb of Annulment', "Artificer's Orb", 'Fracturing Orb', "Lesser Jeweller's Orb", "Greater Jeweller's Orb", "Perfect Jeweller's Orb",
                                'Transmutation Shard', 'Regal Shard', "Artificer's Shard", 'Chance Shard', "Armourer's Scrap", "Blacksmith's Whetstone", "Arcanist's Etcher",
                                "Glassblower's Bauble", "Gemcutter's Prism"],
            # priced by poe.ninja only; the Bloodvials differ in their heads, beside the stack count; Mark of Silas has no price
            'exchange3': ['Sanguar Resin', 'Sanguar Thread', 'Sanguar Oil', 'Crimson Iron', 'Sanguine Iron', 'Sovereign Iron', 'Scarlet Hide', 'Incurable Hide', 'Undying Hide',
                          'Vermilion Gold', 'Auric Gold', 'Eternal Gold', 'Raw Bloodstone', 'Bloodvial of Komaki', 'Bloodvial of Eldra', 'Bloodvial of Rithva', 'Bloodvial of Sevira',
                          "Sevira's First Signet", "Sevira's Second Signet", "Sevira's Third Signet"],
            'exchange2': ['Perfect Essence of ' + n for n in ('the Body', 'the Mind', 'Enhancement', 'Abrasion', 'Flames', 'Insulation', 'Ice', 'Thawing', 'Electricity', 'Grounding', 'Ruin',
                                                              'Command', 'Battle', 'Sorcery', 'Haste', 'Alacrity', 'the Infinite', 'Seeking', 'Opulence')]
                         + ['Essence of ' + n for n in ('Hysteria', 'Delirium', 'Horror', 'Insanity', 'the Abyss', 'the Breach')] + ['Simulacrum Splinter', 'Simulacrum', "Raven's Reflection", 'Raven-Touched Shard']
                         + ['Diluted Liquid Ire', 'Diluted Liquid Guilt', 'Diluted Liquid Greed', 'Liquid Paranoia', 'Liquid Envy', 'Liquid Disgust', 'Liquid Despair',
                            'Concentrated Liquid Fear', 'Concentrated Liquid Suffering']}
    want = {k: [n for n in v if n in items] for k, v in want.items()}
    for h in (900, 1080, 1440, 2160):
        ex.resize(h)
        x0, y0, x1, y1 = ex.box()
        for name, names in want.items():
            page = np.zeros((1440, 2560, 3), np.uint8)
            snip = cv2.imread(f'{HERE}/samples/{name}.png')
            page[172:172 + snip.shape[0], 525:525 + snip.shape[1]] = snip
            img = page if h == 1440 else cv2.resize(page, None, fx=h / 1440, fy=h / 1440, interpolation=cv2.INTER_AREA if h < 1440 else cv2.INTER_CUBIC)
            img = img[y0:y1, x0:x1]
            assert ex.read(img) == []       # just opened or scrolled
            got = [hit[0] for hit, _, _ in ex.read(img)]
            assert got == names, (h, name, set(got) ^ set(names))
            assert ex.read(np.roll(img, -round(20 * ex.k), 0)) == []
        for other in sorted((HERE / 'samples').glob('*.png')):
            if not other.stem.startswith('exchange'):
                for x, y in ((40, 150), (330, 200), (540, 180), (330, 270)):
                    page = np.zeros((1440, 2560, 3), np.uint8)
                    snip = cv2.imread(str(other))
                    page[y:y + snip.shape[0], x:x + snip.shape[1]] = snip
                    if h == 1440:
                        img = page[y0:y1, x0:x1]
                        ex.read(img)
                        assert ex.read(img) == [], (other.stem, x, y, ex.shown)
    print('exchange list ok')


def check_hover():
    """The item under the mouse in a drawn inventory: found by its green cells, priced in the tooltip, nothing on empty cells or without green."""
    items, rng = load(offline=True), np.random.default_rng(3)
    rd = overlay.Reader(items)
    some = {}
    for n, i in items.items():
        some.setdefault(tuple(i.get('size', (1, 1))), []).append(n)
    n = 0
    for h in (1080, 1440):
        rd.resize(h)
        w, bag = h * 16 // 9, rd.bag
        gx, gy = bag.grid(w)
        for size, names in some.items():
            for name in rng.choice(names, min(6, len(names)), False):
                if size[1] > inventory.ROWS or 'Orb' in name:   # numerals: see numeral()
                    continue
                page = np.full((h, w, 3), 10, np.uint8)
                c, r = int(rng.integers(0, inventory.COLS - size[0] + 1)), int(rng.integers(0, inventory.ROWS - size[1] + 1))
                x, y, m = round(gx + c * rd.cell), round(gy + r * rd.cell), rd.matchers[size]
                spot = page[y:y + m.size[1], x:x + m.size[0]]
                draw = lambda back: M.prepare(items[name]['icon'], m.size, size, back)[2].clip(0, 255).astype(np.uint8)[:spot.shape[0], :spot.shape[1]]
                look = lambda at: rd.hover(lambda b: page[b[1]:b[3], b[0]:b[2]], at, w)
                mouse = gx + (c + size[0] - .5) * rd.cell, gy + (r + size[1] - .5) * rd.cell
                spot[:] = draw(M.BLUE)
                assert look(mouse) == [], name
                spot[:] = draw(np.array([4, 40, 4], np.float32))
                area = bag.read(page[slice(*bag.box(w)[1::2]), slice(*bag.box(w)[::2])], bag.under(*mouse, w), w) and bag.area
                got = look(mouse)
                if not got:     # its art hides the green, or it is too like another: no price is fine, a wrong one is not
                    continue
                assert area == (c, r, c + size[0], r + size[1]) and got[0][4] == 's', (name, area)
                a, b = items[name]['chaos'], items[bag.hit[0]]['chaos']
                assert bag.hit[0] == name or abs(a - b) <= 1 or '?' in got[0][2], (name, bag.hit)
                n += 1
                # with a tooltip the price ends left of its first line
                f, line = inventory.TITLES[bool(items[bag.hit[0]].get('unique'))]
                t = cv2.imread(f'{HERE.parent}/src/{f}')
                t = cv2.resize(t, None, fx=rd.k * .75, fy=rd.k * .75, interpolation=cv2.INTER_AREA)
                tx = round(mouse[0] - 400 * rd.k)
                page[100:100 + t.shape[0], tx:tx + t.shape[1]] = t
                cv2.putText(page, 'Stack', (tx + 200, round(100 + (line + 5) * rd.k)), 0, .5 * rd.k, (200, 200, 200), 1)
                (px, py, text, _, anchor, unit), = look(mouse)
                assert unit == {'d': 'Divine Orb', 'c': 'Chaos Orb', 'x': 'Exalted Orb'}[text.strip('?')[-1]] and anchor == 'se' and tx + 180 < px < tx + 202 and abs(py - 100 - line * rd.k) < 14 * rd.k, (name, px, py)
                assert look((w - 5, 5)) == [] and look((gx - 5, gy + 5)) == []
    assert n > 60, n
    # another item put in the same place is read again
    page = np.full((h, w, 3), 10, np.uint8)
    x, y, m = round(gx), round(gy), rd.matchers[1, 1]
    for name in ('Chaos Orb', 'Exalted Orb'):
        page[y:y + m.size[1], x:x + m.size[0]] = M.prepare(items[name]['icon'], m.size, (1, 1), np.array([4, 40, 4], np.float32))[2].clip(0, 255)
        assert look((gx + 30, gy + 30)) and bag.hit[0] == name, (name, bag.hit)
    print('inventory hover ok:', n, 'items')


def check_book():
    """The Expedition book: a real grab at several screen heights, then every recipe drawn on a page."""
    cv2.setNumThreads(1)
    book = expedition.Book({'Runic Alloy': 2.5})
    screen = np.zeros((1080, 1920, 3), np.uint8)
    snip = cv2.imread(f'{HERE}/samples/book.png')
    screen[57:57 + snip.shape[0], 3:3 + snip.shape[1]] = snip
    want = ['Crackling Flux', 'Blazing Flux', 'Chilling Flux', 'Orb of Alchemy', 'Runic Alloy', "Artificer's Orb"]
    for h in (900, 1080, 1440, 2160):
        book.resize(h)
        x0, y0, x1, y1 = book.box()
        img = cv2.resize(screen, (h * 16 // 9, h), interpolation=cv2.INTER_AREA if h < 1080 else cv2.INTER_CUBIC)
        got = book.read(img[y0:y1, x0:x1])
        assert [r[0][0] for _, r in got] == want, (h, got)
        assert all(abs(y * 1080 / h - e) < 4 for (y, _), e in zip(got, (171, 252, 333, 414, 461, 508))), (h, got)
        assert [r[0][1:] for _, r in got] == [(1, None)] * 4 + [(2, 2.5), (3, None)]
        assert book.read(np.full_like(img[y0:y1, x0:x1], 90)) == []
    book.resize(1080)
    # from the live game: two rows with the same runes, and a reward that is no item
    got = book.read(cv2.imread(f'{HERE}/samples/book2.png'))
    assert [sorted(n for n, _, _ in r) for _, r in got] == [['Greater Orb of Transmutation'], ['Uncut Skill Gem (Level 19)'], ['Mind Rune', 'Ward Rune'],
                                                             ['Mind Rune', 'Ward Rune'], ['Uncut Skill Gem']], got
    sheet = cv2.imread(f'{HERE.parent}/src/runes.png')
    side, size, rng, n = sheet.shape[0], expedition.TILE, np.random.default_rng(1), 0
    todo = [r for r in book.recipes if r[0][0] != 33]       # 33 is drawn like 32 and has one recipe, a quest key
    for i in range(0, len(todo), 11):
        page = np.full((1080, 1920, 3), (120, 135, 145), np.uint8)
        for row, (runes, *_) in enumerate(todo[i:i + 11]):
            for c, rune in enumerate(runes):
                if (i // 11 + row) % 2:
                    rune = {20: 34, 22: 35}.get(rune, rune)     # black ink
                x, y = round(expedition.FIRST_X + c * expedition.PITCH - size / 2), 155 + row * 48
                page[y:y + size, x:x + size] = cv2.resize(sheet[:, rune * side:(rune + 1) * side], (size, size), interpolation=cv2.INTER_AREA)
        page = np.clip(cv2.GaussianBlur(page, (0, 0), .6) + rng.normal(0, 6, page.shape), 0, 255).astype(np.uint8)
        a = book.area()
        got = [r for _, r in book.rows(page[a[1]:a[3], a[0]:a[2]])]
        assert got == [r[1] for r in todo[i:i + 11]], (i, got)
        n += len(got)
    # a row whose last rune is unreadable must stay without a label, though a shorter recipe fits
    page = np.full((1080, 1920, 3), (150, 165, 175), np.uint8)
    for c, rune in enumerate((3, 2, None)):
        x, y = round(expedition.FIRST_X + c * expedition.PITCH - size / 2), 155
        art = sheet[:, (rune or 0) * side:((rune or 0) + 1) * side].copy()
        if rune is None:
            art[12:-12, 12:-12] = rng.integers(0, 255, art[12:-12, 12:-12].shape)
        page[y:y + size, x:x + size] = cv2.resize(art, (size, size), interpolation=cv2.INTER_AREA)
    a = book.area()
    assert book.rows(page[a[1]:a[3], a[0]:a[2]]) == []
    page[155:155 + size, round(expedition.FIRST_X + 1.5 * expedition.PITCH):] = (150, 165, 175)
    assert [r[1][0][0] for r in book.rows(page[a[1]:a[3], a[0]:a[2]])] == ['Orb of Augmentation']
    print('expedition book ok:', n, 'recipes')


def check_download():
    """Only https to the known servers, and icons load from a folder with Thai letters."""
    for url in ('http://web.poecdn.com/a.png', 'https://example.com/a.png', 'file:///C:/Windows/win.ini', 'https://web.poecdn.com@example.com/a', 'https://web.poecdn.com.example.com/a'):
        try:
            prices.get(url)
        except ValueError:
            continue
        raise AssertionError(url)
    try:
        prices.Redirect().redirect_request(None, None, 302, '', {}, 'https://example.com/')
        raise AssertionError('redirect')
    except ValueError:
        pass
    src = next((prices.DIR / 'icons').glob('*.png'))
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d, 'ทดสอบ.png')
        prices.save(f, src.read_bytes())
        assert M.load_icon(f) is not None and M.load_icon(f.with_name('none.png')) is None
    print('download rules ok')


def check_ninja():
    """poe.ninja lists become chaos prices, and poe2scout still loads when poe.ninja fails."""
    data = {'core': {'primary': 'divine', 'rates': {'chaos': 20}}, 'items': [{'id': 'a', 'name': 'A', 'image': 'u'}, {'id': 'b', 'name': 'B', 'image': 'u'}],
            'lines': [{'id': 'a', 'primaryValue': .5}, {'id': 'b', 'primaryValue': 0}, {'id': 'c', 'primaryValue': 1}]}
    assert prices.ninja(data) == {'A': {'chaos': 10, 'url': 'u'}}
    real = prices.get

    def fail(url):
        raise OSError('offline')
    prices.get = fail
    try:
        assert prices.gaps('conquerors') == {}
    finally:
        prices.get = real
    print('poe.ninja ok')


def check_update():
    """Only a higher version with the right checksum from our own releases gets installed."""
    real, exe = prices.get, b'new program'
    good = f'https://github.com/{update.REPO}/releases/download/v9.0.0/{update.ASSET}'
    sha = hashlib.sha256(exe).hexdigest()

    def release(tag):
        body = {'tag_name': tag, 'body': '## New\r\n- **Abyss** `tab`', 'assets': [{'name': update.ASSET, 'browser_download_url': good, 'digest': 'sha256:' + sha}]}
        prices.get = lambda url, limit=0: json.dumps(body).encode() if 'api.github.com' in url else exe
        return update.check()

    try:
        assert release('v' + update.VERSION) is None and release('v0.9.9') is None and release('nightly') is None
        assert update.number('v1.10.0') > update.number('v1.9.0')
        new = release('v9.0.0')
        assert new['notes'] == 'New\n- Abyss tab'
        with tempfile.TemporaryDirectory() as d:
            update.EXE, update.OLD, update.NEW = (pathlib.Path(d, n) for n in ('a.exe', 'a.old', 'a.new'))
            update.EXE.write_bytes(b'old program')
            for bad in ({**new, 'sha256': '0' * 64}, {**new, 'url': 'https://github.com/other/repo/releases/download/a.exe'}):
                try:
                    update.install(bad)
                except ValueError:
                    assert update.EXE.read_bytes() == b'old program' and not update.OLD.exists()
                    continue
                raise AssertionError(bad)
            update.install(new)
            assert update.EXE.read_bytes() == exe and update.OLD.read_bytes() == b'old program'
    finally:
        prices.get = real
    print('update ok')


def check_report():
    log = report.Log()
    for _ in range(3):
        print('screen grab failed:', pathlib.Path.home() / 'x.py', file=log)
    with tempfile.TemporaryDirectory() as d:
        report.DIR = pathlib.Path(d, 'reports')
        img = Image.fromarray(np.random.default_rng(1).integers(0, 255, (40, 60, 3), np.uint8))
        with zipfile.ZipFile(report.save({'status': 'wait'}, log, img)) as z:
            text = z.read('report.txt').decode()
            assert 'status: wait' in text and text.count('screen grab failed') == 1 and str(pathlib.Path.home()) not in text, text
            with z.open('game.png') as f:
                assert np.array_equal(np.array(Image.open(f)), np.array(img))
    print('report ok')


if __name__ == '__main__':
    check_report()
    check_finder()
    check_download()
    check_ninja()
    check_update()
    check_look()
    with ProcessPoolExecutor(max(2, os.cpu_count() * 5 // 8)) as ex:
        start, sea, counts, real, book, abyss, fragment, rune, market, grids, hover = ex.submit(check_start), ex.submit(check_rumours), ex.submit(check_count), ex.submit(check_real), ex.submit(check_book), ex.submit(check_abyss), ex.submit(check_fragment), ex.submit(check_rune), ex.submit(check_exchange), ex.submit(check_bag), ex.submit(check_hover)
        parts = {cell: [ex.submit(icons, cell, i) for i in range(SHARDS)] for cell in (52.6, 70.1)}
        start.result()
        sea.result()
        counts.result()
        real.result()
        book.result()
        abyss.result()
        fragment.result()
        rune.result()
        market.result()
        grids.result()
        hover.result()
        for cell, p in parts.items():
            check_icons(cell, [f.result() for f in p])
    print('all ok')
