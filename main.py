#!/usr/bin/env python3
"""Wordless rescue: a caped hamster hauls a giant croissant from a cliff.

Pure standard library. Draws a 1024x1024 PNG to /output/entry.png
(falling back to ./output/entry.png). No text is drawn anywhere.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def px(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        else:
            buf[i] = clamp(buf[i] * (1 - alpha) + color[0] * alpha)
            buf[i + 1] = clamp(buf[i + 1] * (1 - alpha) + color[1] * alpha)
            buf[i + 2] = clamp(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def hline(x0, x1, y, color, alpha=1.0):
    if y < 0 or y >= H:
        return
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    if x1 < x0:
        return
    if alpha >= 1.0:
        row = bytes(color) * (x1 - x0 + 1)
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            px(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hline(cx - dx, cx + dx, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rellipse(cx, cy, rx, ry, ang, color, alpha=1.0):
    """Rotated ellipse, ang in radians."""
    ca, sa = math.cos(ang), math.sin(ang)
    ext = int(math.hypot(rx, ry)) + 1
    for y in range(int(cy - ext), int(cy + ext) + 1):
        for x in range(int(cx - ext), int(cx + ext) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                px(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            hline(nodes[i], nodes[i + 1], y, color, alpha)


def thick_line(x0, y0, x1, y1, width, color, alpha=1.0):
    r = width / 2.0
    minx, maxx = int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 1)
    miny, maxy = int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 1)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= r:
                px(x, y, color, alpha)


def polyline(points, width, color, alpha=1.0):
    for a, b in zip(points, points[1:]):
        thick_line(a[0], a[1], b[0], b[1], width, color, alpha)


def outlined_ellipse(cx, cy, rx, ry, fill, outline, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, outline)
    ellipse(cx, cy, rx, ry, fill)


# ---------------------------------------------------------------- palette
INK = (74, 44, 32)
SKY_TOP = (110, 190, 228)
SKY_BOT = (255, 232, 190)
SUN = (255, 205, 66)
CLOUD = (255, 252, 246)
HILL_FAR = (150, 190, 170)
HILL_NEAR = (105, 175, 105)
GRASS = (92, 184, 92)
GRASS_D = (62, 150, 74)
ROCK = (158, 112, 82)
ROCK_D = (116, 78, 58)
ROCK_L = (196, 152, 112)
CRUST = (214, 138, 52)
CRUST_L = (244, 183, 92)
CRUST_D = (166, 94, 34)
CRUST_XL = (255, 214, 140)
HAM = (245, 166, 84)
HAM_L = (255, 226, 188)
HAM_D = (205, 122, 56)
PINK = (255, 160, 170)
CHEEK = (255, 140, 140)
CAPE = (220, 48, 58)
CAPE_D = (168, 30, 44)
MOUSE = (168, 172, 190)
MOUSE_L = (232, 234, 244)
ROPE = (150, 108, 62)
ROPE_D = (110, 76, 42)


def sky():
    for y in range(H):
        t = y / H
        c = tuple(clamp(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t)
                  for i in range(3))
        hline(0, W - 1, y, c)
    # sun with soft halo and rays, top right
    for r, a in ((150, 0.16), (118, 0.22)):
        circle(872, 138, r, SUN, a)
    for k in range(12):
        ang = k * math.pi / 6
        thick_line(872 + 92 * math.cos(ang), 138 + 92 * math.sin(ang),
                   872 + 128 * math.cos(ang), 138 + 128 * math.sin(ang),
                   13, SUN, 0.75)
    circle(872, 138, 78, SUN)
    circle(872, 138, 78, INK, 0.0)
    ellipse(848, 112, 26, 18, (255, 232, 150))
    # clouds
    for cx, cy, s in ((180, 130, 1.0), (520, 92, 0.75), (700, 205, 0.6),
                      (90, 300, 0.55)):
        for dx, dy, rx, ry in ((-70, 14, 72, 34), (0, -12, 88, 46),
                               (74, 16, 68, 32), (0, 22, 110, 30)):
            ellipse(cx + dx * s, cy + dy * s, rx * s, ry * s, CLOUD, 0.95)
    # distant birds: simple double arcs, no letters
    for bx, by, s in ((330, 190, 1.0), (410, 150, 0.7), (255, 250, 0.6)):
        for side in (-1, 1):
            pts = [(bx + side * s * (i * 4), by - s * 14 * math.sin(i / 6 * math.pi))
                   for i in range(7)]
            polyline(pts, 5, (70, 90, 110), 0.8)


def land():
    # far hills
    ellipse(120, 760, 430, 240, HILL_FAR)
    ellipse(900, 780, 420, 260, HILL_FAR)
    ellipse(430, 820, 520, 250, HILL_NEAR)
    # cliff plateau: green meadow on the left, rock face dropping on the right
    polygon([(0, 700), (700, 700), (760, 1024), (0, 1024)], GRASS_D)
    polygon([(0, 760), (720, 740), (760, 1024), (0, 1024)], (74, 168, 84))
    ellipse(240, 980, 420, 170, (88, 190, 96))
    polygon([(700, 700), (1024, 760), (1024, 1024), (760, 1024)], ROCK_D)
    polygon([(700, 700), (820, 724), (800, 1024), (760, 1024)], ROCK)
    # rock strata and cracks on the face
    for pts, col, wdt in (
            ([(730, 790), (860, 820), (1010, 845)], ROCK_L, 16),
            ([(745, 900), (900, 930), (1020, 945)], ROCK_L, 13),
            ([(820, 760), (845, 860), (828, 960)], INK, 6),
            ([(940, 800), (925, 900), (955, 1000)], INK, 6)):
        polyline(pts, wdt, col, 0.55)
    # grass cap with a crumbling lip at the edge
    polygon([(0, 660), (640, 660), (705, 700), (660, 728), (0, 728)], GRASS)
    polygon([(0, 712), (660, 712), (705, 700), (660, 728), (0, 728)], GRASS_D)
    ellipse(320, 688, 360, 42, GRASS)
    # scattered stones near the edge
    for x, y, r in ((620, 690, 20), (668, 706, 14), (585, 700, 12)):
        outlined_ellipse(x, y, r, r * 0.7, (190, 185, 180), INK, 4)
    # falling pebbles and crumbs below the lip
    for x, y, r, c in ((742, 790, 11, ROCK_L), (782, 880, 9, ROCK_L),
                       (720, 905, 7, CRUST_L), (815, 965, 8, ROCK_L),
                       (765, 800, 6, CRUST)):
        circle(x, y, r, c)
        thick_line(x, y - r - 26, x, y - r - 6, 5, c, 0.5)
    # grass tufts and flowers
    for i in range(46):
        x = 24 + (i * 137) % 640
        y = 668 + (i * 53) % 52
        for d in (-9, 0, 9):
            thick_line(x, y, x + d, y - 24 - (i % 3) * 5, 5, GRASS_D)
    for i, (x, y) in enumerate(((90, 700), (210, 682), (470, 704),
                                 (560, 680), (150, 716), (390, 676))):
        col = [(255, 120, 160), (255, 205, 66), (255, 255, 255)][i % 3]
        for k in range(5):
            ang = k * 2 * math.pi / 5
            circle(x + 11 * math.cos(ang), y + 11 * math.sin(ang), 9, col)
        circle(x, y, 7, (255, 170, 40))
    # foreground meadow detail so the lower frame is not empty
    for i in range(60):
        x = 20 + (i * 173) % 680
        y = 790 + (i * 97) % 210
        for d in (-10, 0, 10):
            thick_line(x, y, x + d, y - 30 - (i % 3) * 7, 6, GRASS_D, 0.8)
    for i, (x, y) in enumerate(((120, 880), (330, 940), (560, 860),
                                 (210, 990), (470, 980), (640, 950))):
        col = [(255, 120, 160), (255, 205, 66), (255, 255, 255)][i % 3]
        for k in range(5):
            ang = k * 2 * math.pi / 5
            circle(x + 13 * math.cos(ang), y + 13 * math.sin(ang), 11, col)
        circle(x, y, 8, (255, 170, 40))
    for x, y, r in ((90, 810, 26), (420, 820, 20), (610, 800, 16)):
        outlined_ellipse(x, y, r, r * 0.65, (196, 192, 186), INK, 4)


def croissant():
    """Giant crescent teetering over the cliff, tilted toward the drop."""
    cx, cy, radius, tilt = 758, 402, 218, -0.30
    ca, sa = math.cos(tilt), math.sin(tilt)

    def place(theta):
        x, y = radius * math.cos(theta), radius * math.sin(theta)
        return cx + x * ca - y * sa, cy + x * sa + y * ca

    steps = 90
    path = []
    for i in range(steps + 1):
        t = i / steps
        theta = math.radians(168 - 156 * t)  # left tip -> bottom -> right tip
        # fat middle, tapered tips, puffy segment bumps
        r = 34 + 96 * math.sin(math.pi * (0.08 + 0.84 * t)) ** 1.2
        r *= 1.0 + 0.07 * math.sin(t * math.pi * 10)
        path.append((place(theta), r, t))
    # drop shadow on the rock
    ellipse(760, 742, 250, 34, INK, 0.18)
    # dark outline pass, then golden body, segment by segment shades
    for (x, y), r, t in path:
        circle(x, y, r + 9, INK)
    for (x, y), r, t in path:
        seg = int(t * 7)
        base = CRUST_L if seg % 2 == 0 else CRUST
        circle(x, y, r, base)
    # baked shading low on each segment + glossy highlights high
    for (x, y), r, t in path[::3]:
        ellipse(x + r * 0.18, y + r * 0.52, r * 0.72, r * 0.42, CRUST_D, 0.35)
    for (x, y), r, t in path[::3]:
        ellipse(x - r * 0.30, y - r * 0.42, r * 0.34, r * 0.18, CRUST_XL, 0.55)
    # segment grooves across the crescent
    for k in range(1, 7):
        t = k / 7
        theta = math.radians(168 - 156 * t)
        (x, y), r, _ = path[int(t * steps)]
        # groove runs roughly radially
        gx, gy = math.cos(theta + tilt), math.sin(theta + tilt)
        thick_line(x - gx * r * 0.92, y - gy * r * 0.92,
                   x + gx * r * 0.92, y + gy * r * 0.92, 11, CRUST_D, 0.85)
        thick_line(x - gx * r * 0.92 + 9, y - gy * r * 0.92,
                   x + gx * r * 0.92 + 9, y + gy * r * 0.92, 5, CRUST_XL, 0.6)
    # flaky speckles
    for i in range(70):
        t = (i * 37 % 100) / 100
        (x, y), r, _ = path[int(t * steps)]
        ang = i * 2.399
        circle(x + r * 0.55 * math.cos(ang), y + r * 0.55 * math.sin(ang),
               5 + i % 5, CRUST_D, 0.45)
    # rope wrap around the left tip
    (tx, ty), tr, _ = path[4]
    for off in (-16, 0, 16):
        thick_line(tx + off - 8, ty - tr * 0.95, tx + off + 14, ty + tr * 0.95,
                   13, ROPE)
        thick_line(tx + off - 8, ty - tr * 0.95, tx + off + 14, ty + tr * 0.95,
                   5, ROPE_D)
    return path


def mouse_on_top():
    """Tiny grey mouse clinging to the croissant's highest segment."""
    x, y = 762, 418
    # tail curling behind
    pts = [(x + 52 + 14 * math.sin(i / 3), y + 58 - i * 13) for i in range(8)]
    polyline(pts, 9, PINK)
    # body and belly
    outlined_ellipse(x, y + 34, 56, 62, MOUSE, INK, 6)
    ellipse(x - 6, y + 52, 36, 42, MOUSE_L)
    # ears
    for ex in (x - 44, x + 40):
        outlined_ellipse(ex, y - 52, 30, 30, MOUSE, INK, 6)
        circle(ex, y - 52, 17, PINK)
    # head
    outlined_ellipse(x, y - 18, 58, 52, MOUSE, INK, 6)
    ellipse(x - 4, y + 2, 34, 28, MOUSE_L)
    # worried eyes looking down at the drop, tiny open mouth
    for ex in (x - 24, x + 20):
        circle(ex, y - 26, 13, (255, 255, 255))
        circle(ex + 3, y - 20, 7, INK)
        circle(ex + 6, y - 24, 2.5, (255, 255, 255))
    thick_line(x - 38, y - 48, x - 12, y - 38, 6, INK)   # brows
    thick_line(x + 34, y - 48, x + 8, y - 38, 6, INK)
    circle(x - 2, y + 6, 6, PINK)                        # nose
    ellipse(x - 2, y + 24, 10, 13, (120, 40, 50))        # gasping mouth
    ellipse(x - 38, y + 2, 13, 9, CHEEK, 0.75)
    ellipse(x + 34, y + 2, 13, 9, CHEEK, 0.75)
    # whiskers
    for s in (-1, 1):
        for dy in (-4, 6):
            thick_line(x + s * 18, y + 6 + dy, x + s * 66, y + dy, 3, INK, 0.6)
    # arms raised, waving for help; feet gripping the crust
    thick_line(x - 48, y + 22, x - 92, y - 38, 20, MOUSE)
    thick_line(x + 48, y + 22, x + 90, y - 46, 20, MOUSE)
    circle(x - 96, y - 44, 15, PINK)
    circle(x + 94, y - 52, 15, PINK)
    for fx in (x - 38, x + 34):
        ellipse(fx, y + 98, 24, 13, PINK)
    # sweat drops of panic
    for dx, dy in ((-84, -70), (84, -84), (-100, -20)):
        ellipse(x + dx, y + dy, 9, 15, (120, 200, 245))
        polygon([(x + dx - 8, y + dy - 8), (x + dx + 8, y + dy - 8),
                 (x + dx, y + dy - 30)], (120, 200, 245))


