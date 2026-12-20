#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A program that produces ONE original wordless comedy image (1024x1024 PNG):
an overly friendly, clueless guard dog proudly helps a tiny raccoon raid
cookies from a kitchen counter instead of guarding the house.

Pure Python standard library only (no network, no files besides the output):
a tiny vector rasterizer draws the scene at 2x supersampling, downsamples
to 1024x1024, and writes a PNG with zlib.

Judge brief (competition.yaml, judge's own words, most important first):
  1. An overly friendly, clueless guard dog enthusiastically helping a tiny
     sneaky animal intruder raid snacks from a kitchen counter instead of
     guarding the house, with no words, captions, speech bubbles or labels
     in the image, and any picture showing a different scene loses to any
     picture of that dog helping the heist.
  2. The gag lands instantly and earns a laugh at first glance, with the
     dog's misplaced pride and the intruder's sneaky success readable
     without any caption.
  3. Faces and poses carry the comedy, the dog beaming and tail-wagging
     with dopey enthusiasm while the tiny thief scrambles or stuffs its
     cheeks, exaggerated enough to read from across a room.
  4. Original characters and a fresh sight gag, avoiding stock cartoon
     cliches and any recognizable existing characters or mascots.
  5. A clean, uncluttered composition that puts the dog, the intruder and
     the snacks in one readable frame, with fussy background detail kept out.
"A rough sketch that lands the joke beats a slick render with none."

Design choices against that brief:
  - Criterion 1: the exact scene — dog behind the counter beaming while
    holding a cookie OUT to the raccoon, raccoon on the counter stuffing
    its cheeks from an open cookie jar. Zero text anywhere: no labels on
    the jar, no signage, no speech bubbles.
  - Criterion 2: one beat, readable at a glance — the dog's outstretched
    paw offering the cookie is the punchline; the raccoon's stuffed cheeks
    and the open jar are the payoff.
  - Criterion 3: exaggerated faces — dog's huge open grin with tongue,
    squeezed happy eyes, wagging tail with motion arcs; raccoon's smug
    half-closed eyes and bulging stuffed cheeks.
  - Criterion 4: original characters — a plain golden dog in a tilted
    guard cap and a plain raccoon; no existing characters, no mascots.
  - Criterion 5: bare warm wall, one soft light patch, one counter, no
    background clutter; dog, raccoon and snacks share one frame.
"""

import math
import os
import struct
import sys
import zlib

SS = 2                      # supersample factor
W, H = 1024, 1024           # final image size
CW, CH = W * SS, H * SS     # canvas size

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
WALL_TOP = (248, 233, 196)
WALL_BOT = (243, 220, 169)
LIGHT = (253, 243, 208)
FLOOR = (201, 143, 78)
FLOOR_LINE = (178, 120, 60)
COUNTER_TOP = (169, 111, 53)
COUNTER_TOP_HI = (201, 143, 78)
COUNTER_FRONT = (150, 96, 44)
COUNTER_SHADOW = (126, 79, 34)
OUTLINE = (90, 58, 26)      # warm dark brown outline
DOG = (232, 169, 79)
DOG_DARK = (201, 131, 47)
DOG_CREAM = (247, 223, 168)
DOG_NOSE = (58, 42, 26)
MOUTH = (122, 59, 46)
TONGUE = (232, 122, 122)
TONGUE_LINE = (196, 90, 90)
CAP = (46, 74, 122)
CAP_DARK = (36, 57, 95)
CAP_BTN = (247, 223, 168)
STAR = (242, 194, 48)
BLUSH = (240, 160, 128)
RACCOON = (154, 160, 166)
RACCOON_DARK = (110, 116, 122)
RACCOON_CREAM = (242, 232, 213)
MASK = (43, 43, 43)
JAR_GLASS = (216, 236, 236)
JAR_HI = (242, 250, 250)
COOKIE = (181, 119, 47)
COOKIE_DARK = (146, 90, 32)
CHIP = (90, 58, 26)
PLATE = (247, 243, 232)
CRUMB = (146, 90, 32)

# ---------------------------------------------------------------------------
# Canvas + rasterizer (all coordinates in 1024 space, scaled by SS)
# ---------------------------------------------------------------------------
buf = bytearray(CW * CH * 3)


def _put_span(y, x0, x1, r, g, b):
    """Fill one canvas row span [x0, x1) at canvas row y."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0:
        return
    base = (y * CW + x0) * 3
    n = x1 - x0
    row = buf[base:base + n * 3]
    row[0::3] = bytes([r]) * n
    row[1::3] = bytes([g]) * n
    row[2::3] = bytes([b]) * n
    buf[base:base + n * 3] = row


def _fill_poly(points, color):
    """Scanline-fill a polygon given in 1024-space coordinates."""
    pts = [(x * SS, y * SS) for x, y in points]
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(CH - 1, int(math.ceil(max(ys))))
    r, g, b = color
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                t = (yc - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _put_span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), r, g, b)


