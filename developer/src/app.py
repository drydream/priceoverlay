"""Price Overlay: the control window. Run: python src/app.py

No login, no account data, no game memory or files, no clicks or keys sent to the game.
"""
import ctypes
import json
import pathlib
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from PIL import ImageGrab

import finder
import overlay
import prices
import report
import update

NAME = 'Price Overlay'
REFRESH = 30 * 60       # s between price downloads
RETRY = 60              # s before the next try after a failed one, and the shortest time between two clicks
BG, CARD, TEXT, DIM = '#15161b', '#20222a', '#f0ece2', '#9a9da8'
GOLD, GREEN, RED = '#ffd24a', '#6fd08c', '#ff7b72'
SAFE = ('✓ ไม่มีการล็อกอิน ไม่ขอรหัสผ่านหรือข้อมูลบัญชี\n'
        '✓ เป็นแค่ overlay: ดูภาพหน้าจอแล้ววางป้ายราคาทับ\n'
        '✓ ไม่อ่านหน่วยความจำเกม ไม่แก้ไฟล์เกม\n'
        '✓ ไม่กดปุ่มหรือคลิกแทนผู้เล่น')
STATUS = {'off': ('ปิดอยู่', 'กดปุ่มด้านล่างหรือ {key} เพื่อเปิด', DIM),
          'nogame': ('พร้อม รอเปิดเกม', 'เปิด Path of Exile 2 แบบ Windowed Fullscreen', GOLD),
          'back': ('พร้อม เจอเกมแล้ว', 'กลับไปที่เกม แล้วเปิดหน้าต่างที่ติ๊กไว้ด้านล่าง', GREEN),
          'wait': ('พร้อม', 'เปิดหน้าต่างที่ติ๊กไว้ด้านล่าง', GREEN),
          'show': ('กำลังแสดงราคา', '{n} ชิ้น', GREEN),
          'error': ('อ่านหน้าจอไม่ได้', 'กำลังลองใหม่เอง', RED)}

VERSION_TEXT = {'': ('v{old}', CARD, DIM),
                'check': ('v{old} · กำลังเช็กเวอร์ชันใหม่...', CARD, DIM),
                'latest': ('v{old} ล่าสุดแล้ว · กดเพื่อเช็กอีกครั้ง', CARD, TEXT),
                'unknown': ('v{old} · เช็กเวอร์ชันไม่ได้ กดเพื่อลองใหม่', CARD, TEXT),
                'new': ('มีเวอร์ชันใหม่ {new} · กดดูว่ามีอะไรใหม่', GOLD, BG),
                'install': ('กำลังดาวน์โหลด {new} แล้วจะเปิดใหม่เอง...', CARD, DIM),
                'failed': ('อัปเดตไม่ได้ · กดเพื่อเปิดหน้าดาวน์โหลด', RED, BG)}
PARTS = (('favours', 'Ritual Favours'), ('expedition', 'สมุด rune Expedition'), ('abyss', 'แท็บ Abyss ใน Stash'),
         ('ritual_tab', 'แท็บ Ritual ใน Stash'), ('essence', 'แท็บ Essence ใน Stash'), ('delirium', 'แท็บ Delirium ใน Stash'),
         ('expedition_tab', 'แท็บ Expedition ใน Stash'), ('fragment', 'แท็บ Fragment ใน Stash'),
         ('rune', 'แท็บ Rune ใน Stash'), ('tab', 'แท็บธรรมดาใน Stash'), ('bag', 'กระเป๋าทุกชิ้น (Inventory)'), ('hover', 'ชิ้นที่ชี้ใน Inventory'), ('exchange', 'Currency Exchange'),
         ('rumours', 'Island Rumours (ไอคอนเรือ)'))
