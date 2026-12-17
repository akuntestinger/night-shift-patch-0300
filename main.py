#!/usr/bin/env python3
"""Punch-In 03:00 — Night Shift Operator mission patch.

A retro-futuristic mission patch drawn as a mid-century time card:
stitched vertical patch, NIGHT SHIFT over a giant 03:00 (orange square
colon, like a blinking terminal), a row of punch holes with tonight's
punched orange, a >_ prompt badge overlapping the corner, AI OPERATOR
below. Flat screen-print palette, bold silhouettes, readable at sleeve
size. Python standard library only; rendered at 2x and box-downsampled.

Output: $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import math
import os
import struct
import zlib

S = 2
W = 1024
CW = W * S

BG = (13, 16, 26)          # off-black
NAVY = (20, 33, 61)        # patch body
NAVY_DEEP = (14, 24, 46)   # punch holes / inner shade
CREAM = (244, 233, 216)
ORANGE = (255, 122, 41)
TEAL = (46, 196, 182)

buf = bytearray(CW * CW * 3)


def span(y, x0, x1, color):
    if y < 0 or y >= CW:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    row = bytes(color) * (x1 - x0 + 1)
    i = (y * CW + x0) * 3
    buf[i:i + len(row)] = row


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * S), int(y1 * S)):
        span(y, int(x0 * S), int(x1 * S) - 1, color)


def disc(cx, cy, r, color):
    cx, cy, r = cx * S, cy * S, r * S
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), color)


def ring(cx, cy, r_out, r_in, color):
    cx, cy = cx * S, cy * S
    ro, ri = r_out * S, r_in * S
    for y in range(int(cy - ro), int(cy + ro) + 1):
        dy = y - cy
        if abs(dy) > ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            span(y, int(math.ceil(cx - dxo)), int(math.floor(cx - dxi)), color)
            span(y, int(math.ceil(cx + dxi)), int(math.floor(cx + dxo)), color)
        else:
            span(y, int(math.ceil(cx - dxo)), int(math.floor(cx + dxo)), color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        disc(cx, cy, r, color)


def thick_line(points, width, color):
    r = width / 2.0
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        length = math.hypot(bx - ax, by - ay)
        steps = max(1, int(length * S))
        for i in range(steps + 1):
            t = i / steps
            disc(ax + (bx - ax) * t, ay + (by - ay) * t, r, color)


def sparkle(cx, cy, r, color):
    """Four-point star."""
    pts = []
    for i in range(8):
        ang = math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
    # scanline fill
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        yc = (y + 0.5) / S
        xs = []
        for i in range(8):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % 8]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i] * S), int(xs[i + 1] * S), color)


# ---- stroke glyphs, unit box: x 0..0.72, y 0..1 (top..bottom) ----
GLYPHS = {
    "A": [[(0, 1), (0.36, 0), (0.72, 1)], [(0.16, 0.66), (0.56, 0.66)]],
    "E": [[(0.66, 0), (0, 0), (0, 1), (0.66, 1)], [(0, 0.5), (0.54, 0.5)]],
    "F": [[(0.66, 0), (0, 0), (0, 1)], [(0, 0.5), (0.54, 0.5)]],
    "G": [[(0.68, 0.22), (0.48, 0.02), (0.2, 0.02), (0.02, 0.24),
           (0.02, 0.76), (0.2, 0.98), (0.52, 0.98), (0.7, 0.8),
           (0.7, 0.58), (0.42, 0.58)]],
    "H": [[(0, 0), (0, 1)], [(0.72, 0), (0.72, 1)], [(0, 0.5), (0.72, 0.5)]],
    "I": [[(0.36, 0), (0.36, 1)], [(0.08, 0), (0.64, 0)],
          [(0.08, 1), (0.64, 1)]],
    "N": [[(0, 1), (0, 0), (0.72, 1), (0.72, 0)]],
    "O": [[(0.2, 0.02), (0.52, 0.02), (0.7, 0.22), (0.7, 0.78),
           (0.52, 0.98), (0.2, 0.98), (0.02, 0.78), (0.02, 0.22),
           (0.2, 0.02)]],
    "P": [[(0, 1), (0, 0), (0.52, 0), (0.7, 0.18), (0.7, 0.36),
           (0.52, 0.54), (0, 0.54)]],
    "R": [[(0, 1), (0, 0), (0.52, 0), (0.7, 0.18), (0.7, 0.36),
           (0.52, 0.54), (0, 0.54)], [(0.4, 0.54), (0.72, 1)]],
    "S": [[(0.66, 0.16), (0.46, 0.02), (0.2, 0.02), (0.04, 0.2),
           (0.08, 0.4), (0.3, 0.5), (0.56, 0.58), (0.68, 0.76),
           (0.56, 0.96), (0.24, 0.98), (0.04, 0.86)]],
    "T": [[(0, 0), (0.72, 0)], [(0.36, 0), (0.36, 1)]],
    "0": [[(0.2, 0.02), (0.52, 0.02), (0.7, 0.22), (0.7, 0.78),
           (0.52, 0.98), (0.2, 0.98), (0.02, 0.78), (0.02, 0.22),
           (0.2, 0.02)]],
    "3": [[(0.08, 0.14), (0.3, 0.02), (0.54, 0.04), (0.68, 0.2),
           (0.6, 0.38), (0.36, 0.48)], [(0.36, 0.48), (0.6, 0.56),
           (0.7, 0.76), (0.54, 0.96), (0.26, 0.98), (0.06, 0.86)]],
    ">": [[(0.04, 0.08), (0.62, 0.5), (0.04, 0.92)]],
    "_": [[(0.02, 0.96), (0.7, 0.96)]],
}
ADV = 0.92          # advance per glyph, in em
SPACE_ADV = 0.55


def text_width(text, size, tracking=0.0):
    w = 0.0
    for ch in text:
        w += (SPACE_ADV if ch == " " else ADV) + tracking
    return (w - tracking) * size


def draw_text(text, cx, top, size, width, color, tracking=0.0):
    x = cx - text_width(text, size, tracking) / 2.0
    for ch in text:
        if ch != " ":
            for stroke in GLYPHS[ch]:
                pts = [(x + gx * size, top + gy * size) for gx, gy in stroke]
                thick_line(pts, width, color)
        x += ((SPACE_ADV if ch == " " else ADV) + tracking) * size


def draw_clock(cx, top, size, width, color, colon_color):
    """03:00 with square orange colon dots; returns nothing."""
    digit_adv = 0.92 * size
    colon_adv = 0.5 * size
    total = 4 * digit_adv + colon_adv - 0.2 * size
    x = cx - total / 2.0
    for ch in "03":
        for stroke in GLYPHS[ch]:
            thick_line([(x + gx * size, top + gy * size) for gx, gy in stroke],
                       width, color)
        x += digit_adv
    dot = 0.17 * size
    for frac in (0.30, 0.66):
        rect(x + 0.08 * size, top + frac * size,
             x + 0.08 * size + dot, top + frac * size + dot, colon_color)
    x += colon_adv
    for ch in "00":
        for stroke in GLYPHS[ch]:
            thick_line([(x + gx * size, top + gy * size) for gx, gy in stroke],
                       width, color)
        x += digit_adv


def dashed_rounded_border(x0, y0, x1, y1, r, color, width=5,
                          dash=26, gap=18):
    """Stitch dashes along a rounded-rect perimeter."""
    segs = []  # (ax, ay, bx, by)
    segs.append((x0 + r, y0, x1 - r, y0))
    segs.append((x1, y0 + r, x1, y1 - r))
    segs.append((x1 - r, y1, x0 + r, y1))
    segs.append((x0, y1 - r, x0, y0 + r))
    corners = [((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0),
               ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180)]
    path = []
    # top edge, TR corner, right, BR, bottom (reversed), BL, left, TL
    def line(ax, ay, bx, by):
        n = max(2, int(math.hypot(bx - ax, by - ay) / 4))
        for i in range(n):
            t = i / n
            path.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    def arc(cx, cy, start_deg):
        n = max(2, int(r * math.pi / 2 / 4))
        for i in range(n):
            a = math.radians(start_deg + 90 * i / n)
            path.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    line(x0 + r, y0, x1 - r, y0)
    arc(x1 - r, y0 + r, -90)
    line(x1, y0 + r, x1, y1 - r)
    arc(x1 - r, y1 - r, 0)
    line(x1 - r, y1, x0 + r, y1)
    arc(x0 + r, y1 - r, 90)
    line(x0, y1 - r, x0, y0 + r)
    arc(x0 + r, y0 + r, 180)
    dist = 0.0
    prev = path[-1]
    for p in path:
        dist += math.hypot(p[0] - prev[0], p[1] - prev[1])
        if dist % (dash + gap) < dash:
            disc(p[0], p[1], width / 2.0, color)
        prev = p


def draw():
    rect(0, 0, W, W, BG)
    # sparse stars on the dark ground
    for sx, sy, sr in ((70, 150, 13), (955, 300, 11), (66, 620, 10),
                       (958, 760, 13), (120, 920, 9), (905, 95, 9)):
        sparkle(sx, sy, sr, CREAM)
    disc(88, 400, 5, TEAL)
    disc(940, 540, 5, TEAL)

    # patch body: cream rim, navy field, stitched inner border
    rounded_rect(132, 56, 892, 968, 52, CREAM)
    rounded_rect(146, 70, 878, 954, 42, NAVY)
    dashed_rounded_border(182, 106, 842, 918, 30, CREAM, width=6)

    # status dots
    for i, c in enumerate((TEAL, TEAL, ORANGE)):
        disc(472 + i * 40, 152, 11, c)

    draw_text("NIGHT SHIFT", 512, 192, 64, 14, CREAM, tracking=0.04)
    rect(262, 292, 762, 301, ORANGE)

    draw_clock(512, 355, 158, 32, CREAM, ORANGE)

    # punch holes: tonight's is punched orange
    for i in range(7):
        hx = 272 + i * 80
        ring(hx, 622, 27, 19, CREAM)
        disc(hx, 622, 19, ORANGE if i == 3 else NAVY_DEEP)

    draw_text("AI OPERATOR", 512, 700, 60, 13, CREAM, tracking=0.06)

    # small crescent + orbit tick under the lettering
    disc(512, 838, 34, CREAM)
    disc(532, 826, 30, NAVY)
    sparkle(438, 838, 16, ORANGE)
    sparkle(592, 838, 16, TEAL)

    # >_ prompt badge overlapping the top-right corner
    disc(862, 96, 84, BG)
    disc(862, 96, 76, ORANGE)
    draw_text(">_", 862, 62, 68, 15, NAVY)


def write_png(path):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            n = S * S
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