def hamster_and_rope(tip):
    """Caped hamster braced on the grass, hauling the rope hand over hand."""
    hx, hy = 268, 560
    # ground shadow and kicked-up dust
    ellipse(hx + 10, 724, 190, 30, INK, 0.20)
    for dx, dy, r in ((-150, 700, 34), (-205, 716, 26), (-105, 718, 24),
                      (120, 714, 22)):
        circle(dx + hx, dy, r, (255, 244, 220), 0.55)
    # flowing red cape behind, to the left
    cape = [(hx - 40, hy - 70), (hx - 190, hy - 150), (hx - 248, hy - 88),
            (hx - 198, hy - 52), (hx - 252, hy + 28), (hx - 196, hy + 44),
            (hx - 220, hy + 118), (hx - 120, hy + 96), (hx - 55, hy + 90)]
    polygon(cape, CAPE_D)
    polygon([(x + 14, y + 10) for x, y in cape], CAPE)
    polyline([(hx - 60, hy - 40), (hx - 210, hy - 80), (hx - 262, hy - 18)],
             10, CAPE_D, 0.7)
    # braced feet, heels dug in
    for fx, fy, ang in ((hx - 78, 706, -0.25), (hx + 92, 712, 0.2)):
        rellipse(fx, fy, 58, 26, ang, HAM_D)
        rellipse(fx, fy - 6, 50, 20, ang, HAM)
        for toe in (-28, 0, 28):
            circle(fx + toe, fy + 12, 11, PINK)
    # legs leaning back against the pull
    thick_line(hx - 45, hy + 105, hx - 78, 692, 52, HAM)
    thick_line(hx + 55, hy + 105, hx + 92, 698, 52, HAM)
    # round body tilted away from the cliff, cream belly
    rellipse(hx, hy + 40, 128, 142, 0.22, INK)
    rellipse(hx, hy + 40, 120, 134, 0.22, HAM)
    rellipse(hx + 26, hy + 72, 78, 96, 0.22, HAM_L)
    # tail puff
    circle(hx - 122, hy + 96, 30, HAM_L)
    # ears with pink inners
    for ex, ey in ((hx - 88, hy - 138), (hx + 76, hy - 150)):
        outlined_ellipse(ex, ey, 46, 46, HAM, INK, 7)
        circle(ex, ey, 27, PINK)
        circle(ex, ey, 15, (255, 190, 198))
    # head, cheeks stuffed with effort
    outlined_ellipse(hx, hy - 78, 128, 112, HAM, INK, 7)
    ellipse(hx - 66, hy - 34, 58, 48, HAM_L)
    ellipse(hx + 70, hy - 34, 58, 48, HAM_L)
    ellipse(hx, hy - 22, 62, 46, HAM_L)
    # hero headband with knot tails
    rellipse(hx, hy - 150, 116, 19, -0.06, CAPE)
    rellipse(hx, hy - 155, 116, 11, -0.06, (240, 80, 90))
    polyline([(hx - 112, hy - 150), (hx - 176, hy - 118), (hx - 196, hy - 160)],
             20, CAPE)
    circle(hx - 112, hy - 148, 17, CAPE_D)
    # determined eyes squeezed toward the croissant, fierce brows
    for ex in (hx - 46, hx + 52):
        circle(ex, hy - 92, 21, (255, 255, 255))
        circle(ex + 8, hy - 90, 11, INK)
        circle(ex + 12, hy - 96, 4, (255, 255, 255))
    thick_line(hx - 74, hy - 128, hx - 22, hy - 108, 11, INK)
    thick_line(hx + 82, hy - 128, hx + 28, hy - 108, 11, INK)
    # nose, gritted teeth, blush
    ellipse(hx + 4, hy - 52, 13, 10, PINK)
    rellipse(hx + 4, hy - 16, 34, 20, 0, (255, 255, 255))
    for gx in (-18, 0, 18):
        thick_line(hx + 4 + gx, hy - 32, hx + 4 + gx, hy - 2, 4, INK, 0.7)
    thick_line(hx - 28, hy - 16, hx + 36, hy - 16, 4, INK, 0.7)
    ellipse(hx - 92, hy - 52, 24, 15, CHEEK, 0.8)
    ellipse(hx + 100, hy - 52, 24, 15, CHEEK, 0.8)
    # whiskers swept back by effort
    for s in (-1, 1):
        for dy in (-6, 8):
            thick_line(hx + s * 58, hy - 44 + dy, hx + s * 138, hy - 58 + dy,
                       4, INK, 0.55)
    # sweat drops flying off
    for dx, dy in ((-150, -150), (150, -170), (-168, -80)):
        ellipse(hx + dx, hy + dy, 11, 18, (120, 200, 245))
        polygon([(hx + dx - 9, hy + dy - 10), (hx + dx + 9, hy + dy - 10),
                 (hx + dx, hy + dy - 36)], (120, 200, 245))
    # rope: from the croissant tip, taut with a slight sag, to both paws
    (tx, ty), tr, _ = tip
    paw1 = (hx + 168, hy + 6)
    paw2 = (hx + 138, hy + 58)
    mid = ((tx + paw1[0]) / 2, (ty + paw1[1]) / 2 + 26)
    rope_pts = []
    for i in range(21):
        t = i / 20
        x = (1 - t) ** 2 * tx + 2 * (1 - t) * t * mid[0] + t * t * paw1[0]
        y = (1 - t) ** 2 * ty + 2 * (1 - t) * t * mid[1] + t * t * paw1[1]
        rope_pts.append((x, y))
    polyline(rope_pts, 17, ROPE_D)
    polyline(rope_pts, 11, ROPE)
    # rope twist ticks
    for i in range(1, 20, 2):
        x, y = rope_pts[i]
        thick_line(x - 7, y - 7, x + 7, y + 7, 5, ROPE_D, 0.9)
    # arms straining along the rope, paws gripping
    thick_line(hx + 92, hy + 26, paw1[0], paw1[1], 46, HAM)
    thick_line(hx + 84, hy + 84, paw2[0], paw2[1], 46, HAM)
    for paw in (paw1, paw2):
        outlined_ellipse(paw[0], paw[1], 30, 26, HAM_L, INK, 5)
        for toe in (-14, 0, 14):
            thick_line(paw[0] + toe, paw[1] - 18, paw[0] + toe, paw[1] + 8,
                       5, HAM_D)
    # strain / motion arcs behind the hamster
    for r in (210, 258, 306):
        pts = [(hx - r * math.cos(a), hy - 10 - r * 0.72 * math.sin(a))
               for a in [math.radians(d) for d in range(-38, 44, 6)]]
        polyline(pts, 8, (255, 255, 255), 0.65)


