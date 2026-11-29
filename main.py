"""The World in One Day - Sunday, 29 November 2026.

A program that draws one newspaper front page summing up the world's
news of Sunday 29 November 2026 and writes it to /output/entry.png.

Python 3.13 standard library only. No network, no clock, no randomness:
two runs write byte-identical output. The PNG is encoded by hand
(zlib + struct) and all text is drawn with a bitmap font defined below,
so the picture is produced entirely by this file. It draws at twice the
output resolution and downsamples with a 2x2 box average, so the edges
of the bitmap font and icons come out smooth instead of blocky.
"""

import os
import struct
import zlib
from math import isqrt

W = 1024
H = 1024

PAPER = (246, 241, 227)
INK = (17, 17, 17)
RED = (185, 28, 28)
BLUE = (29, 78, 216)
WHITE = (255, 255, 255)
GREY = (90, 86, 76)
LIGHT = (232, 226, 208)
GOLD = (180, 130, 20)

# ---------------------------------------------------------------- font
# 5x7 bitmap font. Each glyph is 7 rows of 5 cells, '#' = on, '.' = off.
# Designed from scratch for this page: capitals, digits and punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def wrap_text(text, scale, max_width):
    """Greedy word wrap. Returns a list of lines that fit max_width."""
    lines = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if text_width(trial, scale) <= max_width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------- canvas
