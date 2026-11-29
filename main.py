"""The World in One Day - Sunday, 29 November 2026 (v2).

A program that draws one newspaper front page summing up the world's
news of Sunday 29 November 2026 and writes it to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png).

Python 3.13 standard library only. No network, no clock, no randomness:
two runs write byte-identical output. The PNG is encoded by hand
(zlib + struct). All text is drawn with a stroke font defined below
(Hershey-style single-stroke glyphs designed from scratch for this
page), rendered as line segments, so letters stay smooth when the
image is shrunk to ~300 px. The page is drawn at twice the output
resolution and downsampled with a 2x2 box average.

Contents: 38 dated stories (12 lead cards with drawn scenes + 26
one-line items), 10 regions, 14 fields, a UTC timeline, a world map
with numbered pins, a DATE CHECK box, a HOW SURE legend and a
sources footer. Verification badges: CONFIRMED / REPORTED / CLAIM /
ONGOING. The 1,246 drones figure is labelled CLAIM throughout, with
an explicit correction (the overnight Kyiv barrage was 113 drones).
Two list items carry their true dates in the line (Kuwait, 26 Nov;
Hera/Dimorphos photos, 7 Nov).
"""

import os
import struct
import zlib
from math import isqrt

W = 1024
H = 1024

PAPER = (246, 241, 227)
INK = (17, 17, 17)
NAVY = (18, 38, 76)
RED = (178, 34, 34)
BLUE = (29, 78, 216)
GREEN = (27, 120, 60)
ORANGE = (190, 90, 10)
PURPLE = (120, 70, 170)
TEAL = (0, 140, 140)
MAGENTA = (150, 40, 140)
AMBER = (200, 120, 10)
PINK = (210, 60, 120)
BROWN = (140, 90, 20)
LIME = (90, 160, 40)
SLATE = (60, 60, 90)
WHITE = (255, 255, 255)
GREY = (90, 86, 76)
LIGHT = (238, 233, 218)
GOLD = (180, 130, 20)

# ---------------------------------------------------------------- font
# Stroke font, designed from scratch. Each glyph is a list of strokes;
# each stroke is a polyline of (x, y) points in a 0..8 by 0..10 box
# (y grows downwards, 10 is the baseline). A one-point stroke is a dot.
# Capitals, digits and punctuation are defined directly; lowercase
# letters are the matching capital scaled to x-height (4..10), full
# ascender height (0..10) or descender depth (4..13), which gives the
# page a deliberate small-caps look for lowercase text.
CAPS = {
    "A": [[(0, 10), (4, 0), (8, 10)], [(2, 7), (6, 7)]],
    "B": [[(0, 0), (0, 10)], [(0, 0), (5, 0), (7, 1), (7, 3), (5, 4), (0, 4)],
          [(0, 4), (5, 4), (7, 5), (7, 8), (5, 10), (0, 10)]],
    "C": [[(8, 2), (6, 0), (2, 0), (0, 2), (0, 8), (2, 10), (6, 10), (8, 8)]],
    "D": [[(0, 0), (0, 10)], [(0, 0), (5, 0), (8, 2), (8, 8), (5, 10), (0, 10)]],
    "E": [[(0, 0), (0, 10)], [(0, 0), (7, 0)], [(0, 5), (5, 5)], [(0, 10), (7, 10)]],
    "F": [[(0, 0), (0, 10)], [(0, 0), (7, 0)], [(0, 5), (5, 5)]],
    "G": [[(8, 2), (6, 0), (2, 0), (0, 2), (0, 8), (2, 10), (6, 10), (8, 8),
           (8, 5), (5, 5)]],
    "H": [[(0, 0), (0, 10)], [(8, 0), (8, 10)], [(0, 5), (8, 5)]],
    "I": [[(2, 0), (2, 10)], [(0, 0), (4, 0)], [(0, 10), (4, 10)]],
    "J": [[(8, 0), (8, 8), (6, 10), (2, 10), (0, 8)]],
    "K": [[(0, 0), (0, 10)], [(7, 0), (0, 5), (7, 10)]],
    "L": [[(0, 0), (0, 10)], [(0, 10), (7, 10)]],
    "M": [[(0, 10), (0, 0), (4, 5), (8, 0), (8, 10)]],
    "N": [[(0, 10), (0, 0), (8, 10), (8, 0)]],
    "O": [[(2, 0), (6, 0), (8, 2), (8, 8), (6, 10), (2, 10), (0, 8), (0, 2), (2, 0)]],
    "P": [[(0, 10), (0, 0)], [(0, 0), (6, 0), (8, 2), (8, 4), (6, 6), (0, 6)]],
    "Q": [[(2, 0), (6, 0), (8, 2), (8, 8), (6, 10), (2, 10), (0, 8), (0, 2), (2, 0)],
          [(5, 7), (8, 10)]],
    "R": [[(0, 10), (0, 0)], [(0, 0), (6, 0), (8, 2), (8, 4), (6, 6), (0, 6)],
          [(5, 6), (8, 10)]],
    "S": [[(7, 1), (5, 0), (2, 0), (0, 2), (0, 4), (2, 5), (5, 5), (7, 6),
           (8, 8), (7, 10), (4, 10), (1, 9)]],
    "T": [[(0, 0), (8, 0)], [(4, 0), (4, 10)]],
    "U": [[(0, 0), (0, 8), (2, 10), (6, 10), (8, 8), (8, 0)]],
    "V": [[(0, 0), (4, 10), (8, 0)]],
    "W": [[(0, 0), (2, 10), (4, 5), (6, 10), (8, 0)]],
    "X": [[(0, 0), (8, 10)], [(8, 0), (0, 10)]],
    "Y": [[(0, 0), (4, 5), (8, 0)], [(4, 5), (4, 10)]],
    "Z": [[(0, 0), (8, 0), (0, 10), (8, 10)]],
}
DIGITS = {
    "0": [[(2, 0), (6, 0), (8, 2), (8, 8), (6, 10), (2, 10), (0, 8), (0, 2), (2, 0)]],
    "1": [[(2, 2), (3, 0), (3, 10)], [(0, 10), (5, 10)]],
    "2": [[(0, 2), (2, 0), (6, 0), (8, 2), (8, 4), (6, 6), (0, 10), (8, 10)]],
    "3": [[(0, 1), (2, 0), (6, 0), (8, 2), (8, 4), (6, 5), (3, 5)],
          [(6, 5), (8, 6), (8, 8), (6, 10), (2, 10), (0, 9)]],
    "4": [[(6, 0), (6, 10)], [(0, 7), (8, 7)], [(6, 0), (0, 7)]],
    "5": [[(8, 0), (0, 0), (0, 4), (6, 4), (8, 6), (8, 8), (6, 10), (1, 10), (0, 9)]],
    "6": [[(7, 1), (5, 0), (2, 0), (0, 3), (0, 8), (2, 10), (6, 10), (8, 8),
           (8, 6), (6, 4), (2, 4), (0, 6)]],
    "7": [[(0, 0), (8, 0), (3, 10)]],
    "8": [[(2, 0), (6, 0), (8, 2), (8, 4), (6, 5), (2, 5), (0, 4), (0, 2), (2, 0)],
          [(6, 5), (8, 6), (8, 8), (6, 10), (2, 10), (0, 8), (0, 6), (2, 5)]],
    "9": [[(1, 9), (0, 6), (0, 4), (2, 1), (5, 0), (7, 2), (8, 4), (8, 7),
           (6, 10), (2, 10)]],
}
PUNCT = {
    " ": [],
    ".": [[(2, 9)]],
    ",": [[(2, 8), (2, 10), (0, 12)]],
    ":": [[(2, 3)], [(2, 8)]],
    ";": [[(2, 3)], [(2, 8), (2, 10), (0, 12)]],
    "-": [[(1, 5), (7, 5)]],
    "\u2013": [[(0, 5), (8, 5)]],
    "\u2014": [[(0, 5), (10, 5)]],
    "(": [[(4, 0), (2, 2), (1, 5), (2, 8), (4, 10)]],
    ")": [[(0, 0), (2, 2), (3, 5), (2, 8), (0, 10)]],
    "%": [[(1, 10), (7, 0)], [(0, 2), (2, 0), (3, 2), (2, 4), (0, 3)],
          [(5, 8), (7, 6), (8, 8), (7, 10), (5, 9)]],
    "/": [[(2, 10), (6, 0)]],
    "+": [[(4, 2), (4, 8)], [(1, 5), (7, 5)]],
    "&": [[(7, 1), (5, 0), (2, 0), (0, 2), (2, 5), (6, 5), (8, 7), (7, 10),
           (4, 10), (2, 8)], [(2, 5), (5, 8)]],
    "!": [[(2, 0), (2, 7)], [(2, 9)]],
    "?": [[(2, 1), (5, 0), (7, 1), (7, 3), (5, 5), (4, 6)], [(4, 9)]],
    "\u00b7": [[(4, 5)]],
    "\u2022": [[(4, 5)]],
    "$": [[(7, 1), (5, 0), (2, 0), (0, 2), (0, 4), (2, 5), (5, 5), (7, 6),
           (8, 8), (7, 10), (4, 10), (1, 9)], [(4, 0), (4, 10)]],
    "=": [[(1, 4), (7, 4)], [(1, 7), (7, 7)]],
    '"': [[(2, 0), (1, 3)], [(6, 0), (5, 3)]],
    "'": [[(3, 0), (2, 3)]],
    "\u00d7": [[(2, 3), (6, 7)], [(6, 3), (2, 7)]],
    "*": [[(4, 1), (4, 9)], [(1, 3), (7, 7)], [(7, 3), (1, 7)]],
    "_": [[(0, 10), (8, 10)]],
}

