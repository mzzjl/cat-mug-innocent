"""The Cat Clearly Did Not Knock Over That Mug.

Draws one square 1024x1024 PNG with a small pure-Python rasterizer
(no third-party libraries): an orange tabby sits beside a freshly
tipped coffee mug, one paw raised in a shrug, halo tilted, coffee
paw-prints trailing from the spill straight to the cat, eyes looking
anywhere but at the mug. Caption: I WAS FRAMED.

The scene is rendered at 2x and box-downsampled for anti-aliasing.
Everything is deterministic; the only output is /output/entry.png.
"""

import math
import os
import struct
import zlib

S = 2  # supersampling factor
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        else:
            buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def span(y, x0, x1, color, alpha=1.0):
    y = int(y)
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if alpha >= 1.0:
        row = bytes(color) * (x1 - x0 + 1)
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, color, alpha)


def rect(x, y, w, h, color, alpha=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, color, alpha)


def polygon(points, color, alpha=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if y1 == y2:
                continue
            if min(y1, y2) <= yy < max(y1, y2):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


# ---- palette -------------------------------------------------------------
WALL_TOP = (250, 226, 190)
WALL_BOT = (243, 196, 150)
TABLE = (166, 106, 66)
TABLE_DARK = (140, 86, 52)
FUR = (240, 148, 62)
FUR_DARK = (205, 108, 38)
CREAM = (255, 238, 214)
PINK = (244, 150, 150)
COFFEE = (92, 52, 30)
COFFEE_LIGHT = (128, 78, 44)
MUG = (64, 132, 164)
MUG_DARK = (44, 98, 126)
INK = (52, 36, 28)
GOLD = (250, 196, 64)
WHITE = (255, 255, 255)

# ---- background: warm wall, window light, table --------------------------
for yy in range(H):
    t = yy / H
    if yy < 700 * S:
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
    else:
        c = TABLE if yy > 712 * S else TABLE_DARK
    span(yy, 0, W - 1, c)
# window with daylight, upper right
rect(690, 70, 260, 330, (255, 246, 220))
rect(706, 86, 228, 298, (186, 220, 232))
ellipse(880, 150, 42, 42, (255, 224, 130))
polygon([(706, 384), (934, 384), (860, 300), (770, 330)], (160, 200, 170))
rect(812, 86, 14, 298, (255, 246, 220))
rect(706, 222, 228, 14, (255, 246, 220))
# picture frame, upper left: a very innocent fish
rect(70, 80, 210, 160, (120, 78, 48))
rect(86, 96, 178, 128, (250, 240, 222))
ellipse(165, 160, 52, 30, (120, 180, 205))
polygon([(212, 160), (248, 132), (248, 188)], (96, 156, 184))
ellipse(140, 150, 7, 7, INK)
# table grain
for gy in (760, 820, 890, 955):
    thick_line(0, gy, 1024, gy - 14, 3, TABLE_DARK, 0.35)

# ---- coffee spill + paw-print trail (the evidence) -----------------------
ellipse(700, 858, 235, 58, COFFEE)
ellipse(640, 842, 150, 40, COFFEE_LIGHT, 0.55)
ellipse(830, 880, 90, 26, COFFEE)
for sx, sy, sr in [(505, 820, 13), (905, 812, 10), (955, 862, 15),
                   (470, 880, 9), (880, 925, 11), (540, 925, 8)]:
    ellipse(sx, sy, sr, sr * 0.45, COFFEE)
# paw prints walking away from the spill toward the cat (drawn again
# in front of the cat below, once the body is down)
PAW_TRAIL = [(585, 905), (520, 928), (458, 908), (402, 930)]

# ---- the cat -------------------------------------------------------------
# tail curling around the right side, tip up in a question mark
arc(505, 760, 150, 95, -30, 190, 44, FUR)
arc(505, 760, 150, 95, -30, 190, 44, FUR_DARK, 0.0)
for ta in (10, 55, 100, 150):
    a = math.radians(ta)
    ellipse(505 + 150 * math.cos(a), 760 + 95 * math.sin(a), 15, 15, FUR_DARK, 0.8)
ellipse(648, 700, 24, 24, CREAM)  # tail tip
# body
ellipse(400, 665, 185, 205, FUR)
ellipse(400, 720, 118, 150, CREAM)  # belly
# haunches
ellipse(248, 790, 82, 95, FUR)
ellipse(552, 790, 82, 95, FUR)
# stripes on body sides
for sx, sy in [(238, 640), (232, 700), (562, 640), (568, 700)]:
    thick_line(sx - 26, sy, sx + 26, sy + 12, 13, FUR_DARK, 0.75)
# soft shadow under the cat
ellipse(400, 895, 240, 34, (90, 55, 35), 0.35)
# front legs: left planted, right raised in a shrug (dark under-stroke
# first so the limbs read against the same-colour body)
thick_line(330, 700, 322, 862, 66, FUR_DARK)
thick_line(330, 700, 322, 862, 54, FUR)
ellipse(322, 872, 46, 24, CREAM)  # planted paw
for tx in (300, 322, 344):
    thick_line(tx, 858, tx, 880, 4, FUR_DARK, 0.7)
thick_line(478, 690, 588, 560, 64, FUR_DARK)
thick_line(478, 690, 588, 560, 52, FUR)  # raised arm
ellipse(600, 548, 46, 42, FUR_DARK)
ellipse(600, 548, 44, 40, CREAM)  # raised paw, pads showing
ellipse(600, 556, 17, 14, PINK)
for dx, dy in [(-26, -22), (-9, -30), (9, -30), (26, -22)]:
    ellipse(600 + dx, 548 + dy, 8, 10, PINK)
# ears
polygon([(258, 330), (282, 178), (386, 268)], FUR)
polygon([(542, 330), (518, 178), (414, 268)], FUR)
polygon([(282, 302), (296, 216), (356, 268)], PINK)
polygon([(518, 302), (504, 216), (444, 268)], PINK)
# head
ellipse(400, 400, 178, 158, FUR)
ellipse(400, 468, 108, 82, CREAM)  # muzzle
# forehead stripes
for sx in (348, 400, 452):
    thick_line(sx, 258, sx, 308, 14, FUR_DARK, 0.8)
thick_line(300, 282, 326, 322, 12, FUR_DARK, 0.7)
thick_line(500, 282, 474, 322, 12, FUR_DARK, 0.7)
# tilted halo, slipping off one ear
arc(452, 196, 92, 26, 0, 360, 13, GOLD)
arc(452, 196, 92, 26, 200, 340, 13, (255, 226, 140))
# raised innocent brows
arc(318, 348, 46, 30, 200, 335, 9, FUR_DARK)
arc(482, 348, 46, 30, 205, 340, 9, FUR_DARK)
# huge eyes looking up and away from the mug (to the left)
for ex in (318, 482):
    ellipse(ex, 402, 47, 56, WHITE)
    ellipse(ex - 17, 382, 26, 34, (84, 150, 92))  # iris, glancing left-up
    ellipse(ex - 19, 382, 13, 22, INK)  # pupil
    ellipse(ex - 27, 366, 9, 11, WHITE)  # sparkle
    ellipse(ex - 8, 398, 5, 6, WHITE)
# nose + tiny "who, me?" mouth
polygon([(384, 452), (416, 452), (400, 470)], PINK)
arc(382, 472, 19, 15, 15, 165, 6, INK)
arc(418, 472, 19, 15, 15, 165, 6, INK)
ellipse(400, 496, 10, 13, (150, 70, 70))  # small open o
# whiskers, swept back
for wy, dy in [(448, -16), (468, 0), (488, 18)]:
    thick_line(300, wy, 168, wy + dy, 5, WHITE, 0.9)
    thick_line(500, wy, 632, wy + dy, 5, WHITE, 0.9)
# blush
ellipse(272, 478, 30, 16, PINK, 0.55)
ellipse(528, 478, 30, 16, PINK, 0.55)

# ---- the tipped mug ------------------------------------------------------
# body lying on its side, mouth facing left toward the spill
polygon([(712, 742), (872, 742), (856, 852), (728, 852)], MUG)
ellipse(712, 797, 30, 55, MUG_DARK)  # open mouth rim
ellipse(712, 797, 20, 43, COFFEE)  # coffee still inside the rim
ellipse(872, 797, 24, 55, MUG)
# handle flopped over the top of the fallen mug
arc(815, 738, 44, 30, 185, 355, 17, MUG_DARK)
# stripe + paw emblem on the mug
polygon([(748, 742), (786, 742), (780, 852), (742, 852)], (255, 238, 214))
ellipse(812, 800, 17, 13, WHITE, 0.9)
for dx, dy in [(-19, -15), (-6, -20), (7, -20), (19, -14)]:
    ellipse(812 + dx, 800 + dy, 6, 8, WHITE, 0.9)
# last drip falling from the rim
thick_line(688, 838, 664, 856, 9, COFFEE)
ellipse(660, 858, 8, 6, COFFEE)
# the damning paw-print trail, in front of everything
for px, py in PAW_TRAIL:
    ellipse(px, py, 16, 11, COFFEE, 0.9)
    for dx, dy in [(-17, -12), (-6, -18), (6, -18), (17, -11)]:
        ellipse(px + dx, py + dy, 5.5, 7, COFFEE, 0.9)

# ---- caption banner ------------------------------------------------------
rect(0, 946, 1024, 78, INK)
FONT = {
    'I': ["111", "010", "010", "010", "111"],
    'W': ["10001", "10001", "10001", "10101", "01010"],
    'A': ["01110", "10001", "11111", "10001", "10001"],
    'S': ["01111", "10000", "01110", "00001", "11110"],
    'F': ["11111", "10000", "11110", "10000", "10000"],
    'R': ["11110", "10001", "11110", "10100", "10010"],
    'M': ["10001", "11011", "10101", "10001", "10001"],
    'E': ["11111", "10000", "11110", "10000", "11111"],
    'D': ["11100", "10010", "10001", "10010", "11100"],
    '.': ["0", "0", "0", "0", "1"],
    ' ': ["00", "00", "00", "00", "00"],
}
text = "I WAS FRAMED."
scale = 10
width = sum((len(FONT[ch][0]) + 1) * scale for ch in text) - scale
x = (1024 - width) // 2
for ch in text:
    glyph = FONT[ch]
    for row_i, row in enumerate(glyph):
        for col_i, bit in enumerate(row):
            if bit == '1':
                rect(x + col_i * scale, 962 + row_i * scale,
                     scale - 1, scale - 1, (255, 240, 214))
    x += (len(glyph[0]) + 1) * scale

# ---- downsample + PNG encode ---------------------------------------------
out_w, out_h = W // S, H // S
raw = bytearray()
for y in range(out_h):
    raw.append(0)  # filter: none
    for x in range(out_w):
        r = g = b = 0
        for dy in range(S):
            base = ((y * S + dy) * W + x * S) * 3
            for dx in range(S):
                i = base + dx * 3
                r += buf[i]
                g += buf[i + 1]
                b += buf[i + 2]
        n = S * S
        raw += bytes((r // n, g // n, b // n))


def chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data
            + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))


png = (b'\x89PNG\r\n\x1a\n'
       + chunk(b'IHDR', struct.pack('>IIBBBBB', out_w, out_h, 8, 2, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
       + chunk(b'IEND', b''))
os.makedirs('/output', exist_ok=True)
with open('/output/entry.png', 'wb') as f:
    f.write(png)
print('wrote /output/entry.png', len(png), 'bytes')
