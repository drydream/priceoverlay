"""Writes src/stash.json: where each item sits in the special stash tabs, from the game's own layout tables.

Run after a game patch: python tools/stash.py <folder with the exported tables, e.g. game-data/tables/English>
"""
import json
import pathlib
import sys

TABS = 'Abyss', 'Ritual', 'Essence', 'Delirium', 'Expedition', 'Fragment', 'Socketable'   # the last one is the rune tab, with 5 pages
# layout units to px at 1080, fitted on grabs of the Abyss tab (within 1 px)
SCALE, LEFT, TOP = .6761, 16.85, 125.94
SLOT = {'Expedition': 82, 'Fragment': 78}   # these two tables have no slot size; both measured on grabs (frames 53-56 px)
ICON = {'Expedition': 70}   # icon inside the frame, where smaller than it (47 px on that grab)


def main(folder):
    folder = pathlib.Path(folder)
    names = [b['Name'] for b in json.loads((folder / 'BaseItemTypes.json').read_text(encoding='utf-8'))]
    out = {}
    for tab in TABS:
        places = {}
        for r in json.loads((folder / f'{tab}StashTabLayout.json').read_text(encoding='utf-8')):
            item = r.get('StoredItem', r.get('BaseItemType'))
            slot = SLOT.get(tab) or r['SlotSize']
            w, h = r.get('Width') or 1, r.get('Height') or 1
            if item is None or w != h or w > 1 and tab != 'Fragment' or r.get('_unk_53'):     # _unk_53: old splinters whose places the game does not draw
                continue    # shortcut: other big places are left out; no price comes for them yet
            slot *= w
            # [centre x, centre y, frame size] at 1080, page of the tab (rune tab), shown when empty (else only its item shows it), icon size
            places[names[item]] = [round(LEFT + SCALE * (r['XOffset'] + slot / 2)), round(TOP + SCALE * (r['YOffset'] + slot / 2)), round(SCALE * slot),
                                   r.get('SubGroup') or 0, r.get('ShowIfEmpty', not r.get('HideIfEmpty', False)), round(SCALE * ICON.get(tab, slot))]
        out[tab] = places
        print(tab, len(places), 'places')
    path = pathlib.Path(__file__).parents[1] / 'src' / 'stash.json'
    path.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1])
