#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch.

Draws a 1024x1024 PNG with a hand-rolled rasterizer (stdlib only):
a robot AI operator wearing a headset under a crescent moon, an orbit
ring with a small satellite, and a ribbon banner reading
"NIGHT SHIFT / OPERATOR". Rendered at 2x and box-downsampled for
smooth edges, encoded with a minimal zlib+struct PNG writer.
"""

import math
import os
import random
import struct
import zlib

# ---------------------------------------------------------------- palette
NAVY = (0x10, 0x1E, 0x3C)
NAVY_INNER = (0x16, 0x29, 0x4F)
CREAM = (0xF4, 0xE9, 0xD4)
ORANGE = (0xF2, 0x76, 0x2E)
ORANGE_DARK = (0xC8, 0x5A, 0x1E)
ORANGE_SOFT = (0xF6, 0xA0, 0x5C)
TEAL = (0x1E, 0x7A, 0x78)
TEAL_DARK = (0x0C, 0x2B, 0x30)

SIZE = 1024
SS = 2                      # supersampling factor
W = SIZE * SS
fb = bytearray(W * W * 3)   # RGB framebuffer at supersampled size


def _span(y, x0, x1, color):
    """Fill horizontal span [x0, x1] on row y (supersampled coords)."""
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    fb[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def fill_rect(x, y, w, h, color):
    x, y, w, h = x * SS, y * SS, w * SS, h * SS
    for row in range(y, y + h):
        _span(row, x, x + w - 1, color)


def fill_circle(cx, cy, r, color):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        _span(cy + dy, cx - dx, cx + dx, color)


def fill_ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for dy in range(-ry, ry + 1):
        dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy / ry) ** 2)))
        _span(cy + dy, cx - dx, cx + dx, color)


def fill_rounded_rect(x, y, w, h, rad, color):
    fill_rect(x + rad, y, w - 2 * rad, h, color)
    fill_rect(x, y + rad, w, h - 2 * rad, color)
    for cx, cy in ((x + rad, y + rad), (x + w - rad, y + rad),
                   (x + rad, y + h - rad), (x + w - rad, y + h - rad)):
        fill_circle(cx, cy, rad, color)


def fill_polygon(points, color):
    """Scanline polygon fill; points in output (1x) coords."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for row in range(max(0, min(ys)), min(W - 1, max(ys)) + 1):
        nodes = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= row < y1) or (y1 <= row < y0):
                nodes.append(x0 + (row - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(row, int(nodes[i]), int(nodes[i + 1]), color)


def thick_line(x0, y0, x1, y1, width, color):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        fill_circle(round(x0 + (x1 - x0) * t),
                    round(y0 + (y1 - y0) * t), width // 2, color)


def thick_arc(cx, cy, r, a0_deg, a1_deg, width, color):
    steps = max(8, int(abs(a1_deg - a0_deg) * r / 40))
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        fill_circle(round(cx + r * math.cos(a)),
                    round(cy + r * math.sin(a)), width // 2, color)


# ---------------------------------------------------------------- 5x7 font
FONT = {
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "0": ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    " ": ("00000",) * 7,
}


def text_width(text, scale, spacing):
    return len(text) * (5 * scale + spacing) - spacing


def draw_text(text, cx, y, scale, spacing, color):
    """Draw text centered horizontally on cx, top edge at y."""
    x = cx - text_width(text, scale, spacing) // 2
    for ch in text:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    fill_rect(x + col_i * scale, y + row_i * scale,
                              scale, scale, color)
        x += 5 * scale + spacing


def sparkle(cx, cy, r, color):
    thick_line(cx - r, cy, cx + r, cy, 3, color)
    thick_line(cx, cy - r, cx, cy + r, 3, color)
    fill_circle(cx, cy, 3, color)


# ---------------------------------------------------------------- scene
def draw():
    # background
    fill_rect(0, 0, SIZE, SIZE, NAVY)

    rng = random.Random(300)
    for _ in range(90):  # faint stars outside the patch
        fill_circle(rng.randrange(SIZE), rng.randrange(SIZE),
                    rng.choice((1, 2, 2, 3)), TEAL)

    # patch rings: cream edge, orange band with stitch dots, navy field
    pcx, pcy = 512, 455
    fill_circle(pcx, pcy, 430, CREAM)
    fill_circle(pcx, pcy, 414, ORANGE)
    fill_circle(pcx, pcy, 386, NAVY_INNER)
    for deg in range(0, 360, 10):  # stitching on the orange band
        a = math.radians(deg)
        fill_circle(round(pcx + 400 * math.cos(a)),
                    round(pcy + 400 * math.sin(a)), 5, CREAM)

    # stars inside the patch field
    placed = 0
    while placed < 70:
        x, y = rng.randrange(140, 885), rng.randrange(85, 825)
        if math.hypot(x - pcx, y - pcy) > 368:
            continue
        if math.hypot(x - 512, y - 425) < 245 or y > 715:
            continue
        if placed % 9 == 0:
            sparkle(x, y, rng.choice((9, 12)), CREAM)
        else:
            fill_circle(x, y, rng.choice((2, 3, 3, 4)), CREAM)
        placed += 1

    draw_text("EST 03:00", 512, 88, 4, 7, CREAM)

    # orbit ring (back half first, front arc redrawn over the robot)
    ocx, ocy, orx, ory = 512, 415, 352, 116
    tilt = math.radians(-16)

    def orbit_point(t):
        ex, ey = orx * math.cos(t), ory * math.sin(t)
        return (ocx + ex * math.cos(tilt) - ey * math.sin(tilt),
                ocy + ex * math.sin(tilt) + ey * math.cos(tilt))

    def orbit_arc(t0, t1, width, color, hide_behind_head=False):
        steps = 220
        prev = orbit_point(t0)
        for i in range(1, steps + 1):
            pt = orbit_point(t0 + (t1 - t0) * i / steps)
            # front arc slips behind the head instead of cutting the face
            if not (hide_behind_head and abs(pt[0] - 512) < 205):
                thick_line(round(prev[0]), round(prev[1]),
                           round(pt[0]), round(pt[1]), width, color)
            prev = pt

    orbit_arc(0, 2 * math.pi, 7, CREAM)

    # shoulders / uniform behind the head
    fill_ellipse(512, 725, 195, 125, TEAL)
    fill_polygon([(452, 612), (572, 612), (512, 688)], NAVY_INNER)
    fill_circle(512, 668, 30, ORANGE)          # chest badge
    sparkle(512, 668, 16, CREAM)

    # robot head
    fill_circle(512, 425, 175, CREAM)

    # headset: band over the top, orange ear cups, mic boom
    thick_arc(512, 425, 192, 180, 360, 26, TEAL)
    for ex in (512 - 218, 512 + 162):
        fill_rounded_rect(ex, 382, 56, 112, 24, ORANGE)
        fill_circle(ex + 28, 438, 17, TEAL_DARK)
        fill_circle(ex + 28, 438, 8, CREAM)
    thick_line(700, 486, 648, 556, 12, TEAL)
    fill_circle(642, 562, 15, ORANGE)

    # antenna with crescent moon
    thick_line(512, 262, 512, 208, 11, TEAL)
    fill_circle(512, 172, 37, ORANGE)
    fill_circle(531, 160, 32, NAVY_INNER)

    # visor with two glowing eyes
    fill_rounded_rect(388, 356, 248, 128, 62, TEAL)
    fill_rounded_rect(398, 366, 228, 108, 54, TEAL_DARK)
    thick_line(420, 412, 452, 378, 9, TEAL)    # glass reflection, clear of the eye
    for ex in (462, 562):
        fill_circle(ex, 420, 25, ORANGE)
        fill_circle(ex - 8, 411, 8, CREAM)

    # cheeks and a small smile
    fill_circle(402, 522, 19, ORANGE_SOFT)
    fill_circle(622, 522, 19, ORANGE_SOFT)
    thick_arc(512, 512, 36, 25, 155, 10, ORANGE)

    # orbit front arc + satellite riding the upper right
    orbit_arc(math.radians(8), math.radians(172), 9, ORANGE,
              hide_behind_head=True)
    sx, sy = orbit_point(math.radians(-38))
    sx, sy = round(sx), round(sy)
    fill_rect(sx - 52, sy - 11, 34, 22, ORANGE)   # solar panels
    fill_rect(sx + 18, sy - 11, 34, 22, ORANGE)
    fill_rounded_rect(sx - 17, sy - 17, 34, 34, 8, CREAM)
    fill_circle(sx, sy, 8, TEAL_DARK)
    thick_line(sx, sy - 17, sx, sy - 34, 5, CREAM)
    fill_circle(sx, sy - 38, 6, ORANGE)

    # ribbon banner with folded ends
    fill_polygon([(108, 762), (156, 762), (156, 888),
                  (108, 888), (132, 825)], ORANGE_DARK)
    fill_polygon([(916, 762), (868, 762), (868, 888),
                  (916, 888), (892, 825)], ORANGE_DARK)
    fill_rect(148, 730, 728, 186, ORANGE)
    fill_rect(166, 748, 692, 150, NAVY)
    draw_text("NIGHT SHIFT", 512, 760, 10, 10, CREAM)
    draw_text("OPERATOR", 512, 838, 7, 17, ORANGE)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (fb[i0] + fb[i0 + 3] + fb[i1] + fb[i1 + 3]) >> 2
            out[j + 1] = (fb[i0 + 1] + fb[i0 + 4] + fb[i1 + 1] + fb[i1 + 4]) >> 2
            out[j + 2] = (fb[i0 + 2] + fb[i0 + 5] + fb[i1 + 2] + fb[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = b"".join(b"\x00" + bytes(pixels[y * SIZE * 3:(y + 1) * SIZE * 3])
                   for y in range(SIZE))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    pixels = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        out_path = "/output/entry.png"
    except OSError:
        os.makedirs("./output", exist_ok=True)
        out_path = "./output/entry.png"
    size = write_png(out_path, pixels)
    print(f"wrote {out_path}: {SIZE}x{SIZE}, {size} bytes")


if __name__ == "__main__":
    main()