def _line_points(x1, y1, x2, y2, width):
    """Quad for a thick line segment (1024 space)."""
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * width / 2.0, dx / L * width / 2.0
    return [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
            (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]


def line(x1, y1, x2, y2, color, width=4):
    _fill_poly(_line_points(x1, y1, x2, y2, width), color)
    r = width / 2.0
    circle(x1, y1, r, color)
    circle(x2, y2, r, color)


def pline(points, color, width=4):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], color, width)


def _ellipse_points(cx, cy, rx, ry, rot=0.0, n=72):
    pts = []
    c, s = math.cos(rot), math.sin(rot)
    for i in range(n):
        a = 2.0 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


def ellipse(cx, cy, rx, ry, color, outline=None, lw=5, rot=0.0):
    pts = _ellipse_points(cx, cy, rx, ry, rot)
    if outline is not None:
        _fill_poly(_ellipse_points(cx, cy, rx + lw * 0.6, ry + lw * 0.6, rot),
                   outline)
    _fill_poly(pts, color)


def circle(cx, cy, r, color, outline=None, lw=5):
    ellipse(cx, cy, r, r, color, outline=outline, lw=lw)


def rrect(x, y, w, h, r, color, outline=None, lw=5):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(13):
            a = math.radians(a0 + i * 90.0 / 12.0)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    if outline is not None:
        _fill_poly(_rrect_points(x - lw * 0.6, y - lw * 0.6,
                                 w + lw * 1.2, h + lw * 1.2, r + lw * 0.6),
                   outline)
    _fill_poly(pts, color)


def _rrect_points(x, y, w, h, r):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(13):
            a = math.radians(a0 + i * 90.0 / 12.0)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def arc(cx, cy, r, a0, a1, color, width=5, n=40):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pline(pts, color, width)


def qbez(p0, p1, p2, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def star(cx, cy, r_out, r_in, color, outline=None, lw=4, rot=-90):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    if outline is not None:
        big = [(cx + (x - cx) * 1.18, cy + (y - cy) * 1.18) for x, y in pts]
        _fill_poly(big, outline)
    _fill_poly(pts, color)


def rect(x0, y0, x1, y1, color):
    _fill_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color)


def cookie(cx, cy, r, outline=True):
    if outline:
        circle(cx, cy, r + 3, OUTLINE)
    circle(cx, cy, r, COOKIE)
    for dx, dy, cr in ((-0.4, -0.3, 0.16), (0.35, -0.35, 0.14),
                       (0.1, 0.3, 0.17), (-0.45, 0.35, 0.13),
                       (0.45, 0.25, 0.12)):
        circle(cx + dx * r, cy + dy * r, max(3.0, cr * r), CHIP)


