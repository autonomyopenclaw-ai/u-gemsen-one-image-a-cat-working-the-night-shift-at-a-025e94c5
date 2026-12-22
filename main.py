#!/usr/bin/env python3
"""
Entry for the make.fun bounty
"One Image: A Cat Working the Night Shift at a Convenience Store"
(u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5).

Pure-Python (stdlib only) 1024x1024 picture: a tired tabby cat on the
3 a.m. shift as a convenience-store cashier, wearing a tiny uniform vest
with a name tag, one paw on the barcode scanner, shelves of snacks
behind it, a till on the counter and a wall clock reading 3:00.
Writes the picture as a PNG to /output/entry.png (or $MAKEFUN_OUTPUT_DIR).
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024

# ---------------------------------------------------------------- PNG output

def write_png(path, width, height, pixels):
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    ihdr = (struct.pack('>I', len(ihdr_data)) + b'IHDR' + ihdr_data +
            struct.pack('>I', zlib.crc32(b'IHDR' + ihdr_data) & 0xffffffff))
    row_bytes = width * 3
    filtered = bytearray()
    for y in range(height):
        filtered.append(0)
        start = y * row_bytes
        filtered.extend(pixels[start:start + row_bytes])
    compressed = zlib.compress(bytes(filtered), level=9)
    idat = (struct.pack('>I', len(compressed)) + b'IDAT' + compressed +
            struct.pack('>I', zlib.crc32(b'IDAT' + compressed) & 0xffffffff))
    iend = struct.pack('>I', 0) + b'IEND' + struct.pack('>I', zlib.crc32(b'IEND') & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(sig + ihdr + idat + iend)


# ---------------------------------------------------------------- drawing helpers

def px(buf, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def set_px(buf, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def fill_rect(buf, x, y, w, h, color):
    x0, x1 = max(0, x), min(W, x + w)
    y0, y1 = max(0, y), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    r, g, b = color
    for yy in range(y0, y1):
        base = yy * W * 3
        for xx in range(x0, x1):
            i = base + xx * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b


def fill_circle(buf, cx, cy, radius, color):
    if radius <= 0:
        return
    r, g, b = color
    lo, hi = max(0, cx - radius), min(W, cx + radius + 1)
    for yy in range(max(0, cy - radius), min(H, cy + radius + 1)):
        dy = yy - cy
        dx_max = int(math.sqrt(max(0, radius * radius - dy * dy)))
        for xx in range(max(0, cx - dx_max), min(W, cx + dx_max + 1)):
            i = (yy * W + xx) * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b


def fill_ellipse(buf, cx, cy, rx, ry, color):
    if rx <= 0 or ry <= 0:
        return
    r, g, b = color
    for yy in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = yy - cy
        if dy * dy > ry * ry:
            continue
        f = 1.0 - (dy * dy) / float(ry * ry)
        dx_max = int(math.sqrt(max(0.0, rx * rx * f)))
        for xx in range(max(0, cx - dx_max), min(W, cx + dx_max + 1)):
            i = (yy * W + xx) * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b


def thick_line(buf, x0, y0, x1, y1, thickness, color):
    dx, dy = x1 - x0, y1 - y0
    length = max(1.0, math.hypot(dx, dy))
    steps = max(1, int(length) * 2)
    r, g, b = color
    for s in range(steps + 1):
        t = s / float(steps)
        x = int(round(x0 + dx * t))
        y = int(round(y0 + dy * t))
        fill_circle(buf, x, y, max(1, thickness // 2), color)
    # endpoints
    for (xx, yy) in ((x0, y0), (x1, y1)):
        fill_circle(buf, xx, yy, max(1, thickness // 2), color)


def rounded_rect(buf, x, y, w, h, radius, color):
    for cx, cy, rr in ((x + radius, y, radius), (x + w - radius - 1, y, radius),
                        (x + radius, y + h - radius - 1, radius),
                        (x + w - radius - 1, y + h - radius - 1, radius)):
        fill_circle(buf, cx, cy, rr, color)
    fill_rect(buf, x + radius, y, w - 2 * radius, h, color)
    fill_rect(buf, x, y + radius, radius, h - 2 * radius, color)
    fill_rect(buf, x + w - radius, y + radius, radius, h - 2 * radius, color)


# 5x7 font for the few glyphs the scene needs.
FONT = {
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    ':': ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
}


def draw_text(buf, x, y, text, scale, color):
    cursor = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph:
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == '1':
                        fill_rect(buf, cursor + gx * scale, y + gy * scale,
                                  scale, scale, color)
            cursor += 6 * scale
        else:
            cursor += 5 * scale


# ---------------------------------------------------------------- palette

WALL_TOP = (20, 28, 50)
WALL_BOTTOM = (30, 42, 66)
FLOOR_C = (44, 34, 58)
COUNTER_TOP = (198, 205, 218)
COUNTER_TOP_EDGE = (150, 158, 175)
COUNTER_FRONT = (60, 80, 115)
COUNTER_FRONT_DARK = (46, 62, 88)
DARK_GRAY = (58, 62, 74)
MID_GRAY = (88, 92, 106)
SCREEN_GREEN = (128, 208, 128)
RED = (232, 66, 60)
CAT_ORANGE = (236, 168, 92)
CAT_STRIPE = (196, 118, 54)
CAT_CREAM = (250, 236, 214)
EAR_PINK = (240, 176, 160)
NOSE_PINK = (212, 128, 112)
WHITE = (255, 255, 255)
EYE_DARK = (28, 30, 38)
VEST = (58, 130, 104)
VEST_DARK = (40, 96, 76)
NIGHT_SKY = (10, 16, 38)
MOON = (248, 244, 214)
CLOCK_RIM = (52, 56, 70)
SIGN_GLOW = (140, 250, 160)
BAG_COLORS = [(214, 74, 74), (236, 168, 60), (86, 150, 210),
              (186, 120, 200), (108, 190, 110), (240, 220, 90)]
SHELF_PANEL = (26, 36, 60)


# ---------------------------------------------------------------- scene

def scene_background(buf):
    # wall with a slight gradient, floor, counter band
    for y in range(H):
        t = min(1.0, y / float(700))
        r = int(WALL_TOP[0] + (WALL_BOTTOM[0] - WALL_TOP[0]) * t)
        g = int(WALL_TOP[1] + (WALL_BOTTOM[1] - WALL_TOP[1]) * t)
        b = int(WALL_TOP[2] + (WALL_BOTTOM[2] - WALL_TOP[2]) * t)
        if y >= 700:
            r, g, b = COUNTER_TOP
            if y >= 726:
                r, g, b = COUNTER_FRONT
        base = y * W * 3
        for x in range(W):
            i = base + x * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
    # horizon groove
    fill_rect(buf, 0, 698, W, 3, COUNTER_TOP_EDGE)


def scene_window(buf):
    wx, wy, ww, wh = 782, 108, 196, 264
    fill_rect(buf, wx, wy, ww, wh, CLOCK_RIM)
    ix, iy, iw, ih = wx + 8, wy + 8, ww - 16, wh - 16
    fill_rect(buf, ix, iy, iw, ih, NIGHT_SKY)
    # stars
    for (sx, sy) in ((800, 130), (830, 160), (850, 300), (870, 210), (900, 280), (810, 300)):
        fill_rect(buf, sx, sy, 2, 2, WHITE)
    # crescent moon
    fill_circle(buf, 920, 175, 30, MOON)
    fill_circle(buf, 935, 165, 24, NIGHT_SKY)
    # mullions
    fill_rect(buf, ix + iw // 2 - 4, iy, 8, ih, CLOCK_RIM)
    fill_rect(buf, ix, iy + ih // 2 - 4, iw, 8, CLOCK_RIM)
    # OPEN sign above the window
    fill_rect(buf, 830, 92, 120, 26, (16, 40, 34))
    rounded_rect(buf, 826, 88, 128, 34, 4, SIGN_GLOW)
    draw_text(buf, 838, 100, "OPEN", 4, (160, 255, 175))


def scene_clock(buf):
    cx, cy, r = 140, 190, 72
    fill_circle(buf, cx, cy, r, CLOCK_RIM)
    fill_circle(buf, cx, cy, r - 10, (244, 244, 238))
    fill_circle(buf, cx, cy, r - 12, CLOCK_RIM)
    # hour marks
    for a in range(12):
        ang = math.radians(a * 30)
        mx = int(cx + (r - 24) * math.sin(ang))
        my = int(cy - (r - 24) * math.cos(ang))
        px_set = (mx, my)
        fill_rect(buf, px_set[0], px_set[1], 4, 4, CLOCK_RIM)
    # hands: 3:00 -> hour hand at 3 (right), minute hand at 12 (up)
    thick_line(buf, cx, cy, cx + 40, cy, 5, CLOCK_RIM)
    thick_line(buf, cx, cy, cx, cy - 52, 5, CLOCK_RIM)
    fill_circle(buf, cx, cy, 6, CLOCK_RIM)


def scene_shelves(buf, x0, y0, w):
    """One shelf unit with three rows of snack bags."""
    # back panel
    fill_rect(buf, x0, y0, w, 310, SHELF_PANEL)
    fill_rect(buf, x0, y0, w, 8, (36, 46, 74))
    levels = (y0 + 50, y0 + 140, y0 + 230)
    for i, sy in enumerate(levels):
        # shelf board
        fill_rect(buf, x0, sy, w, 10, (96, 66, 42))
        fill_rect(buf, x0, sy + 10, w, 4, (72, 48, 30))
        n = max(3, (w - 20) // 58)
        for k in range(n):
            bx = x0 + 12 + k * 58
            c = BAG_COLORS[(k + i) % len(BAG_COLORS)]
            rounded_rect(buf, bx, sy - 50, 46, 52, 6, c)
            # white label band on each bag
            fill_rect(buf, bx + 8, sy - 34, 30, 10, WHITE)
            # little bottle dot
            if k % 2 == 0:
                fill_rect(buf, bx + 36, sy - 30, 8, 8, c)
    # frame
    fill_rect(buf, x0, y0, 6, 310, (72, 48, 30))
    fill_rect(buf, x0 + w - 6, y0, 6, 310, (72, 48, 30))


def scene_till(buf):
    """Register/till on the counter front, left side."""
    x, y, w, h = 110, 730, 220, 150
    rounded_rect(buf, x, y, w, h, 10, DARK_GRAY)
    # screen
    rounded_rect(buf, x + 14, y + 14, w - 28, 56, 6, (26, 28, 34))
    draw_text(buf, x + 34, y + 28, "3:00", 5, SCREEN_GREEN)
    # buttons
    for r in range(2):
        for c in range(4):
            fill_rect(buf, x + 28 + c * 44, y + 92 + r * 26, 30, 16, MID_GRAY)
    # receipt paper sticking out to the left
    fill_rect(buf, x - 66, y + 10, 56, 44, WHITE)
    fill_rect(buf, x - 66, y + 10, 56, 6, (210, 210, 205))
    for line in range(4):
        fill_rect(buf, x - 60, y + 2 + line * 8, 44 - line * 8, 3, (170, 170, 165))


def scene_scanner(buf):
    """Barcode scanner on the counter front, right side."""
    x, y, w, h = 620, 730, 150, 46
    rounded_rect(buf, x, y, w, h, 10, DARK_GRAY)
    # glass
    fill_ellipse(buf, x + 55, y + 23, 26, 17, (44, 46, 56))
    fill_ellipse(buf, x + 55, y + 23, 21, 13, RED)
    # scan button
    fill_circle(buf, x + 118, y + 23, 14, MID_GRAY)
    fill_circle(buf, x + 118, y + 23, 9, (160, 166, 180))
    # laser beam
    thick_line(buf, x + 55, y + 23, x + 55 - 26, y + 23 - 30, 2, (255, 120, 110))


def scene_cat(buf):
    """The cat: small tabby, tired, in a tiny uniform vest with a name tag,
    one paw on the scanner."""
    cx = 430
    # haunches / body behind the counter area
    fill_ellipse(buf, cx, 640, 150, 110, CAT_ORANGE)
    fill_ellipse(buf, cx - 100, 650, 62, 82, CAT_ORANGE)
    fill_ellipse(buf, cx + 100, 650, 62, 82, CAT_ORANGE)
    # vest (tiny uniform), covering the body front
    rounded_rect(buf, cx - 78, 556, 156, 110, 18, VEST)
    fill_rect(buf, cx - 78, 556, 156, 10, VEST_DARK)
    # cream chest under the vest
    fill_ellipse(buf, cx, 620, 46, 52, CAT_CREAM)
    # name tag on the vest
    rounded_rect(buf, cx + 18, 572, 52, 32, 5, WHITE)
    draw_text(buf, cx + 24, 582, "MEOW", 3, (40, 44, 60))
    # head
    fill_ellipse(buf, cx, 500, 108, 96, CAT_ORANGE)
    # ears: simple circles at the top corners of the head
    for side in (-1, 1):
        ex = cx + side * 76
        ey = 420
        fill_circle(buf, ex, ey, 30, CAT_ORANGE)
        fill_circle(buf, ex, ey, 20, EAR_PINK)
    # forehead stripes
    for k in range(3):
        sx = cx - 36 + k * 24
        for yy in range(414, 444):
            half = 8
            fill_rect(buf, sx - half, yy, half * 2, 2, CAT_STRIPE)
    # muzzle
    fill_ellipse(buf, cx, 548, 66, 46, CAT_CREAM)
    # eyes: tired (heavy lid over the top of each eye)
    for side in (-1, 1):
        ex_ = cx + side * 52
        ey_ = 486
        # eye white + iris
        fill_ellipse(buf, ex_, ey_, 26, 22, WHITE)
        fill_ellipse(buf, ex_, ey_ + 2, 17, 16, (94, 168, 96))
        fill_circle(buf, ex_, ey_ + 4, 7, EYE_DARK)
        fill_circle(buf, ex_ - 5, ey_ - 1, 3, WHITE)
        # tired lid: dark bar over the top half of the eye
        for lx in range(ex_ - 24, ex_ + 25):
            set_px(buf, lx, ey_ - 14, CAT_ORANGE)
            set_px(buf, lx, ey_ - 10, CAT_ORANGE)
        # lashes
        for lx in range(ex_ - 24, ex_ + 25, 2):
            set_px(buf, lx, ey_ - 16, EYE_DARK)
    # nose
    fill_ellipse(buf, cx, 530, 14, 10, NOSE_PINK)
    # mouth: small professional line
    for mx in range(cx - 26, cx + 27):
        set_px(buf, mx, 540, EYE_DARK)
    set_px(buf, cx - 26, 539, EYE_DARK)
    set_px(buf, cx + 26, 539, EYE_DARK)
    # whiskers
    for side in (-1, 1):
        for (ky, klen) in ((446, 60), (456, 66), (466, 52)):
            y0 = ky
            x1 = cx + side * (66 + klen)
            y1 = ky + (8 if side > 0 else -8)
            thick_line(buf, cx + side * 66, y0, x1, y1, 2, (250, 246, 236))


def scene_cat_details(buf):
    """Arms, paw on the scanner, tail."""
    cx = 430
    # right arm reaching toward the scanner
    thick_line(buf, cx + 80, 660, 660, 735, 32, CAT_ORANGE)
    # paw resting on the scanner
    fill_ellipse(buf, 655, 740, 30, 24, CAT_ORANGE)
    # toe beans
    for tx in (-14, 0, 14):
        fill_ellipse(buf, 655 + tx, 744, 6, 5, (250, 200, 190))
    # left arm resting on the counter front
    thick_line(buf, cx - 80, 655, cx - 140, 760, 30, CAT_ORANGE)
    fill_ellipse(buf, cx - 140, 762, 26, 18, CAT_ORANGE)
    # tail curling on the left
    for i in range(40):
        ang = math.radians(205 + i * 3.2)
        tx = cx - 160 + int(95 * math.cos(ang))
        ty = 640 + int(-90 * math.sin(ang)) - i
        r = max(6, 18 - i // 4)
        if 0 <= tx < W and 0 <= ty < H:
            fill_circle(buf, tx, ty, r, CAT_ORANGE)
    # shadow under the cat on the counter front
    fill_ellipse(buf, cx, 760, 150, 16, (120, 126, 140))


def generate_scene():
    buf = bytearray(W * H * 3)
    scene_background(buf)
    scene_window(buf)
    scene_clock(buf)
    scene_shelves(buf, 30, 250, 340)
    scene_shelves(buf, 560, 250, 210)
    scene_till(buf)
    scene_scanner(buf)
    scene_cat(buf)
    scene_cat_details(buf)
    return buf


def main():
    output_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'entry.png')
    buf = generate_scene()
    write_png(output_path, W, H, buf)
    size = os.path.getsize(output_path)
    print("Generated %s: %dx%d, %d bytes (%.1f KiB)" % (output_path, W, H, size, size / 1024.0))
    if size > 1024 * 1024:
        print("WARNING: exceeds 1 MiB gate limit")
        sys.exit(1)
    print("OK: PNG within the 1 MiB / 1024x1024 gate")


if __name__ == '__main__':
    main()
