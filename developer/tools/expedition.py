"""Rebuilds src/runes.png and src/recipes.json from the game after a patch.

python tools/expedition.py <game-data folder> [<Path of Exile 2 folder>]     needs node, and the exported tables in game-data
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

from PIL import Image

HERE = pathlib.Path(__file__).parent
SRC = HERE.parent / 'src'
DATA = pathlib.Path(sys.argv[1])
GAME = sys.argv[2] if len(sys.argv) > 2 else r'D:\SteamLibrary\steamapps\common\Path of Exile 2'


def table(name):
    return json.loads((DATA / 'tables/English' / f'{name}.json').read_text(encoding='utf-8'))


with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['node', HERE / 'expedition.mjs', DATA, GAME, tmp], check=True)
    art = {a['name']: a for a in json.loads(pathlib.Path(tmp, 'art.json').read_text())}

    def picture(name):
        a = art[name]
        with Image.open(pathlib.Path(tmp, f"{a['sheet']}.dds")) as im:
            return im.convert('RGBA').crop(a['box'])

    tile = picture('TomeRuneBgRegular')
    runes = table('Expedition2Runes')
    sheet = Image.new('RGB', (tile.width * (len(runes) + 2), tile.height))
    for n, r in enumerate(runes):       # each rune on its paper tile, in table order
        sheet.paste(Image.alpha_composite(tile, picture(r['TomeArt'].split('/')[-1]).resize(tile.size)).convert('RGB'), (n * tile.width, 0))
    # Opulent and Wisdom are bright on dark here, but the game has also drawn them in black ink like the others
    ink = Image.new('RGB', tile.size, (45, 35, 30))
    for n, name in enumerate(('Opulent', 'Wisdom'), len(runes)):
        glyph = picture('TomeRune' + name).resize(tile.size)
        bright = Image.composite(glyph.convert('RGB'), Image.new('RGB', tile.size), glyph.getchannel('A')).convert('L').point(lambda v: min(255, max(0, (v - 90) * 3)))
        sheet.paste(Image.composite(ink, tile.convert('RGB'), bright), (n * tile.width, 0))
    sheet.save(SRC / 'runes.png')

items = table('BaseItemTypes')
recipes = {}
for r in table('Expedition2Recipes'):
    # without an item it is a text such as "[Rarity|Unique] Boots"
    name = items[r['Reward']]['Name'] if r['Reward'] is not None else re.sub(r'\[[^|\]]*\|([^\]]*)\]', r'\1', r['Description'])
    recipes.setdefault(tuple(r['Runes']), {})[name, r['RewardCount']] = 1
out = []
for key, rewards in recipes.items():      # a few rune rows stand for two rewards; one stands for every level of a flux
    names = [n for n, _ in rewards]
    out.append([list(key), [list(r) for r in rewards] if len(names) < 4 else [[os.path.commonprefix(names) + '?)', 1]]])
(SRC / 'recipes.json').write_text('[\n' + ',\n'.join(json.dumps(o) for o in out) + '\n]\n', encoding='utf-8')
print(tile.size, len(runes), 'runes', len(out), 'recipes')