def sparkles_and_heart():
    # gratitude heart floating from the mouse toward the hamster
    x, y, s = 612, 300, 30
    circle(x - s * 0.55, y - s * 0.25, s * 0.62, (255, 105, 140))
    circle(x + s * 0.55, y - s * 0.25, s * 0.62, (255, 105, 140))
    polygon([(x - s * 1.08, y - s * 0.05), (x + s * 1.08, y - s * 0.05),
             (x, y + s * 1.25)], (255, 105, 140))
    ellipse(x - s * 0.45, y - s * 0.45, 10, 7, (255, 190, 205))
    # four-point sparkles
    for x, y, s in ((150, 470, 26), (560, 210, 20), (905, 330, 24),
                    (90, 590, 18), (660, 130, 16)):
        polygon([(x, y - s), (x + s * 0.28, y - s * 0.28), (x + s, y),
                 (x + s * 0.28, y + s * 0.28), (x, y + s),
                 (x - s * 0.28, y + s * 0.28), (x - s, y),
                 (x - s * 0.28, y - s * 0.28)], (255, 225, 120))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    sky()
    land()
    path = croissant()
    mouse_on_top()
    hamster_and_rope(path[4])
    sparkles_and_heart()
    try:
        size = write_png("/output/entry.png")
        print("wrote /output/entry.png", W, "x", H, size, "bytes")
    except OSError:
        size = write_png(os.path.join("output", "entry.png"))
        print("wrote output/entry.png", W, "x", H, size, "bytes")


if __name__ == "__main__":
    main()
