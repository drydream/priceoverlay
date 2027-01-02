"""Search texts for the game's own stash search box: pick tablet or Waystone mods, paste the text, and the game lights up every match.

Mod texts are the English ones of patch 1.0, see tests/samples/tablet-mods.txt and waystone-mods.txt.
"""
import re

LONGEST = 250       # letters the search box takes
# A mod is (name for the user, pattern, lowest roll, highest roll); # in the pattern is the roll. Without rolls it is only there or not.
COMMON = (('Monster Effectiveness', '^monsters have #% inc', 10, 15), ('Item Rarity', '#%.*rarity of items found', 8, 12), ('Pack Size', '#%.*pack size in map', 5, 7),
          ('Monster Rarity', '#% increased monster rar', 15, 20), ('Rare Monsters', '#%.*number of rare mon', 25, 35), ('Magic Monsters', '#% increased magic', 30, 40),
          ('Waystones ที่ดรอป', '#%.*of waystones found', 30, 40), ('Gold', '#%.*gold found', 25, 35), ('Experience', '#%.*experience gain', 12, 18),
          ('เพิ่ม random Modifier', 'additional random mod'))
NEW = ('ยังไม่เคยใช้ (10 uses)', '10 uses')
TABLETS = {
    'Abyss': (('โอกาสเจอ Abyssal Depths', '#%.*abyssal depths', 10, 20), ('Abyssal Modifiers', '#%.*abyssal mod', 20, 30), ('Rare Monsters จาก Abyss', '# add.*from abysses', 2, 3),
              ('Abyss เพิ่ม 4 จุด', '#%.*four add', 20, 40), ('Effectiveness ต่อ Pit', '#%.*closed pit', 8, 12), ('จำนวนมอนสเตอร์', 'abysses in map spawn #%', 20, 30),
              ('Desecrated Currency', '#%.*desecrated curr', 20, 30), ('Pit มีรางวัล 2 เท่า', 'twice as likely')),
    'Ritual': (('โอกาสเป็น Omen', '#%.*be omens', 35, 70), ('Defer ถูกลง', 'deferring fav.*#%', 20, 30), ('Reroll ถูกลง', 'rerolling favours at.*#%', 20, 30),
               ('Reroll เพิ่ม (ครั้ง)', 'rerolling favours # add', 1, 3), ('Tribute เพิ่ม', '#% increased trib', 18, 30), ('Defer กลับมาเร็วขึ้น', '#% sooner', 25, 40),
               ('Reroll แล้วฟรี', '#%.*no tribute', 3, 6), ('Rare Monsters', '#%.*to be rare', 25, 40)),
    'Delirium': (('Simulacrum Splinters', '#%.*simulacrum spl', 15, 30), ('Unique Bosses', '#%.*spawn uni', 15, 30), ('Mirror Shards', '#%.*mirror shards', 12, 26),
                 ('Fracturing Mirrors', '#%.*fracturing mir', 15, 30), ('Pack Size ของ Delirium', 'delirium monsters.*#%', 15, 30), ('Deliriousness', '#%.*deliriousness', 15, 30),
                 ('หมอกอยู่นานขึ้น (วินาที)', 'lasts # add', 6, 12), ('หมอกหายช้าลง', '#% slower', 20, 30), ('ฆ่า Rare หยุดเวลา (วินาที)', 'timer for # sec', 3, 5)),
    'Expedition': (('เพิ่ม Verisium Remnant', '#%.*additional verisium rem', 30, 40), ('Duplicate Runic Monsters', '#%.*duplicate runic', 30, 40), ('Logbooks', '#%.*logbooks', 15, 25),
                   ('Expedition Monster Rarity', '#%.*expedition monster rar', 15, 25), ('Runic Monster Markers', '#%.*monster markers', 15, 25), ('Verisium', '#% increased verisium', 15, 25),
                   ('เพิ่ม Runic Modifier', '#%.*additional runic mod', 25, 35), ('ระเบิดกว้างขึ้น', '#%.*explosive area', 5, 10), ('บอสในน้ำแข็ง', 'encased in ice'),
                   ('Vaal Relics', 'vaal relic'), ('Strongbox ฝังดิน', 'buried strongbox')),
    'Breach': (('Hiveblood', '#%.*hiveblood', 30, 60), ('Wombgifts', '#%.*of wombgifts', 30, 60), ('Wombgift เลเวลสูงขึ้น', '#%.*level higher', 10, 30), ('Vruun', '#%.*vruun', 20, 50),
               ('Effectiveness ของ Rare', '#%.*rare breach mon', 5, 20), ('Pack Size ของ Breach', '^breaches in map have #%', 5, 15), ('Rare เมื่อ Stabilised', 'when stabilised')),
    'Temple': (('เพิ่ม Crystal', '#%.*additional crystal', 5, 10), ('Unique Monster', '#%.*beacon unique', 10, 25), ('มอนสเตอร์เพิ่ม 1 กลุ่ม', '#%.*extra packs', 30, 60),
               ('Pack Size รอบ Beacon', '#%.*pack size for', 10, 30), ('หีบเป็น Rare', '#%.*chests are rare', 30, 60), ('เรียกมอนสเตอร์เพิ่ม', '#%.*summon add', 25, 50)),
    'Overseer': (('Item Rarity จากบอส', '#%.*rarity of items dropped', 35, 60), ('Item Quantity จากบอส', '#%.*quantity of items dropped', 13, 20),
                 ('Waystones จากบอส', '#%.*waystones dropped', 18, 30), ('Experience จากบอส', 'bosses grant #%', 40, 80)),
    'Irradiated': ()}