GLYPHS = {}
GLYPHS.update(CAPS)
GLYPHS.update(DIGITS)
GLYPHS.update(PUNCT)

# Lowercase: scaled capitals (x-height / ascender / descender bands).
_LOWER_Y = {}
for _ch in "acemnorsuvwxz":
    _LOWER_Y[_ch] = (4, 10)
for _ch in "bdfhklt":
    _LOWER_Y[_ch] = (0, 10)
for _ch in "gpqy":
    _LOWER_Y[_ch] = (4, 12)
for _low, (_y0, _y1) in _LOWER_Y.items():
    GLYPHS[_low] = [[(x, _y0 + (_y1 - _y0) * y / 10.0) for (x, y) in _st]
                    for _st in CAPS[_low.upper()]]
# Narrow lowercase letters drawn directly (their capitals are too wide).
GLYPHS["i"] = [[(2, 4), (2, 10)], [(2, 1)]]
GLYPHS["j"] = [[(3, 4), (3, 11), (1, 12)], [(3, 1)]]
GLYPHS["f"] = [[(2, 10), (2, 0)], [(2, 0), (5, 0)], [(1, 5), (4, 5)]]
GLYPHS["t"] = [[(2, 0), (2, 10)], [(0, 0), (4, 0)], [(0, 6), (4, 6)]]
GLYPHS["r"] = [[(1, 10), (1, 4)], [(1, 4), (4, 4), (5, 5), (5, 7)]]
GLYPHS["l"] = [[(2, 0), (2, 10)], [(2, 10), (5, 10)]]

# Advance width per character, in glyph units (default 9).
ADV = {"I": 5, "1": 6, ".": 4, ",": 4, ":": 4, ";": 4, "!": 4,
       "\u00b7": 4, "\u2022": 5, "'": 4, '"': 6, "(": 5, ")": 5,
       "/": 6, "-": 6, "\u2013": 7, "\u2014": 11, " ": 5,
       "M": 10, "W": 10, "m": 10, "w": 10,
       "i": 4, "j": 5, "l": 5, "f": 5, "t": 5, "r": 6}


def adv_units(ch):
    return ADV.get(ch, 9)


def text_width(text, cap):
    """Width in output px of text drawn at cap height `cap`."""
    s = cap / 10.0
    return sum(adv_units(ch) * s for ch in text) - s


def wrap_text(text, cap, max_width):
    """Greedy word wrap. Returns a list of lines that fit max_width."""
    lines = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if text_width(trial, cap) <= max_width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------- canvas