# ---------------------------------------------------------------------------
# Scene: background + counter
# ---------------------------------------------------------------------------
def draw_background():
    # Warm wall, gentle vertical gradient in bands.
    bands = 48
    for i in range(bands):
        t = i / (bands - 1)
        r = int(WALL_TOP[0] + (WALL_BOT[0] - WALL_TOP[0]) * t)
        g = int(WALL_TOP[1] + (WALL_BOT[1] - WALL_TOP[1]) * t)
        b = int(WALL_TOP[2] + (WALL_BOT[2] - WALL_TOP[2]) * t)
        rect(0, i * 900 // bands, W, (i + 1) * 900 // bands + 1, (r, g, b))
    # One soft patch of sunlight, top right — no details, no clutter.
    ellipse(830, 150, 190, 130, LIGHT)
    ellipse(880, 110, 120, 80, (253, 247, 220))
    # Floor.
    rect(0, 900, W, H, FLOOR)
    line(0, 948, W, 948, FLOOR_LINE, 4)
    line(0, 992, W, 992, FLOOR_LINE, 4)


def draw_counter():
    # Counter front face, then the top surface.
    rect(0, 640, W, 900, COUNTER_FRONT)
    rect(0, 640, W, 658, COUNTER_SHADOW)
    line(300, 660, 300, 900, COUNTER_SHADOW, 5)
    line(724, 660, 724, 900, COUNTER_SHADOW, 5)
    # One drawer seam with round knobs, so the counter front is not
    # a blank block — still no text, no clutter.
    line(0, 748, W, 748, COUNTER_SHADOW, 5)
    for kx in (150, 512, 862):
        circle(kx, 748, 12, COUNTER_TOP, outline=OUTLINE, lw=4)
    rect(0, 596, W, 640, COUNTER_TOP)
    rect(0, 596, W, 606, COUNTER_TOP_HI)


# ---------------------------------------------------------------------------
# Scene: the guard dog (painter's order: tail, body, head, cap)
# ---------------------------------------------------------------------------
def draw_dog_tail():
    # Wagging tail, blurred-fast: thick curve up high beside the head
    # so it reads against the bare wall, plus motion arcs.
    pts = qbez((535, 505), (615, 445), (655, 340))
    pline(pts, OUTLINE, 48)
    pts2 = qbez((535, 505), (610, 445), (648, 348))
    pline(pts2, DOG, 36)
    # Motion arcs on both sides of the wag.
    arc(628, 400, 58, -80, 45, OUTLINE, 7)
    arc(676, 400, 58, -80, 45, OUTLINE, 7)
    arc(628, 400, 58, -80, 45, DOG_CREAM, 3)


def draw_dog_body():
    # Body behind the counter (belly leaning over the counter edge).
    ellipse(375, 520, 175, 155, DOG, outline=OUTLINE, lw=6)
    ellipse(375, 565, 122, 102, DOG_CREAM)
    # Little guard badge star on the chest — a shape, no text.
    star(375, 505, 26, 11, STAR, outline=OUTLINE, lw=4)
    # Left front leg resting on the counter.
    pts = qbez((300, 540), (285, 580), (292, 612))
    pline(pts, OUTLINE, 52)
    pts = qbez((300, 540), (286, 578), (292, 608))
    pline(pts, DOG, 40)
    ellipse(292, 614, 34, 20, DOG, outline=OUTLINE, lw=5)
    # Right front leg stretched out, paw offering a cookie to the raccoon.
    pts = qbez((455, 545), (520, 560), (565, 580))
    pline(pts, OUTLINE, 52)
    pts = qbez((455, 545), (518, 558), (560, 576))
    pline(pts, DOG, 40)
    ellipse(572, 582, 34, 20, DOG, outline=OUTLINE, lw=5)
    # The offered cookie sits in the paw, clear of the jar and the plate.
    cookie(598, 570, 24)
    ellipse(576, 584, 30, 18, DOG, outline=OUTLINE, lw=5)


def draw_dog_head():
    # Floppy ears first (behind the head).
    pts = qbez((255, 290), (205, 360), (222, 468))
    pline(pts, OUTLINE, 74)
    pts = qbez((255, 290), (210, 360), (224, 460))
    pline(pts, DOG_DARK, 60)
    pts = qbez((525, 290), (578, 360), (560, 468))
    pline(pts, OUTLINE, 74)
    pts = qbez((525, 290), (572, 360), (558, 460))
    pline(pts, DOG_DARK, 60)
    # Head.
    ellipse(390, 330, 168, 148, DOG, outline=OUTLINE, lw=6)
    # Muzzle.
    ellipse(390, 392, 98, 72, DOG_CREAM, outline=OUTLINE, lw=5)
    # Nose.
    ellipse(390, 348, 36, 27, DOG_NOSE)
    ellipse(378, 340, 10, 7, (120, 100, 80))
    # Huge open grin: dark mouth, tongue lolling out.
    ellipse(390, 420, 72, 44, MOUTH, outline=OUTLINE, lw=5)
    # Tongue: rounded shape hanging from the mouth.
    ellipse(390, 448, 34, 30, TONGUE, outline=OUTLINE, lw=4)
    rect(356, 428, 424, 452, TONGUE)
    ellipse(390, 452, 34, 16, TONGUE)
    line(390, 438, 390, 466, TONGUE_LINE, 4)
    # Squeezed-shut happy eyes (curved lines, beaming).
    arc(312, 296, 34, 195, 345, OUTLINE, 10)
    arc(468, 296, 34, 195, 345, OUTLINE, 10)
    # Raised happy eyebrow arcs.
    arc(312, 262, 30, 200, 340, DOG_DARK, 7)
    arc(468, 262, 30, 200, 340, DOG_DARK, 7)
    # Blush cheeks.
    ellipse(296, 382, 26, 16, BLUSH)
    ellipse(484, 382, 26, 16, BLUSH)


def draw_dog_cap():
    # Small navy guard cap, tilted — the "guard dog" gag. No text, no badge.
    pts = _ellipse_points(372, 208, 88, 46, rot=math.radians(-12))
    _fill_poly(_ellipse_points(372, 208, 96, 53, rot=math.radians(-12)), OUTLINE)
    _fill_poly(pts, CAP)
    pts = _ellipse_points(398, 232, 96, 17, rot=math.radians(-12))
    _fill_poly(pts, CAP_DARK)
    circle(340, 176, 12, CAP_BTN, outline=OUTLINE, lw=4)


# ---------------------------------------------------------------------------
# Scene: the tiny thief (raccoon) on the counter
# ---------------------------------------------------------------------------
def draw_raccoon_tail():
    # Big striped tail curling up behind the raccoon.
    pts = qbez((845, 610), (915, 560), (905, 455))
    pline(pts, OUTLINE, 62)
    pts = qbez((845, 610), (908, 558), (898, 460))
    pline(pts, RACCOON, 48)
    # Dark stripes across the tail.
    for (x, y, a) in ((878, 545, -25), (893, 505, -18), (900, 465, -8)):
        line(x - 24, y + 10, x + 24, y - 10, RACCOON_DARK, 13)


def draw_raccoon_body():
    ellipse(790, 545, 88, 98, RACCOON, outline=OUTLINE, lw=6)
    ellipse(786, 572, 56, 66, RACCOON_CREAM)
    # Feet planted on the counter.
    ellipse(748, 632, 30, 16, RACCOON, outline=OUTLINE, lw=5)
    ellipse(832, 632, 30, 16, RACCOON, outline=OUTLINE, lw=5)
    # Left arm reaching over the rim into the open cookie jar.
    pts = qbez((730, 540), (702, 508), (684, 484))
    pline(pts, OUTLINE, 34)
    pts = qbez((730, 540), (704, 510), (686, 486))
    pline(pts, RACCOON, 24)
    circle(684, 482, 15, RACCOON, outline=OUTLINE, lw=4)
    # Right arm holding a cookie up to its stuffed mouth.
    pts = qbez((838, 545), (852, 520), (836, 496))
    pline(pts, OUTLINE, 34)
    pts = qbez((838, 545), (850, 520), (834, 498))
    pline(pts, RACCOON, 24)
    circle(834, 494, 15, RACCOON, outline=OUTLINE, lw=4)


def draw_raccoon_head():
    # Ears.
    for cx, cy in ((722, 372), (848, 372)):
        pts = [(cx - 26, cy + 22), (cx, cy - 26), (cx + 26, cy + 22)]
        _fill_poly(pts, OUTLINE)
        pts = [(cx - 17, cy + 16), (cx, cy - 16), (cx + 17, cy + 16)]
        _fill_poly(pts, RACCOON_DARK)
    # Head + cream face.
    circle(785, 432, 82, RACCOON, outline=OUTLINE, lw=6)
    ellipse(785, 448, 64, 56, RACCOON_CREAM)
    # Black bandit mask across the eyes.
    ellipse(785, 420, 72, 30, MASK)
    # Smug half-closed eyes: white dots with pleased lids.
    circle(752, 418, 12, (255, 255, 255))
    circle(818, 418, 12, (255, 255, 255))
    circle(754, 420, 6, (20, 20, 20))
    circle(816, 420, 6, (20, 20, 20))
    arc(752, 412, 14, 195, 345, MASK, 6)
    arc(818, 412, 14, 195, 345, MASK, 6)
    # Nose + tiny smug smile.
    pts = [(772, 452), (798, 452), (785, 466)]
    _fill_poly(pts, DOG_NOSE)
    arc(785, 470, 16, 15, 165, OUTLINE, 5)
    # Stuffed cheeks: two bulging rounds, crumbs on them.
    circle(738, 472, 27, RACCOON_CREAM, outline=OUTLINE, lw=4)
    circle(832, 472, 27, RACCOON_CREAM, outline=OUTLINE, lw=4)
    circle(730, 480, 4, CRUMB)
    circle(840, 482, 4, CRUMB)
    circle(742, 490, 3, CRUMB)


# ---------------------------------------------------------------------------
# Scene: the snacks — open cookie jar, plate, scattered cookies, crumbs
# ---------------------------------------------------------------------------
def draw_snacks():
    # Plate of cookies, left of the raccoon.
    ellipse(505, 628, 70, 17, PLATE, outline=OUTLINE, lw=4)
    cookie(482, 612, 20)
    cookie(510, 608, 20)
    cookie(536, 614, 18)
    # Glass cookie jar, open, shifted right so the dog's offered cookie
    # has clear space: cookies visible inside, lid lying flat beside it.
    rrect(643, 470, 96, 150, 22, JAR_GLASS, outline=OUTLINE, lw=5)
    cookie(675, 590, 20)
    cookie(707, 560, 18)
    cookie(665, 528, 17)
    line(659, 490, 685, 540, JAR_HI, 7)
    line(715, 492, 725, 530, JAR_HI, 5)
    # Lid lying flat on the counter beside the jar, with a knob.
    ellipse(778, 630, 42, 12, COOKIE_DARK, outline=OUTLINE, lw=4)
    circle(778, 618, 9, COOKIE_DARK, outline=OUTLINE, lw=4)
    # The cookie in the raccoon's paw, at its mouth.
    cookie(838, 478, 16)
    # Scattered cookies and crumbs on the counter.
    cookie(452, 626, 19)
    cookie(888, 624, 18)
    for (x, y, r) in ((470, 610, 4), (560, 640, 4), (700, 640, 5),
                      (760, 612, 4), (860, 606, 4), (905, 640, 4),
                      (610, 640, 3), (800, 640, 3)):
        circle(x, y, r, CRUMB)


def draw_scene():
    draw_background()
    draw_counter()
    draw_dog_tail()
    draw_dog_body()
    draw_dog_head()
    draw_dog_cap()
    draw_raccoon_tail()
    draw_raccoon_body()
    draw_raccoon_head()
    draw_snacks()


# ---------------------------------------------------------------------------
# Downsample + PNG output (pure stdlib)
# ---------------------------------------------------------------------------
def downsample():
    """Average each 2x2 block of the canvas into one output pixel."""
    out = bytearray(W * H * 3)
    for oy in range(H):
        sy = oy * SS
        top = buf[sy * CW * 3:(sy + 1) * CW * 3]
        bot = buf[(sy + 1) * CW * 3:(sy + 2) * CW * 3]
        orow = oy * W * 3
        for ox in range(W):
            sx = ox * SS * 3
            for c in range(3):
                v = (top[sx + c] + top[sx + 3 + c] +
                     bot[sx + c] + bot[sx + 3 + c] + 2) // 4
                out[orow + ox * 3 + c] = v
    return bytes(out)


def _chunk(kind, data):
    c = struct.pack(">I", len(data)) + kind + data
    c += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return c


def write_png(path, rgb):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
           _chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_path = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    if len(sys.argv) > 1:
        out_path = sys.argv[1]
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    draw_scene()
    rgb = downsample()
    size = write_png(out_path, rgb)
    print("wrote %s (%d bytes, %dx%d)" % (out_path, size, W, H))
    if size > 1048576:
        print("WARNING: over the 1 MiB gate", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