TIER, SIX = ('Tier', r'er #\)', 1, 16), ('ครบ 6 mod (Revives 0)', 'le: 0')
WAYSTONE = (('Item Rarity', 'm rar.*#%', 1, 999), ('Pack Size', 'k size.*#%', 1, 999), ('Monster Rarity', 'r rar.*#%', 1, 999), ('Monster Effectiveness', 'r ef.*#%', 1, 999),
            ('Waystone Drop Chance', 'p chance.*#%', 1, 999))
AVOID = (('ลด max Resistance', 'maximum player res'), ('Monster Damage', 'increased monster dam'), ('Monster Life', 'more monster life'), ('Extra Chaos', 'extra chaos'), ('Extra Fire', 'extra fire'),
         ('Extra Cold', 'extra cold'), ('Extra Lightning', 'extra light'), ('Penetration', 'penetrates'), ('Critical Hit', 'critical hit chance'), ('ความเร็วมอนสเตอร์', 'movement speed'),
         ('Recovery ลด', 'less recovery'), ('Cooldown ช้าลง', 'less cooldown'), ('Flask Charges ลด', 'flask charges'), ('Elemental Weakness', 'elemental weak'), ('Enfeeble', 'enfeeble'),
         ('Temporal Chains', 'temporal ch'))
WAY = 'Waystone'
KINDS = (WAY, *TABLETS)


def at_least(n, high):
    """Pattern of the whole numbers from n up to at least high. What stands left of the number does not matter: a longer number is a higher one."""
    out, s = [], str(n)
    for i in range(len(s) - 1, -1, -1):     # the same start, one digit higher, then anything
        low = int(s[i]) + (i < len(s) - 1)
        if low <= 9 and int(s[:i] + str(low) + '0' * (len(s) - i - 1)) <= high:
            top = int(str(high)[i]) if len(str(high)) == len(s) and s[:i] == str(high)[:i] else 9
            out.append(s[:i] + (str(low) if low == top else '.' if (low, top) == (0, 9) else f'[{low}-{top}]') + '.' * (len(s) - i - 1))
    out += [r'\d' + '.' * (d - 1) for d in range(len(s) + 1, len(str(high)) + 1)]
    return out[0] if len(out) == 1 else '(' + '|'.join(out) + ')'


def pattern(mod, least=None):
    """Pattern of a mod with a roll of `least` or more; None: any roll."""
    _, text, *rolls = mod
    if '#' not in text:
        return text
    if least is None or least <= rolls[0]:
        return re.sub(r'^#%?( |\.\*)|( |\.\*)#%?$|#', lambda m: '.*' if m[0] == '#' else '', text)
    return text.replace('#', at_least(min(least, rolls[1]), rolls[1]))


def search(kind, must=(), want=(), avoid=(), every=True):
    """Text for the search box. must, want: [(mod, lowest roll or None)], avoid: [mod]; every: all of want, else any one of them."""
    terms = [] if kind == WAY else [kind.lower() + ' tablet']
    terms += [pattern(*m) for m in must]
    wanted = [pattern(*m) for m in want]
    terms += wanted if every else ['|'.join(wanted)] * bool(wanted)
    if avoid:
        terms.append('!' + '|'.join(pattern(m) for m in avoid))
    return ' '.join(f'"{t}"' for t in terms)