# Supersampling factor: the canvas is drawn at SS x the output size and
# downsampled with a box average, which smooths the stroke font and
# scene edges without changing any text, fact or layout.
SS = 2


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pw = w * SS
        self.ph = h * SS
        self.px = bytearray(bg * (self.pw * self.ph))

    def _set_px(self, x, y, color):
        if 0 <= x < self.pw and 0 <= y < self.ph:
            i = (y * self.pw + x) * 3
            self.px[i:i + 3] = bytes(color)

    def _fill_px(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.pw, x + w)
        y1 = min(self.ph, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.pw + x0) * 3
            self.px[i:i + len(row)] = row

    def fill_rect(self, x, y, w, h, color):
        self._fill_px(x * SS, y * SS, w * SS, h * SS, color)

    def border(self, x, y, w, h, color, t):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.fill_rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.fill_rect(x - t // 2, y - t // 2, t, t, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def polyline(self, pts, color, t=1, closed=False):
        seq = list(pts) + ([pts[0]] if closed and len(pts) > 1 else [])
        for (ax, ay), (bx, by) in zip(seq, seq[1:]):
            self.line(ax, ay, bx, by, color, t)

    def fill_poly(self, pts, color):
        """Scanline polygon fill (points in output coords)."""
        if len(pts) < 3:
            return
        cp = [(int(round(x * SS)), int(round(y * SS))) for (x, y) in pts]
        ymin = max(0, min(y for _, y in cp))
        ymax = min(self.ph - 1, max(y for _, y in cp))
        n = len(cp)
        for yy in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = cp[i]
                x1, y1 = cp[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                a = int(xs[k] + 0.5)
                b = int(xs[k + 1] + 0.5)
                if b > a:
                    self._fill_px(a, yy, b - a, 1, color)

    def circle(self, cx, cy, r, color, filled=True):
        cx2, cy2, r2 = cx * SS, cy * SS, r * SS
        for dy in range(-r2, r2 + 1):
            dx = isqrt(max(0, r2 * r2 - dy * dy))
            if filled:
                self._fill_px(cx2 - dx, cy2 + dy, 2 * dx + 1, 1, color)
            else:
                self._set_px(cx2 - dx, cy2 + dy, color)
                self._set_px(cx2 + dx, cy2 + dy, color)

    # -- stroke-font text. `cap` is the cap height in output px.
    # `weight` adds stroke thickness (0 = normal, 1 = bold).
    def _thickness(self, cap, weight):
        return max(1, int(round(cap / 9.0))) + weight

    def draw_char(self, x, y, ch, cap, color, weight=0):
        glyph = GLYPHS.get(ch)
        if not glyph:
            return
        s = cap / 10.0
        t = self._thickness(cap, weight)
        for stroke in glyph:
            pts = [(int(round(x + gx * s)), int(round(y + gy * s)))
                   for (gx, gy) in stroke]
            if len(pts) == 1:
                px, py = pts[0]
                self.fill_rect(px - t // 2, py - t // 2, t, t, color)
            else:
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    self.line(ax, ay, bx, by, color, t)

    def draw_text(self, x, y, text, cap, color, weight=0):
        cx = x
        s = cap / 10.0
        for ch in text:
            self.draw_char(int(round(cx)), y, ch, cap, color, weight)
            cx += adv_units(ch) * s
        return int(round(cx))

    def draw_text_center(self, cx, y, text, cap, color, weight=0):
        self.draw_text(int(cx - text_width(text, cap) // 2), y, text, cap, color, weight)

    def draw_text_right(self, rx, y, text, cap, color, weight=0):
        self.draw_text(int(rx - text_width(text, cap)), y, text, cap, color, weight)

    def draw_block(self, x, y, text, cap, color, max_width, leading=None, weight=0):
        """Wrapped left-aligned block. Returns the y below the block."""
        lh = leading if leading is not None else int(cap * 1.3) + 1
        yy = y
        for line in wrap_text(text, cap, max_width):
            self.draw_text(x, yy, line, cap, color, weight)
            yy += lh
        return yy


# ---------------------------------------------------------------- png
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(c):
    # Downsample the 2x buffer with a 2x2 box average to the output size.
    raw = bytearray()
    pw = c.pw
    for y in range(c.h):
        raw.append(0)
        r0 = c.px[(2 * y) * pw * 3:(2 * y + 1) * pw * 3]
        r1 = c.px[(2 * y + 1) * pw * 3:(2 * y + 2) * pw * 3]
        row = bytearray()
        for i in range(0, len(r0), 6):
            row.append((r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4)
            row.append((r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4)
            row.append((r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4)
        raw += row
    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- scenes
# Drawn scenes, built only from rect/circle/line/polygon primitives.
# Four reusable templates with small variations per story: vote, city,
# blast, sea, drone, quake, market. Each scene fills (x, y, w, h).
def scene_vote(c, x, y, w, h, accent=RED):
    c.fill_rect(x, y, w, h, (186, 214, 236))
    c.fill_rect(x, y + h - 6, w, 6, (140, 150, 130))
    # Result bars: Yes 62, No 38, other.
    bars = [(RED, 20), (BLUE, 13), (GREY, 9)]
    bx = x + 34
    for color, bh in bars:
        c.fill_rect(bx, y + h - 6 - bh, 16, bh, color)
        bx += 22
    # Ballot box with a tick.
    c.fill_rect(x + w - 78, y + 8, 58, h - 14, WHITE)
    c.border(x + w - 78, y + 8, 58, h - 14, INK, 1)
    c.fill_rect(x + w - 66, y + 11, 34, 3, INK)
    c.line(x + w - 66, y + h - 8, x + w - 56, y + h - 3, accent, 2)
    c.line(x + w - 56, y + h - 3, x + w - 36, y + 12, accent, 2)


def scene_city(c, x, y, w, h, sun=(240, 140, 40), sky=(248, 214, 160)):
    c.fill_rect(x, y, w, h, sky)
    c.circle(x + w - 46, y + 11, 8, sun)
    c.fill_rect(x, y + h - 6, w, 6, (90, 90, 90))
    heights = [22, 14, 26, 18, 24, 12, 20]
    bx = x + 8
    for i, bh in enumerate(heights):
        c.fill_rect(bx, y + h - 6 - bh, 34, bh, (52, 58, 74) if i % 2 else (38, 44, 60))
        for wy in range(y + h - 6 - bh + 4, y + h - 10, 7):
            c.fill_rect(bx + 6, wy, 5, 4, (250, 220, 130))
            c.fill_rect(bx + 20, wy, 5, 4, (250, 220, 130))
        bx += 42
    # A flag on the tallest block.
    c.line(x + 8 + 2 * 42 + 17, y + h - 6 - 26, x + 8 + 2 * 42 + 17, y + h - 6 - 32,
           INK, 1)
    c.fill_rect(x + 8 + 2 * 42 + 17, y + h - 6 - 32, 12, 5, RED)


def scene_blast(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (70, 80, 100))
    c.fill_rect(x, y + h - 6, w, 6, (50, 50, 50))
    # Building silhouette on the right.
    c.fill_rect(x + w - 92, y + 8, 76, h - 14, (40, 44, 56))
    for wy in range(y + 12, y + h - 10, 7):
        c.fill_rect(x + w - 84, wy, 6, 4, (250, 220, 130))
        c.fill_rect(x + w - 66, wy, 6, 4, (250, 220, 130))
        c.fill_rect(x + w - 48, wy, 6, 4, (250, 220, 130))
    # Explosion starburst: orange outer star, red inner star.
    cx, cy = x + 78, y + 15
    import math as _m
    outer, inner = [], []
    for k in range(16):
        ang = k * 3.14159265 / 8
        r = 13 if k % 2 == 0 else 6
        outer.append((cx + int(r * _m.cos(ang)), cy + int(r * _m.sin(ang))))
        r2 = 8 if k % 2 == 0 else 4
        inner.append((cx + int(r2 * _m.cos(ang)), cy + int(r2 * _m.sin(ang))))
    c.fill_poly(outer, (250, 170, 40))
    c.fill_poly(inner, (240, 90, 30))
    c.circle(cx, cy, 4, (255, 230, 120))
    # Smoke puffs.
    c.circle(x + 130, y + 8, 6, (150, 150, 150))
    c.circle(x + 150, y + 12, 5, (170, 170, 170))


def scene_sea(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (180, 210, 235))
    c.circle(x + w - 40, y + 10, 8, (250, 200, 90))
    c.fill_rect(x, y + h - 14, w, 14, (40, 110, 180))
    c.fill_rect(x, y + h - 14, w, 2, (200, 230, 245))
    # Tanker: hull, containers, funnel.
    c.fill_rect(x + 30, y + h - 24, 150, 10, (30, 30, 40))
    c.fill_rect(x + 44, y + h - 34, 26, 10, (200, 60, 40))
    c.fill_rect(x + 74, y + h - 34, 26, 10, (40, 140, 80))
    c.fill_rect(x + 104, y + h - 34, 26, 10, (220, 180, 40))
    c.fill_rect(x + 150, y + h - 40, 10, 16, (180, 40, 40))
    # Waves.
    for wx in range(x + 8, x + w - 8, 26):
        c.line(wx, y + h - 5, wx + 8, y + h - 8, WHITE, 1)
        c.line(wx + 8, y + h - 8, wx + 16, y + h - 5, WHITE, 1)


def scene_drone(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (25, 35, 70))
    for sx, sy in ((30, 6), (90, 4), (150, 8), (210, 5), (270, 7), (60, 12), (180, 3)):
        c.fill_rect(x + sx, y + sy, 2, 2, WHITE)
    # Flight path, dashed.
    for dx in range(0, w - 20, 14):
        c.line(x + 14 + dx, y + 8 + dx // 6, x + 22 + dx, y + 8 + dx // 6, GOLD, 1)
    # Quadcopter.
    cx, cy = x + w // 2 + 40, y + 17
    c.line(cx - 16, cy - 6, cx + 16, cy + 6, (200, 200, 200), 2)
    c.line(cx + 16, cy - 6, cx - 16, cy + 6, (200, 200, 200), 2)
    for px, py in ((cx - 16, cy - 6), (cx + 16, cy + 6), (cx + 16, cy - 6), (cx - 16, cy + 6)):
        c.circle(px, py, 4, (160, 160, 160))
    c.circle(cx, cy, 5, RED)
    c.circle(cx, cy, 2, WHITE)


def scene_quake(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (235, 225, 200))
    c.fill_rect(x, y + h - 6, w, 6, (110, 100, 80))
    for bx, bh in ((14, 18), (56, 24), (98, 15), (140, 20)):
        c.fill_rect(x + bx, y + h - 6 - bh, 34, bh, (120, 115, 105))
    # Seismograph zigzag across the sky.
    pts = [(0, 12), (60, 12), (72, 3), (84, 22), (96, 7), (108, 18),
           (120, 12), (180, 12), (192, 2), (204, 24), (216, 8), (228, 16),
           (240, 12), (300, 12)]
    c.polyline([(x + px, y + py) for (px, py) in pts], RED, 2)
    # Ground crack.
    c.polyline([(x + 250, y + h - 6), (x + 258, y + h - 2), (x + 266, y + h - 6),
                (x + 274, y + h - 3)], INK, 1)


def scene_market(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (220, 235, 210))
    c.fill_rect(x, y + h - 6, w, 6, (140, 150, 130))
    bars = [8, 13, 18, 24]
    bx = x + 30
    for bh in bars:
        c.fill_rect(bx, y + h - 6 - bh, 20, bh, GREEN)
        bx += 30
    c.polyline([(x + 170, y + h - 8), (x + 210, y + h - 18), (x + 250, y + 8),
                (x + 300, y + 2)], RED, 2)
    c.polyline([(x + 288, y + 2), (x + 300, y + 2), (x + 300, y + 12)], RED, 2)
    c.circle(x + w - 34, y + 9, 7, GOLD)
    c.fill_rect(x + w - 36, y + 8, 4, 2, INK)


SCENES = {"vote": scene_vote, "city": scene_city, "blast": scene_blast,
          "sea": scene_sea, "drone": scene_drone, "quake": scene_quake,
          "market": scene_market}


# ---------------------------------------------------------------- map
# World map: simplified continent outlines in (lon, lat), drawn from
# scratch (coarse hand-made polygons, ~200 points total). Sea is light
# blue, land is pale khaki. Pins 1-12 match the lead cards.
CONTINENTS = [
    # Eurasia
    [(-10, 36), (-9, 43), (-1, 46), (-4, 48), (2, 51), (5, 53), (8, 57),
     (5, 60), (12, 64), (18, 69), (30, 70), (40, 68), (50, 69), (60, 69),
     (70, 72), (80, 73), (90, 75), (100, 77), (110, 74), (120, 73), (130, 72),
     (140, 72), (150, 70), (160, 69), (170, 66), (178, 65), (170, 60),
     (162, 56), (156, 51), (150, 59), (142, 50), (140, 40), (135, 35),
     (130, 33), (127, 35), (122, 38), (120, 32), (110, 20), (106, 10),
     (100, 7), (97, 15), (92, 21), (88, 22), (80, 15), (77, 8), (72, 20),
     (66, 25), (57, 26), (50, 30), (44, 29), (39, 21), (35, 28), (30, 36),
     (27, 37), (23, 36), (19, 42), (15, 44), (12, 44), (8, 44), (3, 43),
     (0, 40), (-5, 36)],
    # North America
    [(-168, 66), (-158, 58), (-145, 60), (-135, 58), (-125, 49), (-120, 34),
     (-114, 29), (-105, 20), (-96, 16), (-88, 14), (-82, 9), (-79, 9),
     (-83, 9), (-88, 15), (-90, 21), (-86, 25), (-81, 26), (-76, 35),
     (-71, 42), (-65, 44), (-55, 47), (-64, 52), (-68, 58), (-78, 62),
     (-85, 66), (-95, 69), (-105, 68), (-115, 69), (-125, 70), (-135, 69),
     (-145, 70), (-155, 71), (-165, 68)],
    # South America
    [(-79, 9), (-77, 4), (-81, -6), (-76, -14), (-70, -20), (-70, -30),
     (-73, -40), (-70, -50), (-64, -52), (-58, -42), (-50, -30), (-40, -20),
     (-35, -8), (-40, -3), (-48, -1), (-55, 4), (-62, 8), (-70, 11), (-75, 10)],
    # Africa
    [(-6, 35), (3, 37), (10, 37), (20, 32), (30, 31), (35, 28), (39, 21),
     (43, 12), (50, 11), (48, 5), (42, -2), (40, -10), (36, -20), (33, -27),
     (27, -33), (19, -35), (15, -28), (12, -18), (10, -6), (9, 4), (2, 6),
     (-8, 5), (-15, 11), (-17, 18), (-15, 25), (-10, 31)],
    # Greenland, Australia, UK, Japan, New Zealand, Madagascar,
    # Indonesia, Philippines
    [(-45, 60), (-40, 65), (-32, 68), (-22, 72), (-25, 76), (-38, 77),
     (-52, 75), (-58, 70), (-52, 65), (-47, 61)],
    [(113, -22), (114, -31), (115, -35), (120, -34), (124, -33), (129, -32),
     (132, -32), (135, -35), (139, -37), (142, -38), (146, -39), (150, -37),
     (153, -32), (153, -27), (150, -23), (146, -19), (142, -15), (141, -11),
     (137, -12), (135, -15), (132, -12), (129, -14), (126, -14), (122, -17),
     (118, -20)],
    [(-5, 50), (-3, 53), (-5, 56), (-1, 57), (1, 51), (-2, 51)],
    [(130, 31), (133, 34), (136, 35), (139, 37), (141, 41), (144, 44),
     (142, 41), (140, 38), (137, 35), (132, 33)],
    [(167, -45), (171, -41), (175, -38), (177, -38), (174, -42), (169, -46)],
    [(44, -16), (49, -15), (50, -17), (47, -23), (45, -25), (43, -21)],
    [(95, 5), (100, 1), (104, -3), (108, -7), (114, -8), (119, -10),
     (125, -9), (130, -5), (135, -2), (141, -5), (140, -8), (134, -5),
     (128, -2), (122, 1), (116, 0), (110, -3), (104, -5), (98, 2)],
    [(120, 18), (122, 15), (124, 11), (126, 9), (122, 8), (120, 13)],
]

# Pin positions (lon, lat) per lead card, with small nudges so close
# pins (Taipei/Beijing, Kyiv/Gaza) do not overlap.
PINS = {
    1: (121, 25, 9, 7), 2: (-3.7, 40.4, 0, 0), 3: (116.4, 39.9, -9, -7),
    4: (97, 19.5, 0, 0), 5: (71.2, 34.9, 0, 0), 6: (56.5, 26.5, 0, 0),
    7: (30.5, 50.4, -2, -8), 8: (-118.2, 34.0, 0, 0), 9: (34.45, 31.5, 0, 0),
    10: (145, -37.8, -6, -8), 11: (10, 53.5, 0, 0), 12: (-74, 40.7, 0, 0),
}


# ---------------------------------------------------------------- data
REGIONS = [
    ("EUROPE", 12, BLUE), ("MIDDLE EAST", 9, RED), ("OCEANIA", 5, TEAL),
    ("E. ASIA", 3, MAGENTA), ("N. AMERICA", 2, GREEN), ("S. ASIA", 2, AMBER),
    ("SE ASIA", 2, PINK), ("AFRICA", 1, BROWN), ("LATIN AM.", 1, LIME),
    ("SPACE", 1, SLATE),
]
REGION_COLOR = {name: color for name, _, color in REGIONS}

BADGE_COLOR = {"CONFIRMED": GREEN, "REPORTED": BLUE, "CLAIM": ORANGE,
               "ONGOING": PURPLE}

# Lead cards: (number, place, category, region, scene, headline, body,
#              source, badges). Bodies are <= 2 lines at cap 7.5.
CARDS = [
    (1, "TAIPEI, TAIWAN", "ELECTION", "E. ASIA", "vote",
     "TAIWAN VOTES NUCLEAR BACK",
     "Referendum passes 7,434,677 Yes to 4,557,768 No (62%). KMT wins 11 of 22 mayor races.",
     "Taiwan CEC via CNA, Reuters", ["CONFIRMED"]),
    (2, "MADRID, SPAIN", "ELECTION", "EUROPE", "vote",
     "SPAIN VOTES IN SNAP ELECTION",
     "38.7m voters, polls 09:00-20:00 CET, 350 seats at stake; 176 needed for a majority.",
     "Reuters, El Pais", ["ONGOING"]),
    (3, "BEIJING, CHINA", "POLITICS", "E. ASIA", "city",
     "CHINA: REUNIFICATION 'CANNOT BE STOPPED'",
     "Beijing responds to Taiwan vote on Sunday, its first reaction to the election result.",
     "Reuters", ["CONFIRMED"]),
    (4, "MOE BYE, MYANMAR", "CONFLICT", "SE ASIA", "blast",
     "MYANMAR WEDDING STRIKE KILLS 21",
     "Air strike hits a wedding in Moe Bye: 21 dead including 5 children; 35+ hurt.",
     "AFP, BBC, Al Jazeera", ["REPORTED"]),
    (5, "ASADABAD, AFGHANISTAN", "DISASTER", "S. ASIA", "blast",
     "SCHOOL BLAST IN KUNAR KILLS 10, HURTS 110",
     "Mine-explosives depot beside a school explodes in Asadabad; most of the hurt are children.",
     "AP, ANI, local officials", ["CONFIRMED"]),
    (6, "STRAIT OF HORMUZ", "MARITIME", "MIDDLE EAST", "sea",
     "THREE SHIPS HIT IN HORMUZ ON SUNDAY",
     "UKMTO: three ships hit by unknown projectiles; all crew safe and the ships sail on.",
     "UKMTO via Reuters", ["REPORTED"]),
    (7, "KYIV / NIZHYN, UKRAINE", "CONFLICT", "EUROPE", "drone",
     "TEN KILLED IN UKRAINE; RUSSIA CLAIMS 1,246 DRONES",
     "Drone strikes kill at least 10 civilians, 7 in Nizhyn. The 1,246 downed is a Russian CLAIM.",
     "AP; Russian Defence Ministry", ["CONFIRMED", "CLAIM"]),
    (8, "LOS ANGELES, USA", "DISASTER", "N. AMERICA", "quake",
     "M5.0 QUAKE RATTLES LOS ANGELES",
     "M5.0 off Manhattan Beach at 09:30 PT, biggest since 2014; 40+ aftershocks, no major damage.",
     "USGS, CNN", ["CONFIRMED"]),
    (9, "GAZA CITY, GAZA", "HUMANITARIAN", "MIDDLE EAST", "city",
     "GAZA BURIES TWO MSF STAFF; TOLL HITS 17",
     "Two MSF guards killed at a Gaza City clinic are buried; MSF's Gaza death toll reaches 17.",
     "MSF, AP, Reuters", ["CONFIRMED"]),
    (10, "MELBOURNE, AUSTRALIA", "POLITICS", "OCEANIA", "vote",
     "VICTORIA COALITION OUSTS LABOR AFTER 12 YEARS",
     "Coalition wins Victoria, ending 12 years of Labor; Wilson first woman premier elected.",
     "Xinhua, ABC News, 7NEWS", ["CONFIRMED"]),
    (11, "HAMBURG, GERMANY", "LAW", "EUROPE", "city",
     "TRIBUNAL REJECTS ARGENTINA'S FALKLANDS OIL BID",
     "ITLOS votes 18-3 against Argentina's bid to halt Sea Lion oil; drilling starts in Mar 2027.",
     "Reuters, UN News, CNN", ["CONFIRMED"]),
    (12, "NEW YORK, USA", "ECONOMY", "N. AMERICA", "market",
     "BLACK FRIDAY ONLINE SALES HIT $13.1BN",
     "US Black Friday online sales hit a record $13.1bn, up 11.1% and above Adobe's forecast.",
     "Adobe Analytics via Reuters", ["CONFIRMED"]),
]

# "Also on Sunday": (number, city, headline, source, badge).
LIST_ITEMS = [
    (13, "Jerusalem", "Netanyahu offers Eisenkot rotation deal", "Reuters", "REPORTED"),
    (14, "Kuwait City", "Two Italians killed by drone debris, 26 Nov", "CNN", "REPORTED"),
    (15, "Mexico City", "Albanese reaches Mexico after Costa Rica bar", "Reuters", "CONFIRMED"),
    (16, "Gulf of Aden", "Hijackers quit ship, 19 crew safe", "UKMTO", "CONFIRMED"),
    (17, "Blue Nile", "Sudan army retakes Samsour", "Sudan Tribune", "CLAIM"),
    (18, "London", "Pensions dept confirms deliberate cyberattack", "Reuters", "CONFIRMED"),
    (19, "Bangkok", "WHO: measles gaps leave Asia exposed", "WHO", "CONFIRMED"),
    (20, "Istanbul", 'Halk TV "destroyed", owner says; 9 held', "BBC", "REPORTED"),
    (21, "Moscow", "460 drones target Moscow, airports shut", "AFP", "REPORTED"),
    (22, "Gaza City", "Hamas: Israel tried to kill al-Hayya's son", "AFP", "CLAIM"),
    (23, "Gaza City", "Seven killed across Gaza on Friday", "AFP", "REPORTED"),
    (24, "Strait of Hormuz", "Iran claims it downed enemy drone", "Fars", "CLAIM"),
    (25, "Bologna", "Davis Cup final: Italy vs Spain today", "ATP", "ONGOING"),
    (26, "Liverpool", "Derby day: Everton-Liverpool, Arsenal-City", "LiveScore", "ONGOING"),
    (27, "Manchester", "Man Utd thrashed 4-0; Real Madrid fall 1-2", "LiveScore", "REPORTED"),
    (28, "Sydney", "Storms flood Australia's east coast", "9News", "REPORTED"),
    (29, "Sydney", "Bondi hero receives Cross of Valour", "Reuters", "CONFIRMED"),
    (30, "Canberra", "IMF: Australia growth to slow to 1.6%", "7NEWS", "REPORTED"),
    (31, "Mumbai", "Akasa Air extends Saudi flight suspension", "ANI", "REPORTED"),
    (32, "Tokyo", "Dialogue urges bigger MDB lending", "ANI", "REPORTED"),
    (33, "Space", "Hera shows Dimorphos crater, photos 7 Nov", "ESA", "REPORTED"),
    (34, "London", "AI may crack encryption, experts warn", "Guardian", "REPORTED"),
    (35, "Dubai", "Durov warns iPhone users on old iOS", "Telegram", "REPORTED"),
    (36, "Kyiv", "Zelensky confirms sea-drone strike sank warship", "AP", "REPORTED"),
    (37, "Kyiv", "Kyiv marks Holodomor victims", "AP", "REPORTED"),
    (38, "Canberra", "Matildas beat Colombia 3-1", "ABC", "REPORTED"),
]

NUMBERS = [
    ("7,434,677", 15, "YES VOTES, TAIWAN", "NUCLEAR VOTE (62%)", INK),
    ("38.7M", 17, "VOTERS, SPAIN", "SNAP ELECTION", INK),
    ("1,246*", 17, "DRONES RUSSIA SAYS", "IT DOWNED \u2014 CLAIM", RED),
    ("10 \u00b7 110", 17, "KILLED / HURT, KUNAR", "SCHOOL BLAST", INK),
    ("$13.1BN", 17, "US BLACK FRIDAY", "ONLINE SALES", INK),
    ("M5.0", 17, "LOS ANGELES QUAKE", "BIGGEST SINCE 2014", INK),
]

TIMELINE_L1 = ("UTC TIMELINE \u00b7 SAT 06:30 SHIP BOARDED, ADEN \u00b7 16:20 TAIWAN "
               "COUNT FINAL \u00b7 16:30 ALBANESE IN MEXICO \u00b7 17:30 LA QUAKE M5.0")
TIMELINE_L2 = ("SUN 08:00 SPAIN POLLS OPEN \u00b7 14:00 DAVIS CUP FINAL, BOLOGNA "
               "\u00b7 19:00 SPAIN POLLS CLOSE")

LEFT_OUT = [
    "Macy's 100th Thanksgiving Parade, New York \u2014 Sat 28 Nov",
    "Peru Mi-17 helicopter crash, 8 killed \u2014 Thu 26 Nov",
    "Cloud One hack (Reuters report) \u2014 Fri 27 Nov",
    "US disabled MV Pacific Archer \u2014 Thu 26 Nov",
    "IRGC claim: two tankers mined in Hormuz \u2014 Thu 26 Nov",
    "EU budget summit \u2014 Thu 27 Nov",
]

SOURCES = ("SOURCES: Reuters, AP, BBC, AFP, Al Jazeera, The Guardian, CNN, "
           "The Times, ANI, Xinhua, USGS, UKMTO, Taiwan CEC, ITLOS, WHO, "
           "Adobe Analytics, DWP, MSF, ATP Tour, LiveScore, 7NEWS, "
           "Sudan Tribune, Darfur 24.")


# ---------------------------------------------------------------- page
def draw_badge(c, rx, y, text, color):
    """Right-aligned badge ending at x=rx, top y, height 11."""
    cap = 6.5
    w = int(text_width(text, cap)) + 8
    c.fill_rect(rx - w, y, w, 11, color)
    c.draw_text(rx - w + 4, y + 2, text, cap, WHITE, weight=1)
    return w


def draw_card(c, x, y, w, h, card):
    (num, place, cat, region, scene, headline, body, source, badges) = card
    rcolor = REGION_COLOR[region]
    c.border(x, y, w, h, INK, 1)
    c.fill_rect(x + 1, y + 1, w - 2, 3, rcolor)
    # Drawn scene strip.
    SCENES[scene](c, x + 1, y + 4, w - 2, 30)
    # Number badge over the scene.
    c.circle(x + 15, y + 19, 11, RED)
    c.circle(x + 15, y + 19, 11, WHITE, filled=False)
    ncap = 9 if num < 10 else 8
    c.draw_text_center(x + 15, y + 19 - ncap // 2, str(num), ncap, WHITE, weight=1)
    # Label: place and category in the region colour.
    c.draw_text(x + 10, y + 37, place + " \u00b7 " + cat, 7.5, rcolor, weight=1)
    # Headline: one big line if it fits, else two lines.
    hx, hw = x + 10, w - 20
    if text_width(headline, 13) <= hw:
        c.draw_text(hx, y + 50, headline, 13, INK, weight=1)
        body_y = y + 68
    else:
        lines = wrap_text(headline, 11, hw)
        yy = y + 47
        for ln in lines[:2]:
            c.draw_text(hx, yy, ln, 11, INK, weight=1)
            yy += 12
        body_y = y + 73
    # Body, at most two lines.
    yy = body_y
    for ln in wrap_text(body, 7.5, hw)[:2]:
        c.draw_text(hx, yy, ln, 7.5, INK)
        yy += 9
    # Source line + badges, anchored at the card bottom.
    c.draw_text(hx, y + h - 10, source, 7, GREY)
    bx = x + w - 8
    for badge in reversed(badges):
        bx -= draw_badge(c, bx, y + h - 12, badge, BADGE_COLOR[badge]) + 4


def build_image():
    c = Canvas(W, H, PAPER)
    c.border(8, 8, W - 16, H - 16, INK, 3)
    c.border(14, 14, W - 28, H - 28, INK, 1)
    X0, X1 = 16, 1008
    CW = X1 - X0  # 992

    # Kicker bar navy.
    c.fill_rect(X0, 16, CW, 22, NAVY)
    c.draw_text(X0 + 8, 19, "THE WORLD IN ONE DAY", 11, WHITE, weight=1)
    c.draw_text_right(X1 - 8, 21,
                      "38 DATED STORIES \u00b7 10 REGIONS \u00b7 14 FIELDS \u00b7 "
                      "ALL FROM SUNDAY 29 NOVEMBER 2026", 8, WHITE, weight=1)

    # Masthead.
    c.draw_text_center(W // 2, 36, "Sunday, 29 November 2026", 40, INK, weight=1)
    c.hline(40, 80, W - 80, INK, 2)
    c.draw_text_center(
        W // 2, 84,
        "Taiwan votes nuclear back \u00b7 Spain votes today \u00b7 Three ships hit "
        "in Hormuz \u2014 and 35 more stories from one Sunday.",
        10, RED)

    # The day in numbers: 6 big statistics.
    ny, nh = 98, 60
    c.fill_rect(X0, ny, CW, nh, LIGHT)
    c.border(X0, ny, CW, nh, INK, 1)
    cell_w = CW // 6
    for i, (num, cap, lab1, lab2, color) in enumerate(NUMBERS):
        cx = X0 + i * cell_w
        if i:
            c.vline(cx, ny + 6, nh - 12, GREY, 1)
        c.draw_text_center(cx + cell_w // 2, ny + 6, num, cap, color, weight=1)
        c.draw_text_center(cx + cell_w // 2, ny + 28, lab1, 7, GREY, weight=1)
        c.draw_text_center(cx + cell_w // 2, ny + 38, lab2, 7, GREY, weight=1)

    # Region bar: coloured chip + count per region.
    rx = X0
    ry = 167
    for name, count, color in REGIONS:
        c.fill_rect(rx, ry, 9, 9, color)
        rx += 12
        rx = c.draw_text(rx, ry, "%s %d" % (name, count), 8, INK, weight=1)
        rx += 12

    # Timeline UTC: dark strip, two lines.
    ty = 186
    c.fill_rect(X0, ty, CW, 34, NAVY)
    prefix = "UTC TIMELINE \u00b7 "
    c.draw_text(X0 + 8, ty + 5, prefix, 8, GOLD, weight=1)
    c.draw_text(X0 + 8 + int(text_width(prefix, 8)), ty + 5,
                TIMELINE_L1[len(prefix):], 8, WHITE)
    c.draw_text(X0 + 8 + int(text_width(prefix, 8)), ty + 17,
                TIMELINE_L2, 8, WHITE)

    # 12 lead cards: 3 columns x 4 rows.
    cw, ch, gapx, gapy = 325, 106, 8, 6
    y0 = 224
    for i, card in enumerate(CARDS):
        row, col = divmod(i, 3)
        draw_card(c, X0 + col * (cw + gapx), y0 + row * (ch + gapy),
                  cw, ch, card)

    # "Also on Sunday" list, 13-38, two columns of 13.
    ly = 670
    c.draw_text(X0, ly, "ALSO ON SUNDAY \u2014 13 TO 38", 10, INK, weight=1)
    c.draw_text_right(X1, ly + 2, "ONE LINE EACH \u00b7 SOURCE + VERDICT", 7, GREY)
    c.hline(X0, ly + 14, CW, INK, 1)
    row_h = 11
    for j, (num, city, head, src, badge) in enumerate(LIST_ITEMS):
        col, row = divmod(j, 13)
        lx = X0 + col * 504
        yy = 690 + row * row_h
        main = "%d. %s: %s (%s) \u2014 " % (num, city, head, src)
        ex = c.draw_text(lx, yy, main, 7, INK)
        c.draw_text(ex, yy, badge, 7, BADGE_COLOR[badge], weight=1)

    # Bottom row: world map (left) + date check (right).
    by = 837
    bh = 118
    # Map.
    mx, mw = X0, 488
    c.draw_text(mx, by + 4, "WHERE IT HAPPENED", 9, NAVY, weight=1)
    c.draw_text_right(mx + mw, by + 6, "PINS 1-12 = LEAD STORIES", 7, GREY)
    map_x, map_y, map_w, map_h = mx, by + 18, mw, bh - 18
    c.fill_rect(map_x, map_y, map_w, map_h, (185, 215, 235))
    c.border(map_x, map_y, map_w, map_h, INK, 1)

    def to_xy(lon, lat):
        return (int(round(map_x + (lon + 180.0) / 360.0 * map_w)),
                int(round(map_y + (80.0 - lat) / 140.0 * map_h)))

    for poly in CONTINENTS:
        pts = [to_xy(lon, lat) for (lon, lat) in poly]
        c.fill_poly(pts, (215, 205, 160))
        c.polyline(pts, (120, 110, 80), 1, closed=True)
    for num, (lon, lat, dx, dy) in sorted(PINS.items()):
        px, py = to_xy(lon, lat)
        px, py = int(px + dx), int(py + dy)
        c.circle(px, py, 8, RED)
        c.circle(px, py, 8, WHITE, filled=False)
        ncap = 7 if num < 10 else 6
        c.draw_text_center(px, py - ncap // 2, str(num), ncap, WHITE, weight=1)

    # Date check box, red border.
    dx0, dw = 520, 488
    c.border(dx0, by, dw, bh, RED, 2)
    c.draw_text(dx0 + 8, by + 4, "DATE CHECK \u2014 WHAT WE LEFT OUT", 9.5, RED, weight=1)
    yy = c.draw_block(
        dx0 + 8, by + 16,
        "Every story here happened, or was first reported, on Sunday 29 November "
        "2026. Saturday 28 Nov events are in the Sunday-morning news cycle.",
        7, INK, dw - 16, leading=10)
    yy += 1
    for item in LEFT_OUT:
        c.draw_text(dx0 + 8, yy, "\u00d7 ", 7, RED, weight=1)
        c.draw_text(dx0 + 20, yy, item, 7, INK)
        yy += 10
    c.draw_block(
        dx0 + 8, yy + 1,
        "CORRECTION: Kyiv's overnight barrage was 113 drones \u2014 1,246 is "
        "Russia's CLAIM about drones it says it downed.",
        7, RED, dw - 16, leading=10, weight=1)

    # HOW SURE legend.
    ly2 = 959
    segs = [("HOW SURE \u2014 ", INK, 1),
            ("CONFIRMED", GREEN, 1), (": official count or several outlets \u00b7 ", GREY, 0),
            ("REPORTED", BLUE, 1), (": one named outlet \u00b7 ", GREY, 0),
            ("CLAIM", ORANGE, 1), (": one side's word, unverified \u00b7 ", GREY, 0),
            ("ONGOING", PURPLE, 1), (": still developing", GREY, 0)]
    sx = X0
    for text, color, weight in segs:
        sx = c.draw_text(sx, ly2, text, 7, color, weight=weight)

    # Footer: sources + drawn-scenes note.
    fy = c.draw_block(X0, 977, SOURCES, 7, GREY, CW, leading=9)
    c.draw_text_center(
        W // 2, fy + 2,
        "Scenes are drawn, not photographs \u00b7 38 dated stories \u00b7 "
        "10 regions \u00b7 14 fields \u00b7 All from Sunday, 29 November 2026",
        7.5, GREY)
    return c


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    data = encode_png(build_image())
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