# {overlay.LOOK key: (name, {value: what the user sees})}
LOOK = {'unit': ('หน่วยราคา', {'auto': 'อัตโนมัติ (ตามราคา)', 'divine': 'Divine', 'chaos': 'Chaos', 'exalted': 'Exalted'}),
        'stack': ('ของที่ซ้อนกัน', {'all': 'ราคารวมทั้งกอง', 'one': 'ราคาต่อชิ้น'}),
        'size': ('ขนาดตัวหนังสือ', {n: f'{n}%' for n in (80, 100, 120, 140, 160)}),
        'alpha': ('ความทึบ', {n: f'{n}%' for n in (100, 85, 70, 55)}),
        'key': ('ปุ่มเปิด/ปิด', {k: k for k in overlay.KEYS})}


class App:
    def __init__(self, root, unlock=lambda: None):
        self.root, self.unlock = root, unlock
        self.league = None              # slug in use
        self.names = {}                 # {league name: slug}
        self.busy, self.done, self.failed = False, None, False
        self.progress, self.due, self.tried = '', 0, -RETRY
        self.new, self.version = None, ''     # newer release, and what the version button is doing: see VERSION_TEXT
        self.whatsnew = None            # release notes to show once, after an update
        self.build()
        self.overlay = overlay.Overlay(root)
        saved = settings().get('look')
        overlay.LOOK.update({k: v for k, v in (saved if isinstance(saved, dict) else {}).items() if k in LOOK and v in LOOK[k][1]})
        self.overlay.restyle()
        self.overlay.parts = {k: v.get() for k, v in self.parts.items()}
        threading.Thread(target=update.clean, daemon=True).start()
        if update.UPDATED:      # also after an update from v1.1.0, which installs without showing the notes
            threading.Thread(target=self.read_notes, daemon=True).start()
        self.poll()

    def build(self):
        r = self.root
        r.title(NAME)
        r.iconbitmap(default=str(pathlib.Path(__file__).parent / 'icon.ico'))
        r.configure(bg=BG, padx=18, pady=16)
        r.resizable(False, False)
        style = ttk.Style(r)
        style.theme_use('clam')
        style.configure('TCombobox', fieldbackground=CARD, background=CARD, foreground=TEXT, arrowcolor=TEXT, bordercolor=DIM, padding=5)
        style.map('TCombobox', fieldbackground=[('readonly', CARD)], foreground=[('disabled', DIM), ('readonly', TEXT)],
                  selectbackground=[('readonly', CARD)], selectforeground=[('readonly', TEXT)])
        for k, v in (('background', CARD), ('foreground', TEXT), ('selectBackground', GOLD), ('selectForeground', BG)):
            r.option_add('*TCombobox*Listbox.' + k, v)

        card = tk.Frame(r, bg=CARD, padx=16, pady=12)
        card.pack(fill='x')
        self.head = self.text(card, 15, TEXT, True)
        self.sub = self.text(card, 10, DIM)
        self.switch = tk.Button(r, command=self.toggle, font=('Segoe UI', 12, 'bold'), relief='flat', bd=0, pady=9, cursor='hand2')
        self.switch.pack(fill='x', pady=(12, 6))
        self.text(r, 10, DIM, value='แสดงราคาที่')
        shown = settings().get('show', {})
        self.parts, self.example = {}, None
        table = tk.Frame(r, bg=BG)      # two columns: with one, the update button is below the edge of a small screen
        table.pack(fill='x')
        half = (len(PARTS) + 1) // 2
        for i, (k, name) in enumerate(PARTS):
            v = self.parts[k] = tk.BooleanVar(value=shown.get(k, True) is not False)
            row = tk.Frame(table, bg=BG)
            row.grid(row=i % half, column=i // half, sticky='ew', pady=1, padx=(18 * (i // half), 0))
            tk.Checkbutton(row, text=name, variable=v, command=self.pick_parts, font=('Segoe UI', 10), anchor='w', bg=BG, fg=TEXT,
                           selectcolor=CARD, activebackground=BG, activeforeground=TEXT, bd=0, cursor='hand2').pack(side='left')
            if not pathlib.Path(__file__).with_name(f'example-{k}.png').exists():
                continue
            tk.Button(row, text='ดูตัวอย่าง', command=lambda k=k: self.show_example(k), font=('Segoe UI', 9), relief='flat', bd=0, padx=8,
                      bg=CARD, fg=TEXT, activebackground=DIM, cursor='hand2').pack(side='right')
        pair = tk.Frame(r, bg=BG)
        pair.pack(fill='x', pady=8)
        for text, command, gap in (('ตั้งค่าป้ายราคา', self.show_look, (0, 6)), ('ค้นหา Tablet / Waystone', self.show_finder, 0)):
            tk.Button(pair, text=text, command=command, font=('Segoe UI', 10), relief='flat', bd=0, pady=6,
                      bg=CARD, fg=TEXT, activebackground=DIM, cursor='hand2').pack(side='left', expand=True, fill='x', padx=gap)

        self.text(r, 10, DIM, value='ลีก')
        self.box = ttk.Combobox(r, state='disabled', font=('Segoe UI', 10), width=38)
        self.box.pack(fill='x', pady=(2, 10))
        self.box.bind('<<ComboboxSelected>>', self.choose)
        self.price = self.text(r, 10, TEXT)
        two = tk.Frame(r, bg=BG)
        two.pack(fill='x', pady=(8, 14))
        self.again = tk.Button(two, text='อัปเดตราคาตอนนี้', command=self.start, font=('Segoe UI', 10), relief='flat', bd=0, pady=6,
                               bg=CARD, fg=TEXT, activebackground=DIM, disabledforeground=DIM, cursor='hand2')
        self.again.pack(side='left', expand=True, fill='x', padx=(0, 6))
        tk.Button(two, text='ราคาไม่ขึ้น? แจ้งปัญหา', command=self.ask_report, font=('Segoe UI', 10), relief='flat', bd=0, pady=6,
                  bg=CARD, fg=TEXT, activebackground=DIM, cursor='hand2').pack(side='left', expand=True, fill='x')
        self.text(r, 9, GREEN, value=SAFE)
        self.ver = tk.Button(r, command=self.click_version, font=('Segoe UI', 10), relief='flat', bd=0, pady=6,
                             disabledforeground=DIM, cursor='hand2')
        self.ver.pack(fill='x', pady=(12, 8))
        self.text(r, 8, DIM, value='ราคาจาก poe2scout.com และ poe.ninja · ไม่เกี่ยวข้องกับ Grinding Gear Games')

    @staticmethod
    def text(parent, size, colour, bold=False, value=''):
        w = tk.Label(parent, text=value, bg=parent['bg'], fg=colour, justify='left', anchor='w', wraplength=380,
                     font=('Segoe UI', size, 'bold' if bold else 'normal'))
        w.pack(fill='x', pady=1)
        return w

    def toggle(self):
        self.overlay.toggle()

    def pick_parts(self):
        self.overlay.parts = {k: v.get() for k, v in self.parts.items()}
        self.overlay.next = 0
        save_settings(show=self.overlay.parts)

    def show_look(self):
        """Unit, size, opacity and key of the labels; a change shows at once."""
        w = self.window('ตั้งค่าป้ายราคา')
        for k, (name, values) in LOOK.items():
            row = tk.Frame(w, bg=BG)
            row.pack(fill='x', pady=3)
            tk.Label(row, text=name, bg=BG, fg=TEXT, font=('Segoe UI', 10), width=14, anchor='w').pack(side='left')
            box = ttk.Combobox(row, state='readonly', values=list(values.values()), font=('Segoe UI', 10), width=20)
            box.set(values[overlay.LOOK[k]])
            box.pack(side='right')
            box.bind('<<ComboboxSelected>>', lambda _, k=k, box=box, values=list(values): self.set_look(k, values[box.current()], box))
        self.button(w, 'ปิด', w.destroy)

    def set_look(self, k, value, box):
        box.selection_clear()
        overlay.LOOK[k] = value
        self.overlay.restyle()
        save_settings(look=overlay.LOOK)

    def show_finder(self, kind=finder.WAY):
        """Pick mods, copy a text for the game's own stash search."""
        w = self.window('ค้นหา Tablet / Waystone ใน Stash')
        way = kind == finder.WAY
        top = tk.Frame(w, bg=BG)
        top.pack(fill='x', pady=(0, 8))
        names = [k if k == finder.WAY else k + ' Tablet' for k in finder.KINDS]
        what = ttk.Combobox(top, state='readonly', values=names, font=('Segoe UI', 10), width=20)
        what.set(names[finder.KINDS.index(kind)])
        what.pack(side='left')
        what.bind('<<ComboboxSelected>>', lambda _: self.show_finder(finder.KINDS[what.current()]))
        ways = ['ต้องมีครบทุกข้อที่ติ๊ก', 'มีข้อใดข้อหนึ่งก็พอ']
        every = ttk.Combobox(top, state='readonly', values=ways, font=('Segoe UI', 10), width=22)
        every.set(ways[0])
        every.pack(side='right')
        groups = {'must': [finder.TIER, finder.SIX] if way else [finder.NEW], 'want': finder.WAYSTONE if way else finder.TABLETS[kind] + finder.COMMON, 'avoid': finder.AVOID if way else ()}
        picked, rows = [], tk.Frame(w, bg=BG)
        rows.pack(fill='x')
        out = tk.StringVar(w)

        def update(*_):
            chosen = {g: [] for g in groups}
            for g, mod, on, least in picked:
                if on.get():
                    n = least.get().strip()
                    chosen[g].append(mod if g == 'avoid' else (mod, int(n) if n.isascii() and n.isdigit() else None))
            text = finder.search(kind, **chosen, every=every.current() == 0)
            out.set(text)
            put(size, text=f'{len(text)}/{finder.LONGEST} ตัวอักษร' + (' · ยาวเกินที่เกมรับ เอาบางข้อออก' if len(text) > finder.LONGEST else ''), fg=RED if len(text) > finder.LONGEST else DIM)
            put(copy, state='normal' if 0 < len(text) <= finder.LONGEST else 'disabled', text='ก๊อป')

        def add(column, title, group, mods):
            if not mods:
                return
            f = tk.Frame(column, bg=BG)
            f.pack(fill='x', pady=(0, 6))
            tk.Label(f, text=title, bg=BG, fg=GOLD, font=('Segoe UI', 10, 'bold'), anchor='w').pack(fill='x')
            for mod in mods:
                row, on, least = tk.Frame(f, bg=BG), tk.BooleanVar(w), tk.StringVar(w)
                row.pack(fill='x')
                picked.append((group, mod, on, least))
                tk.Checkbutton(row, text=mod[0], variable=on, command=update, font=('Segoe UI', 10), anchor='w', bg=BG, fg=TEXT,
                               selectcolor=CARD, activebackground=BG, activeforeground=TEXT, bd=0, cursor='hand2').pack(side='left')
                if len(mod) > 2:
                    tk.Entry(row, textvariable=least, width=4, font=('Segoe UI', 10), bg=CARD, fg=TEXT, insertbackground=TEXT, relief='flat', justify='center').pack(side='right')
                    tk.Label(row, text='ขั้นต่ำ' if mod[3] > 99 else f'ขั้นต่ำ ({mod[2]}-{mod[3]})', bg=BG, fg=DIM, font=('Segoe UI', 9)).pack(side='right', padx=(16, 4))
                    # a number typed is a mod wanted
                    least.trace_add('write', lambda *_, on=on, least=least: (on.set(bool(least.get().strip()) or on.get()), update()))
        left, right = (tk.Frame(rows, bg=BG) for _ in range(2))
        left.pack(side='left', anchor='n', padx=(0, 20))
        right.pack(side='left', anchor='n')
        add(left, 'เงื่อนไขหลัก', 'must', groups['must'])
        add(left, 'ค่าที่อยากได้' if way else f'mod ของ {kind}', 'want', finder.WAYSTONE if way else finder.TABLETS[kind])
        add(right, 'mod ที่มีได้ทุก Tablet', 'want', () if way else finder.COMMON)
        add(right, 'ไม่เอาใบที่มี', 'avoid', groups['avoid'])
        tk.Label(w, textvariable=out, bg=CARD, fg=TEXT, font=('Consolas', 10), justify='left', anchor='nw', wraplength=560, height=5, padx=10, pady=8).pack(fill='x', pady=(4, 2))
        size = tk.Label(w, bg=BG, fg=DIM, font=('Segoe UI', 9), anchor='w')
        size.pack(fill='x')

        def to_clipboard():
            self.root.clipboard_clear()
            self.root.clipboard_append(out.get())
            put(copy, text='ก๊อปแล้ว · วางในช่องค้นหาของ Stash')
        copy = tk.Button(w, command=to_clipboard, font=('Segoe UI', 11, 'bold'), relief='flat', bd=0, pady=6, bg=GOLD, fg=BG, disabledforeground=DIM, activebackground=DIM, cursor='hand2')
        copy.pack(fill='x', pady=(4, 0))
        tk.Label(w, text='ใช้ได้กับเกมภาษาอังกฤษ · ช่องขั้นต่ำเว้นว่างได้ = ค่าเท่าไหร่ก็ได้', bg=BG, fg=DIM, font=('Segoe UI', 9)).pack(pady=(6, 0))
        every.bind('<<ComboboxSelected>>', update)
        update()

    def show_example(self, part):
        """A picture of what the labels look like on that part, until the user closes it. One at a time."""
        w = self.window('ตัวอย่าง: ' + dict(PARTS)[part])
        row = tk.Frame(w, bg=BG)
        row.pack()
        w.pictures = []     # kept, or Tk shows nothing
        for ui, name in (('', 'เมาส์ + คีย์บอร์ด'), ('-pad', 'จอย')):
            f = pathlib.Path(__file__).parent / f'example-{part}{ui}.png'
            if f.exists():
                col = tk.Frame(row, bg=BG, padx=4)
                col.pack(side='left', anchor='n')
                tk.Label(col, text=name, bg=BG, fg=GOLD, font=('Segoe UI', 10, 'bold')).pack(pady=(0, 4))
                w.pictures.append(tk.PhotoImage(file=str(f)))
                tk.Label(col, image=w.pictures[-1], bg=BG).pack()
        tk.Label(w, text='ป้ายราคาจะขึ้นทับแบบนี้ ราคาในภาพเป็นตัวอย่าง', bg=BG, fg=DIM, font=('Segoe UI', 9)).pack(pady=(8, 4))
        self.button(w, 'ปิด', w.destroy)

    def window(self, title):
        """A dark window beside the control window; the one open before closes. One at a time."""
        if self.example and self.example.winfo_exists():
            self.example.destroy()
        w = self.example = tk.Toplevel(self.root, bg=BG, padx=12, pady=12)
        w.title(title)
        w.resizable(False, False)
        w.geometry(f'+{self.root.winfo_rootx() + self.root.winfo_width() + 8}+{self.root.winfo_rooty()}')
        return w

    @staticmethod
    def button(parent, text, command, colour=CARD):
        tk.Button(parent, text=text, command=command, font=('Segoe UI', 11, 'bold'), relief='flat', bd=0, pady=6,
                  bg=colour, fg=BG if colour == GOLD else TEXT, activebackground=DIM, cursor='hand2').pack(fill='x', pady=(4, 0))

    def show_notes(self, head, notes, install=False):
        """Release notes: before an update with a button to install it, or after one."""
        w = self.window(f'{NAME} · มีอะไรใหม่')
        card = tk.Frame(w, bg=CARD, padx=16, pady=12)
        card.pack(fill='x')
        tk.Label(card, text=head, bg=CARD, fg=GOLD, font=('Segoe UI', 14, 'bold'), anchor='w').pack(fill='x')
        body = tk.Frame(w, bg=BG, pady=8)
        body.pack(fill='x')
        for line in filter(None, (notes or 'ไม่มีรายละเอียด').splitlines()):
            bullet = line.startswith('- ')
            tk.Label(body, text='•  ' + line[2:] if bullet else line, bg=BG, fg=TEXT if bullet else GOLD, anchor='w', justify='left', wraplength=420,
                     font=('Segoe UI', 10, 'normal' if bullet else 'bold')).pack(fill='x', padx=(10 if bullet else 0, 0), pady=(0 if bullet else 8, 0))
        if install:
            self.button(w, 'อัปเดตเลย', lambda: (w.destroy(), self.start_install()), GOLD)
            self.button(w, 'ไว้ก่อน', w.destroy)
        else:
            self.button(w, 'ปิด', w.destroy)

    def ask_report(self):
        w = self.window(f'{NAME} · แจ้งปัญหา')
        self.text(w, 10, TEXT, value='1. ในเกม เปิดหน้าต่างที่ราคาไม่ขึ้นค้างไว้ เช่น Favours\n'
                                     '2. กลับมาที่นี่ (Alt+Tab) แล้วกดปุ่มด้านล่าง\n'
                                     '3. รอ 2 วินาที โฟลเดอร์ที่มีไฟล์ .zip จะเปิดขึ้นมา ส่งไฟล์นั้นให้คนที่ช่วยดูปัญหา')
        self.text(w, 9, GOLD, value='ในไฟล์มีภาพหน้าจอเกม อาจเห็นชื่อตัวละครและแชต กับข้อมูลโปรแกรม\nโปรแกรมไม่ส่งไฟล์ออกไปเอง')
        self.button(w, 'ถ่ายภาพเกมตอนนี้', lambda: (w.destroy(), self.start_report()), GOLD)
        self.button(w, 'ยกเลิก', w.destroy)

    def start_report(self):
        """Bring the game to the front without our window on it, so the overlay reads it once more and the picture holds only the game."""
        game = overlay.user32.FindWindowW(None, overlay.TITLE)
        if game:
            overlay.user32.SetForegroundWindow(overlay.wintypes.HWND(game))
        self.root.withdraw()
        self.root.after(2000, self.save_report, game)

    def save_report(self, game):
        f, image, o, metric = None, None, self.overlay, overlay.user32.GetSystemMetrics
        try:
            rect = overlay.game_rect()
            if rect:
                x, y, w, h = rect
                image = ImageGrab.grab((x, y, x + w, y + h), all_screens=True)
            f = report.save({'primary screen': (metric(0), metric(1)), 'all screens': (metric(78), metric(79)), 'game window found': bool(game),
                             'game minimized': bool(game and overlay.user32.IsIconic(overlay.wintypes.HWND(game))), 'game in front (x, y, w, h)': rect,
                             'on': o.on, 'status': o.status, 'labels': o.count, 'parts': o.parts, 'league': self.league,
                             'prices': o.reader and len(o.reader.items), 'prices are old': self.failed}, sys.stdout, image)
        except Exception as e:
            print('report failed:', e)
        self.root.deiconify()
        w = self.window(f'{NAME} · แจ้งปัญหา')
        if not f:
            self.text(w, 10, RED, value='สร้างไฟล์ไม่ได้ ถ่ายภาพหน้าจอเองแล้วส่งแทน')
        else:
            self.text(w, 10, GREEN, value='ได้ไฟล์แล้ว เปิดโฟลเดอร์ให้แล้ว ส่งไฟล์ที่เลือกไว้ให้คนที่ช่วยดูปัญหา')
            self.text(w, 10, TEXT, value=f'ไฟล์อยู่ที่\n{f}')
            if not image:
                self.text(w, 10, GOLD, value='ไม่มีภาพเกมในไฟล์: ไม่เจอหน้าต่างเกม หรือเกมถูกย่ออยู่\nตั้งเกมเป็น Windowed Fullscreen แล้วลองใหม่ ถ้ายังไม่ได้ส่งไฟล์นี้มาก่อน')
            self.button(w, 'เปิดโฟลเดอร์อีกครั้ง', lambda: show_file(f), GOLD)
        self.button(w, 'ปิด', w.destroy)
        if f:
            show_file(f)

    def click_version(self):
        if self.version == 'failed' or self.version == 'new' and not update.SINGLE:     # that page has the notes too
            webbrowser.open(update.PAGE)
        elif self.version == 'new':
            self.show_notes(f'มีเวอร์ชันใหม่ {self.new["tag"]}', self.new['notes'], install=True)
        else:
            self.check_version()

    def start_install(self):
        if self.version == 'new':
            self.version = 'install'
            threading.Thread(target=self.install, daemon=True).start()

    def check_version(self):
        self.version = 'check'
        threading.Thread(target=self.look, daemon=True).start()

    def look(self):
        try:
            self.new = update.check()
            self.version = 'new' if self.new else 'latest'
        except Exception as e:
            print('version check failed:', e)
            self.version = 'unknown'

    def read_notes(self):
        try:
            self.whatsnew = update.notes() or 'ไม่มีรายละเอียด'
        except Exception as e:
            print('release notes failed:', e)

    def install(self):
        try:
            update.install(self.new)
            self.version = 'restart'
        except Exception as e:
            print('update failed:', e)
            self.version = 'failed'

    def choose(self, _):
        slug = self.names[self.box.get()]
        self.box.selection_clear()
        if slug != self.league:
            self.league = slug
            self.overlay.reader = None      # never show prices of the other league
            save_settings(league=slug)
            self.start()

    def start(self):
        if not self.busy:
            self.busy, self.progress, self.tried = True, '', time.monotonic()
            threading.Thread(target=self.work, args=(self.league, self.overlay.reader and self.overlay.reader.h), daemon=True).start()

    def work(self, league, height):
        """Download in the background. tkinter is not thread-safe, so results wait in self.done for poll()."""
        names, reader, fresh = None, None, False
        try:
            if not self.names:
                names = prices.leagues()
        except Exception as e:
            print('league list failed:', e)
        league = league or pick(names)
        f = prices.price_file(league)
        before = f.stat().st_mtime_ns if f.exists() else 0
        try:
            items = prices.load(league=league, progress=lambda n, total: setattr(self, 'progress', f'{n}/{total}'))
            fresh = f.stat().st_mtime_ns != before      # load() falls back to the old file without an error
            reader = overlay.Reader(items, prices.by_name(league))
            if height:
                reader.resize(height)       # slow, so not in the window's thread
        except Exception as e:
            print('price download failed:', e)
        self.done = league, names, reader, fresh

    def poll(self):
        if self.done:
            (league, names, reader, fresh), self.done, self.busy = self.done, None, False
            self.league, self.failed = league, not fresh
            if names:
                self.names = names
                self.box['values'] = list(names)
                self.box.set(next((n for n, s in names.items() if s == league), ''))
            self.overlay.reader = reader or self.overlay.reader
            self.due = time.monotonic() + (REFRESH if fresh else RETRY)
        if not self.busy and time.monotonic() >= self.due:
            self.start()
            if self.version in ('', 'latest', 'unknown'):
                self.check_version()
        if self.version == 'restart':
            self.unlock()       # or the new program says it is already open
            update.restart()
            return self.root.destroy()
        self.show()
        if self.whatsnew:
            self.show_notes(f'อัปเดตเป็น v{update.VERSION} แล้ว', self.whatsnew)
            self.whatsnew = None
        self.root.after(200, self.poll)

    def show(self):
        o, rd = self.overlay, self.overlay.reader
        if rd or not o.on:
            head, sub, colour = STATUS[o.status]
        elif self.busy:
            head, sub, colour = 'กำลังโหลดราคา', f'รูปไอเทม {self.progress} (ครั้งแรกใช้เวลาสักครู่)' if self.progress else 'รอสักครู่', GOLD
        else:
            head, sub, colour = 'โหลดราคาไม่ได้', 'เช็กอินเทอร์เน็ต โปรแกรมจะลองใหม่เองใน 1 นาที', RED
        put(self.head, text=head, fg=colour)
        put(self.sub, text=sub.format(n=o.count, key=overlay.LOOK['key']))
        put(self.switch, text=('เปิดอยู่ · กดเพื่อปิด' if o.on else 'ปิดอยู่ · กดเพื่อเปิด') + f" ({overlay.LOOK['key']})",
            bg=GREEN if o.on else DIM, activebackground=GREEN if o.on else DIM, fg=BG)
        if rd:
            at = time.strftime('%d/%m %H:%M', time.localtime(prices.price_file(self.league).stat().st_mtime))
            old = self.failed and not self.busy
            put(self.price, text=f'1 Divine = {rd.divine:.1f} chaos · ' + (f'โหลดใหม่ไม่ได้ ใช้ราคาเก่า {at}' if old else f'ราคาเมื่อ {at}'), fg=RED if old else TEXT)
        else:
            put(self.price, text='ยังไม่มีราคา', fg=DIM)
        put(self.again, text='กำลังอัปเดต...' if self.busy else 'อัปเดตราคาตอนนี้',
            state='disabled' if self.busy or time.monotonic() - self.tried < RETRY else 'normal')
        text, bg, fg = VERSION_TEXT[self.version]
        put(self.ver, text=text.format(old=update.VERSION, new=self.new and self.new['tag']), bg=bg, activebackground=bg, fg=fg,
            state='disabled' if self.version in ('', 'check', 'install') else 'normal')
        put(self.box, state='readonly' if self.names and not self.busy else 'disabled')


def put(widget, **new):
    """Change only what differs: a widget redraws on every configure."""
    new = {k: v for k, v in new.items() if str(widget[k]) != str(v)}
    if new:
        widget.configure(**new)


def show_file(f):
    """Open its folder with the file selected."""
    subprocess.Popen(f'explorer /select,"{f}"')


def settings():
    try:
        s = json.loads((prices.DIR / 'settings.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return s if isinstance(s, dict) else {}


def save_settings(**new):
    prices.save(prices.DIR / 'settings.json', json.dumps({**settings(), **new}).encode())


def pick(names):
    """The league the user chose last time while it still runs, else the current softcore one."""
    saved = settings().get('league')
    known = list((names or {'': prices.LEAGUE}).values())
    # league list down: trust the saved one only if we have its prices, which also proves it is a real slug
    if saved in known or not names and isinstance(saved, str) and saved.isalnum() and prices.price_file(saved).exists():
        return saved
    return known[0]


def main():
    if sys.stdout is None:      # the .exe has no console
        sys.stdout = sys.stderr = report.Log()
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.CreateMutexW.restype, kernel32.CloseHandle.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
    lock = kernel32.CreateMutexW(None, False, NAME)
    running = ctypes.get_last_error() == 183    # ERROR_ALREADY_EXISTS
    root = tk.Tk()
    if running:
        root.withdraw()
        messagebox.showinfo(NAME, 'โปรแกรมเปิดอยู่แล้ว')
        sys.exit()
    try:
        App(root, lambda: kernel32.CloseHandle(lock))
    except OSError as e:
        root.withdraw()
        messagebox.showerror(NAME, f'เปิดไม่ได้: {e}')
        sys.exit(1)
    root.mainloop()


if __name__ == '__main__':
    main()
