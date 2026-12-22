// Writes the rune art of the Expedition book to a folder. Used by expedition.py.
import * as fs from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
const [data, game, out] = process.argv.slice(2);
const lib = f => import(pathToFileURL(`${data}/node_modules/pathofexile-dat/dist/${f}`));
const { FileLoader, CachingBundleLoader, SteamBundleLoader } = await lib('cli/bundle-loaders.js');
const { parseSpriteIndex } = await lib('sprites/layout-parser.js');
const files = await FileLoader.create(new CachingBundleLoader(new SteamBundleLoader(game)));
const art = parseSpriteIndex(await files.getFileContents('Art/UIImages1.txt')).filter(i => i.name.includes('/Expedition/Tome/4K/TomeR'));
const sheets = [...new Set(art.map(i => i.spritePath))];
for (const [n, p] of sheets.entries()) await fs.writeFile(`${out}/${n}.dds`, await files.getFileContents(p));
// the library calls the horizontal offset "top" and the vertical one "left"
await fs.writeFile(`${out}/art.json`, JSON.stringify(art.map(i => ({ name: i.name.split('/').pop(), sheet: sheets.indexOf(i.spritePath), box: [i.top, i.left, i.top + i.width, i.left + i.height] }))));
process.exit(0);