# Supersampling factor: the canvas is drawn at SS x the output size and
# downsampled with a box average, which smooths the blocky bitmap font
# edges without changing any text, fact or layout.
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

    def set(self, x, y, color):
        self._fill_px(x * SS, y * SS, SS, SS, color)

    def fill_rect(self, x, y, w, h, color):
        self._fill_px(x * SS, y * SS, w * SS, h * SS, color)

    def border(self, x, y, w, h, color, t):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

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

    def circle(self, cx, cy, r, color, filled=True):
        cx2, cy2, r2 = cx * SS, cy * SS, r * SS
        for dy in range(-r2, r2 + 1):
            dx = isqrt(max(0, r2 * r2 - dy * dy))
            if filled:
                self._fill_px(cx2 - dx, cy2 + dy, 2 * dx + 1, 1, color)
            else:
                self._set_px(cx2 - dx, cy2 + dy, color)
                self._set_px(cx2 + dx, cy2 + dy, color)

    def draw_char(self, x, y, ch, scale, color):
        glyph = FONT.get(ch)
        if glyph is None:
            return
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    self.fill_rect(x + col * scale, y + row * scale,
                                   scale, scale, color)

    def draw_text(self, x, y, text, scale, color):
        cx = x
        for ch in text:
            self.draw_char(cx, y, ch, scale, color)
            cx += 6 * scale
        return cx

    def draw_text_center(self, cx, y, text, scale, color):
        self.draw_text(cx - text_width(text, scale) // 2, y, text, scale, color)

    def draw_block(self, x, y, text, scale, color, max_width, leading=None):
        """Wrapped left-aligned block. Returns the y below the block."""
        lh = leading if leading is not None else 8 * scale + 2
        yy = y
        for line in wrap_text(text, scale, max_width):
            self.draw_text(x, yy, line, scale, color)
            yy += lh
        return yy


# ---------------------------------------------------------------- icons
def icon_ballot(c, x, y, s):
    # A ballot box with a tick.
    c.fill_rect(x, y + 6, 30, 4, INK)
    c.border(x, y + 10, 30, 20, INK, 2)
    c.line(x + 6, y + 24, x + 12, y + 30, RED, 3)
    c.line(x + 12, y + 30, x + 26, y + 12, RED, 3)


def icon_flag(c, x, y, s):
    # Three horizontal stripes: red, gold, red (Spain).
    c.fill_rect(x, y, 36, 10, RED)
    c.fill_rect(x, y + 10, 36, 12, GOLD)
    c.fill_rect(x, y + 22, 36, 10, RED)
    c.border(x, y, 36, 32, INK, 2)


def icon_ship(c, x, y, s):
    # A tanker: hull, deck, funnel, waves.
    c.fill_rect(x, y + 18, 36, 10, INK)
    c.fill_rect(x + 6, y + 8, 18, 10, BLUE)
    c.fill_rect(x + 24, y + 2, 6, 12, RED)
    c.line(x, y + 32, x + 8, y + 28, BLUE, 2)
    c.line(x + 8, y + 28, x + 16, y + 32, BLUE, 2)
    c.line(x + 16, y + 32, x + 24, y + 28, BLUE, 2)
    c.line(x + 24, y + 28, x + 36, y + 32, BLUE, 2)


def icon_school(c, x, y, s):
    # A schoolhouse: roof triangle and walls.
    c.line(x + 18, y, x + 36, y + 16, INK, 3)
    c.line(x + 18, y, x, y + 16, INK, 3)
    c.fill_rect(x + 4, y + 16, 28, 16, INK)
    c.fill_rect(x + 14, y + 22, 8, 10, PAPER)


def icon_drone(c, x, y, s):
    # A quadcopter seen from above.
    c.line(x + 4, y + 4, x + 32, y + 28, INK, 3)
    c.line(x + 32, y + 4, x + 4, y + 28, INK, 3)
    for cx, cy in ((4, 4), (32, 4), (4, 28), (32, 28)):
        c.circle(x + cx, y + cy, 5, INK)
    c.circle(x + 18, y + 16, 5, RED)


def icon_quake(c, x, y, s):
    # A seismograph zigzag.
    pts = [(0, 16), (8, 16), (12, 4), (16, 28), (20, 10), (24, 22),
           (28, 16), (36, 16)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        c.line(x + ax, y + ay, x + bx, y + by, RED, 3)


def icon_ball(c, x, y, s):
    # A tennis ball.
    c.circle(x + 18, y + 16, 15, GOLD)
    c.circle(x + 18, y + 16, 15, INK, filled=False)
    c.line(x + 6, y + 8, x + 12, y + 24, INK, 2)
    c.line(x + 30, y + 8, x + 24, y + 24, INK, 2)


ICONS = {
    "ballot": icon_ballot,
    "flag": icon_flag,
    "ship": icon_ship,
    "school": icon_school,
    "drone": icon_drone,
    "quake": icon_quake,
    "ball": icon_ball,
}


# ---------------------------------------------------------------- page
def story_cell(c, x, y, w, h, icon, title, body):
    c.border(x, y, w, h, INK, 2)
    c.fill_rect(x + 2, y + 2, w - 4, 4, RED)
    ix = x + w - 52
    iy = y + 12
    ICONS[icon](c, ix, iy, 1)
    title_w = w - 24 - 56
    yy = c.draw_block(x + 14, y + 12, title, 3, INK, title_w, leading=26)
    c.hline(x + 14, yy + 4, w - 28, GREY, 1)
    c.draw_block(x + 14, yy + 12, body, 3, INK, w - 28, leading=26)


def build_image():
    c = Canvas(W, H, PAPER)
    c.border(10, 10, W - 20, H - 20, INK, 4)
    c.border(18, 18, W - 36, H - 36, INK, 1)

    # Masthead.
    c.draw_text_center(W // 2, 34, "THE WORLD IN ONE DAY", 6, INK)
    c.hline(40, 92, W - 80, INK, 3)
    c.draw_text_center(W // 2, 100, "A FRONT PAGE OF THE DAY'S NEWS", 2, GREY)

    # Date bar: the date must be unmissable, even at 300 px across.
    c.fill_rect(28, 132, W - 56, 62, RED)
    c.draw_text_center(W // 2, 150, "SUNDAY, 29 NOVEMBER 2026", 5, WHITE)

    # Lead story: Taiwan.
    lx, ly, lw, lh = 28, 208, W - 56, 196
    c.border(lx, ly, lw, lh, INK, 3)
    c.fill_rect(lx + 3, ly + 3, lw - 6, 6, BLUE)
    c.draw_text_center(W // 2, ly + 20, "TAIWAN VOTES", 8, INK)
    c.draw_text_center(W // 2, ly + 84, "NUCLEAR BACK", 8, RED)
    c.draw_text_center(W // 2, ly + 150, "KMT WINS 11 OF 22 LOCAL RACES", 3, INK)
    c.draw_text_center(W // 2, ly + 174, "REFERENDUM YES 62 PCT - 7,434,677 TO 4,557,768", 2, INK)

    # Grid of five more stories plus one sport line.
    gx, gy = 28, 420
    cw, ch, gap = 472, 176, 24
    cells = [
        ("flag", "SPAIN VOTES TODAY",
         "SNAP ELECTION. 38.7M VOTERS. 350 SEATS. 176 FOR A MAJORITY."),
        ("ship", "HORMUZ TANKERS HIT",
         "TWO TANKERS HIT MINES NEAR KHASAB AND CAUGHT FIRE."),
        ("school", "SCHOOL BLAST IN KUNAR",
         "10 KILLED, 110 HURT IN ASADABAD. MOSTLY CHILDREN."),
        ("drone", "TWO ITALIANS KILLED",
         "KILLED BY DRONE DEBRIS IN KUWAIT. TWO MORE HURT."),
        ("quake", "QUAKE RATTLES L.A.",
         "M5.0 QUAKE OFF MANHATTAN BEACH. NO MAJOR DAMAGE."),
        ("ball", "SPAIN INTO DAVIS CUP FINAL",
         "SPAIN BEAT BRITAIN 2-0 IN BOLOGNA. ALCARAZ WON."),
    ]
    for i, (icon, title, body) in enumerate(cells):
        row, col = divmod(i, 2)
        story_cell(c, gx + col * (cw + gap), gy + row * (ch + 14),
                   cw, ch, icon, title, body)

    # Footer.
    c.hline(40, 980, W - 80, INK, 2)
    c.draw_text_center(W // 2, 986, "SIX STORIES - FIVE REGIONS - ONE DAY", 2, GREY)
    return c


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


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    data = encode_png(build_image())
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
