"""Problem report for the button in the control window: one .zip on this PC with facts and a picture of the game. Never sent anywhere by the program."""
import collections
import io
import os
import pathlib
import platform
import time
import zipfile

import prices
import update

DIR = prices.DIR / 'reports'


class Log(io.TextIOBase):
    """Stands in for the console, which the .exe has not: keeps the last messages. A message that repeats is kept once."""

    def __init__(self):
        self.lines, self.part = collections.deque(maxlen=60), ''

    def write(self, s):
        self.part += s
        if s.endswith('\n'):        # print() writes a message in pieces
            line, self.part = self.part.strip(), ''
            if line and not (self.lines and self.lines[-1][1] == line):
                self.lines.append((time.strftime('%H:%M:%S'), line))
        return len(s)

    def __str__(self):
        return '\n'.join(' '.join(i) for i in list(self.lines))


def save(facts, log='', image=None):
    """Path of the new .zip. facts: {name: value}"""
    text = '\n'.join(f'{k}: {v}' for k, v in {'version': update.VERSION, 'windows': platform.version(), **facts}.items()) + f'\n\n{log}\n'
    for home in {str(pathlib.Path.home()), os.environ.get('USERPROFILE', '')} - {''}:      # holds the Windows user name
        text = text.replace(home, '~').replace(home.replace('\\', '\\\\'), '~')
    DIR.mkdir(parents=True, exist_ok=True)
    f = DIR / time.strftime('PriceOverlay-report-%Y%m%d-%H%M%S.zip')
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('report.txt', text)
        if image:
            png = io.BytesIO()
            image.save(png, 'PNG')      # exact pixels: the picture can be read again by the tests
            z.writestr('game.png', png.getvalue())
    return f
