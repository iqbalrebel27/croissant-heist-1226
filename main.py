#!/usr/bin/env python3
"""Hamster vs Croissant: The Wordless Rescue.

A tiny hamster hauls a gigantic crescent croissant across a kitchen
counter by a thick red rope. Pure stdlib rasterizer, 2x supersampling,
1024x1024 PNG via zlib/struct. No text anywhere in the picture.
"""
import math
import os
import struct
import zlib

W = H = 1024
S = 2
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

INK      = (74, 42, 28)
CREAM    = (250, 238, 214)
WALL     = (248, 230, 196)
WALL2    = (240, 208, 162)
TEAL     = (43, 122, 118)
TEAL_D   = (28, 84, 86)
TEAL_L   = (126, 190, 178)
SKY      = (196, 230, 226)
SUN      = (255, 214, 110)
WOOD     = (176, 112, 62)
WOOD_D   = (138, 82, 42)
WOOD_L   = (208, 150, 90)
GOLD     = (232, 154, 52)
GOLD_D   = (183, 102, 32)
GOLD_L   = (252, 199, 102)
GOLD_XL  = (255, 226, 150)
CRUST    = (146, 76, 30)
HAM      = (238, 140, 62)
HAM_D    = (205, 102, 38)
HAM_L    = (252, 176, 96)
BELLY    = (255, 240, 214)
PINK     = (244, 150, 150)
PINK_D   = (214, 96, 104)
RED      = (206, 62, 52)
RED_D    = (150, 36, 30)
WHITE    = (255, 252, 244)
SWEAT    = (140, 205, 235)
SWEAT_D  = (70, 140, 185)


def _put(x, y, col, alpha):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        if alpha >= 255:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            a = alpha / 255.0
            buf[i]     = int(buf[i]     * (1 - a) + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def rect(x, y, w, h, col, alpha=255):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S), int((y + h) * S)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(SW, x1), min(SH, y1)
    if alpha >= 255:
        row = bytes(col) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * SW + x0) * 3
            buf[i:i + len(row)] = row
    else:
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                _put(xx, yy, col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S), int((y + h) * S)
    rr = r * S
    for yy in range(max(0, y0), min(SH, y1)):
        for xx in range(max(0, x0), min(SW, x1)):
            qx = max(x0 + rr - xx, 0, xx - (x1 - rr - 1))
            qy = max(y0 + rr - yy, 0, yy - (y1 - rr - 1))
            if qx * qx + qy * qy <= rr * rr:
                _put(xx, yy, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    ext = math.hypot(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for yy in range(max(0, int(cy - ext)), min(SH, int(cy + ext) + 1)):
        dy = yy - cy
        for xx in range(max(0, int(cx - ext)), min(SW, int(cx + ext) + 1)):
            dx = xx - cx
            u = dx * cs + dy * sn
            v = -dx * sn + dy * cs
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                _put(xx, yy, col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def polygon(pts, col, alpha=255):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(SH, int(max(ys)) + 1)):
        nodes = []
        n = len(p)
        for i in range(n):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            for xx in range(max(0, int(nodes[k])), min(SW, int(nodes[k + 1]) + 1)):
                _put(xx, yy, col, alpha)


def capsule(x1, y1, x2, y2, r, col, alpha=255):
    x1, y1, x2, y2, r = x1 * S, y1 * S, x2 * S, y2 * S, r * S
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy or 1.0
    for yy in range(max(0, int(min(y1, y2) - r - 1)), min(SH, int(max(y1, y2) + r + 2))):
        for xx in range(max(0, int(min(x1, x2) - r - 1)), min(SW, int(max(x1, x2) + r + 2))):
            t = max(0.0, min(1.0, ((xx - x1) * vx + (yy - y1) * vy) / L2))
            dx, dy = xx - (x1 + t * vx), yy - (y1 + t * vy)
            if dx * dx + dy * dy <= r * r:
                _put(xx, yy, col, alpha)


def polyline(pts, r, col, alpha=255):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=255, rot=0.0):
    steps = max(12, int(abs(a1 - a0) * max(rx, ry) / 3))
    cs, sn = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        u, v = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + u * cs - v * sn, cy + u * sn + v * cs))
    polyline(pts, width / 2, col, alpha)


def bezier(p0, p1, p2, p3, width, col, alpha=255):
    pts = []
    for i in range(41):
        t = i / 40
        m = 1 - t
        x = m**3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t**3 * p3[0]
        y = m**3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    polyline(pts, width / 2, col, alpha)


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# ================= scene =================
def draw():
    # ---- wall + teal tile backsplash (counter raised, frame filled) ----
    for y in range(0, 545, 4):
        rect(0, y, W, 4, lerp(WALL, WALL2, y / 545))
    rect(0, 368, W, 177, TEAL)
    for ty in range(368, 545, 45):
        rect(0, ty, W, 4, TEAL_D)
    for row in range(4):
        off = 64 if row % 2 else 0
        for tx in range(off, W, 128):
            rect(tx, 368 + row * 45, 4, 45, TEAL_D)
    rect(0, 368, W, 177, TEAL_L, 24)
    rect(0, 360, W, 10, TEAL_D)

    # ---- window top right, cat silhouette peeking over the sill ----
    rrect(712, 36, 276, 300, 24, TEAL_D)
    rrect(729, 53, 242, 266, 16, SKY)
    circle(904, 128, 40, SUN)
    circle(904, 128, 56, SUN, 55)
    polygon([(729, 319), (729, 278), (808, 244), (892, 278),
             (971, 254), (971, 319)], TEAL_L, 170)
    polygon([(729, 319), (818, 282), (908, 306), (971, 288),
             (971, 319)], TEAL, 150)
    rect(845, 53, 10, 266, TEAL_D)
    rect(729, 178, 242, 10, TEAL_D)
    ellipse(792, 322, 46, 30, (38, 58, 62))
    polygon([(758, 310), (748, 260), (786, 296)], (38, 58, 62))
    polygon([(826, 310), (838, 260), (800, 296)], (38, 58, 62))
    polygon([(762, 300), (758, 276), (778, 294)], PINK_D)
    polygon([(822, 300), (828, 276), (808, 294)], PINK_D)
    circle(776, 313, 6, SUN)
    circle(810, 313, 6, SUN)
    rrect(700, 330, 300, 20, 8, WOOD_D)
    rrect(700, 330, 300, 8, 4, WOOD_L)

    # ---- shelf with jars + hanging utensils, top left/centre ----
    rrect(48, 204, 308, 16, 6, WOOD_D)
    rrect(48, 204, 308, 6, 3, WOOD_L)
    for jx, jc, jh in [(74, RED, 80), (148, GOLD, 104), (230, TEAL, 72)]:
        rrect(jx, 204 - jh, 58, jh, 12, jc)
        rrect(jx + 7, 204 - jh + 10, 13, jh - 28, 6, WHITE, 90)
        rrect(jx - 3, 204 - jh - 15, 64, 17, 6, INK)
    rect(438, 54, 150, 10, WOOD_D)
    capsule(472, 64, 472, 142, 5, INK)
    ellipse(472, 168, 24, 30, TEAL_D)
    ellipse(472, 162, 16, 21, TEAL_L)
    capsule(546, 64, 546, 120, 5, INK)
    for dx in (-18, -9, 0, 9, 18):
        bezier((546, 120), (546 + dx * 1.6, 160), (546 + dx * 1.6, 188),
               (546, 210), 3.5, TEAL_D)

    # bunting garland across the upper wall
    for gx0, gx1, gy in [(24, 380, 46), (380, 648, 40)]:
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((gx0 + (gx1 - gx0) * t, gy + 38 * math.sin(math.pi * t)))
        polyline(pts, 2.5, INK, 170)
        cols = [TEAL, RED, GOLD, TEAL_L]
        for k in range(7):
            t = (k + 0.5) / 7
            x = gx0 + (gx1 - gx0) * t
            y = gy + 38 * math.sin(math.pi * t)
            polygon([(x - 16, y), (x + 16, y), (x, y + 31)], cols[k % 4])

    # morning light shaft
    polygon([(729, 80), (971, 80), (600, 700), (230, 700)], SUN, 32)
    polygon([(790, 80), (900, 80), (470, 700), (350, 700)], SUN, 28)

    # ---- counter ----
    for y in range(545, H, 4):
        rect(0, y, W, 4, lerp(WOOD_L, WOOD_D, (y - 545) / 479))
    rect(0, 545, W, 12, WOOD_D)
    rect(0, 557, W, 5, (226, 170, 110))
    for py in (672, 782, 892, 982):
        capsule(-10, py, W + 10, py - 16, 3, WOOD_D, 140)
    for gx, gy, gl in [(130, 620, 140), (520, 640, 170), (880, 730, 140),
                       (180, 950, 180), (640, 960, 200), (420, 880, 130)]:
        arc(gx, gy, gl, 15, math.pi * 1.08, math.pi * 1.92, 3, WOOD_D, 85)

    # pendant lamp filling the top centre
    capsule(618, 0, 618, 74, 5, INK)
    polygon([(578, 128), (658, 128), (636, 72), (600, 72)], TEAL_D)
    polygon([(590, 128), (618, 128), (608, 72), (600, 72)], TEAL_L, 160)
    circle(618, 140, 17, SUN)
    circle(618, 140, 34, SUN, 70)

    # empty plate left behind, visible through the croissant's hollow
    ellipse(668, 720, 104, 26, INK, 65)
    ellipse(668, 712, 102, 26, TEAL_D)
    ellipse(668, 709, 94, 23, WHITE)
    ellipse(668, 709, 66, 16, (238, 228, 204))
    ellipse(668, 708, 57, 13, WHITE)
    crumbs = [(812, 700, 8), (756, 724, 10), (700, 742, 7), (648, 764, 9),
              (596, 788, 7), (540, 812, 8), (872, 716, 6), (724, 700, 6),
              (628, 724, 6), (520, 764, 6), (452, 806, 7), (806, 762, 6)]
    for cx, cy, r in crumbs:
        circle(cx, cy + 3, r, INK, 65)
        circle(cx, cy, r, GOLD_D)
        circle(cx - r * 0.3, cy - r * 0.3, r * 0.45, GOLD_L)

    # ---- checkered cloth: flat drag-mat under the trailing tip ----
    cloth = [(516, 766), (756, 750), (942, 758), (1000, 788),
             (962, 840), (762, 854), (562, 846), (510, 810)]
    polygon([(x, y + 10) for x, y in cloth], INK, 70)
    polygon(cloth, TEAL)
    for i in range(7):  # woven stripes following the mat's perspective
        x = 556 + i * 62
        polygon([(x, 760), (x + 30, 759), (x + 38, 850), (x + 4, 851)],
                WHITE, 92)
    for fy in (782, 814):
        polyline([(520, fy + 4), (756, fy - 8), (990, fy + 2)], 12, WHITE, 70)
    polyline(cloth + [cloth[0]], 4, TEAL_D)
    # fluttering trailing corner, kicked up by the drag
    polygon([(942, 758), (1014, 718), (1000, 788)], TEAL)
    polygon([(964, 754), (1014, 718), (992, 774)], WHITE, 92)
    polyline([(942, 758), (1014, 718), (1000, 788)], 4, TEAL_D)
    # fold ridges where the mat bunches under the weight
    arc(696, 808, 84, 18, math.pi * 1.05, math.pi * 1.95, 5, TEAL_D, 170)
    arc(862, 804, 76, 16, math.pi * 1.05, math.pi * 1.95, 5, TEAL_D, 170)

    # ================= the gigantic crescent croissant =================
    # True banana spine: 150-degree arc, tips tapering to points and
    # curling forward, hollow concave belly facing down-left. Tilted
    # diagonally: near (left) tip lifted by the rope, far tip dragging.
    CCX, CCY, CR = 670, 820, 330

    def spine(t):
        a = math.radians(-165 + 150 * t)
        x = CCX + CR * math.cos(a)
        y = CCY + CR * math.sin(a) + (t - 0.5) * 84
        return a, x, y

    def half_w(t):
        return 3 + 135 * (math.sin(math.pi * t) ** 1.35)

    def band(t0, t1, grow=0.0, lobe=False):
        outer, inner = [], []
        steps = 30
        for i in range(steps + 1):
            t = t0 + (t1 - t0) * i / steps
            a, x, y = spine(t)
            w = half_w(t) + grow
            if lobe:  # each rolled segment swells between its grooves
                w *= 0.85 + 0.24 * math.sin(math.pi * i / steps)
            # shear: outer edge shifted along the spine vs inner, so the
            # segment boundaries wrap diagonally like rolled dough
            ao, xo, yo = spine(min(1.0, t + 0.030))
            ai, xi, yi = spine(max(0.0, t - 0.030))
            outer.append((xo + w * math.cos(ao), yo + w * math.sin(ao)))
            inner.append((xi - w * math.cos(ai), yi - w * math.sin(ai)))
        return outer + inner[::-1]

    def strip(t0, t1, f0, f1):
        top, bot = [], []
        for i in range(25):
            t = t0 + (t1 - t0) * i / 24
            a, x, y = spine(t)
            w = half_w(t)
            top.append((x + f1 * w * math.cos(a), y + f1 * w * math.sin(a)))
            bot.append((x + f0 * w * math.cos(a), y + f0 * w * math.sin(a)))
        return top + bot[::-1]

    ellipse(700, 856, 310, 36, INK, 75)              # ground shadow
    polygon(band(0.0, 1.0, grow=9), CRUST)           # outline silhouette
    polygon(band(0.0, 1.0, grow=2), GOLD_D)          # groove colour
    seg_edges = [0.0, 0.13, 0.28, 0.44, 0.60, 0.76, 0.89, 1.0]
    seg_shades = [GOLD_D, GOLD, (240, 170, 68), (248, 186, 84),
                  (240, 170, 68), GOLD, GOLD_D]
    for i in range(len(seg_edges) - 1):
        t0, t1 = seg_edges[i] + 0.012, seg_edges[i + 1] - 0.012
        polygon(band(t0, t1, lobe=True), seg_shades[i])
        polygon(strip(t0, t1, 0.38, 0.78), GOLD_XL, 100)   # flaky crest
        polygon(strip(t0, t1, -0.98, -0.66), GOLD_D, 110)  # toasted belly
    # flaky layer lines wrapping each segment
    for t in (0.20, 0.36, 0.52, 0.68, 0.83):
        a, x, y = spine(t)
        w = half_w(t)
        for off, col, wd in [(0.0, (172, 104, 46), 5), (0.045, GOLD_XL, 4)]:
            aa, xx, yy = spine(t + off)
            pts = []
            for k in range(9):
                f = -0.62 + 1.34 * k / 8
                bend = 16 * math.sin(math.pi * k / 8)
                pts.append((xx + f * w * math.cos(aa) - bend * math.sin(aa),
                            yy + f * w * math.sin(aa) + bend * math.cos(aa)))
            polyline(pts, wd / 2, col, 210)
    # butter sheen along the crown + melting drip
    polygon(strip(0.34, 0.68, 0.76, 0.95), GOLD_XL, 150)
    ellipse(714, 392, 32, 15, (255, 232, 140), 225, -0.25)
    bezier((722, 402), (730, 432), (720, 454), (725, 476), 13,
           (255, 232, 140), 235)
    circle(725, 482, 10, (255, 232, 140), 235)
    # toasted speckles
    for t, f in [(0.24, 0.2), (0.37, -0.3), (0.47, 0.35), (0.56, -0.15),
                 (0.65, 0.3), (0.78, -0.25), (0.51, -0.55), (0.32, 0.55),
                 (0.71, 0.6), (0.43, -0.6)]:
        a, x, y = spine(t)
        w = half_w(t)
        ellipse(x + f * w * math.cos(a), y + f * w * math.sin(a),
                10, 6, CRUST, 150, a)
    # curled spiral at each pointed tip
    a, x, y = spine(0.035)
    arc(x, y, 20, 20, 0.4, 5.4, 7, CRUST, 200)
    a, x, y = spine(0.965)
    arc(x, y, 20, 20, -2.2, 2.8, 7, CRUST, 200)

    # ---- thick rope harness wrapped round the croissant's body ----
    for tt, wd, col in [(0.200, 24, RED), (0.262, 19, RED_D)]:
        a, x, y = spine(tt)
        w = half_w(tt) + 2
        pts = []
        for k in range(13):
            f = -0.95 + 1.85 * k / 12
            bend = 14 * math.sin(math.pi * k / 12)
            pts.append((x + f * w * math.cos(a) - bend * math.sin(a),
                        y + f * w * math.sin(a) + bend * math.cos(a)))
        polyline(pts, wd / 2, INK)
        polyline(pts, wd / 2 - 3, col)
    circle(523, 602, 23, INK)                        # fat knot at the belly
    circle(523, 602, 18, RED)
    arc(523, 602, 12, 12, 0, math.tau, 4, RED_D)
    # the taut action diagonal, knot -> hamster paws (drawn under paws)
    capsule(515, 610, 308, 694, 16, INK)
    capsule(515, 610, 308, 694, 12, RED)
    capsule(511, 604, 314, 690, 4, (245, 150, 130))
    for k in range(1, 7):                            # rope twist ticks
        t = k / 7
        x = 515 + (308 - 515) * t
        y = 610 + (694 - 610) * t
        capsule(x - 8, y - 9, x + 8, y + 9, 3.5, RED_D, 200)
    # tension ticks flying off the rope
    for tx, ty in [(452, 618), (412, 660)]:
        capsule(tx - 6, ty - 20, tx - 12, ty - 38, 4.5, INK, 160)
        capsule(tx + 14, ty + 16, tx + 26, ty + 30, 4.5, INK, 160)

    # ================= the hamster, leaning back with all its weight ====
    ellipse(196, 862, 168, 28, INK, 80)              # shadow
    for ly, lx in [(640, 34), (700, 22), (760, 36)]:  # strain lines
        capsule(lx, ly, lx + 54, ly - 12, 5, INK, 130)
    # dust + slip streaks where the heels are skidding toward the prize
    for dx, dy, dr in [(330, 838, 24), (366, 820, 17), (306, 862, 18),
                       (392, 846, 13)]:
        circle(dx, dy, dr, CREAM, 185)
        arc(dx, dy, dr, dr, math.pi * 0.9, math.pi * 1.9, 4, WOOD_D, 120)
    for sy in (826, 850, 874):
        capsule(292, sy, 404, sy - 10, 4, WOOD_D, 130)

    # braced legs + big feet dug in, soles toward the croissant
    capsule(176, 756, 252, 826, 30, INK)
    capsule(176, 756, 252, 826, 23, HAM_D)
    capsule(150, 776, 214, 846, 30, INK)
    capsule(150, 776, 214, 846, 23, HAM)
    for fx, fy, fr in [(292, 830, -0.28), (252, 862, -0.14)]:
        ellipse(fx, fy, 60, 28, INK, 255, fr)
        ellipse(fx, fy - 3, 54, 23, HAM_D, 255, fr)
        ellipse(fx + 30, fy - 8, 19, 11, PINK, 255, fr)
        for t in (-13, 2, 17):
            capsule(fx + 40, fy - 14 + t * 0.4, fx + 56, fy - 17 + t * 0.4,
                    3.5, INK, 180)

    # body thrown back ~45 degrees, belly up toward the rope
    circle(82, 796, 24, INK)                         # stubby tail
    circle(82, 796, 18, BELLY)
    ellipse(178, 716, 92, 112, INK, 255, 0.72)
    ellipse(178, 716, 84, 104, HAM, 255, 0.72)
    ellipse(204, 736, 54, 78, BELLY, 255, 0.72)
    ellipse(158, 682, 34, 56, HAM_L, 200, 0.72)

    # thick little arms hauling hand-over-hand on the rope
    polyline([(238, 672), (292, 702), (345, 679)], 21, INK)
    polyline([(238, 672), (292, 702), (345, 679)], 15, HAM_D)
    polyline([(226, 714), (302, 728), (390, 661)], 21, INK)
    polyline([(226, 714), (302, 728), (390, 661)], 15, HAM)
    for px, py in [(345, 679), (390, 661)]:          # paws clamped on rope
        circle(px, py, 24, INK)
        circle(px, py, 19, HAM_L)
        ellipse(px + 4, py + 3, 11, 8, PINK, 255, -0.4)
        for t in (-9, 0, 9):
            capsule(px + 8, py - 12 + t, px + 19, py - 14 + t, 3.5, INK, 200)

    # head, 3/4 turned to the prize, ears folded back with effort
    ellipse(92, 562, 38, 21, INK, 255, -1.05)
    ellipse(92, 562, 31, 15, HAM_D, 255, -1.05)
    ellipse(94, 564, 17, 8, PINK, 255, -1.05)
    ellipse(274, 550, 36, 20, INK, 255, 0.95)
    ellipse(274, 550, 29, 14, HAM_D, 255, 0.95)
    ellipse(272, 552, 16, 8, PINK, 255, 0.95)
    ellipse(184, 612, 102, 90, INK)
    ellipse(184, 612, 94, 82, HAM)
    ellipse(152, 572, 54, 38, HAM_L, 220, -0.3)
    circle(112, 656, 38, INK)                        # bulging cheek pouches
    circle(112, 656, 32, BELLY)
    circle(258, 652, 36, INK)
    circle(258, 652, 30, BELLY)
    ellipse(190, 662, 56, 38, BELLY)                 # muzzle
    capsule(108, 566, 168, 590, 11, INK)             # slanted brows
    capsule(266, 562, 208, 588, 11, INK)
    arc(140, 622, 27, 17, math.pi * 1.08, math.pi * 1.92, 11, INK)
    arc(238, 620, 27, 17, math.pi * 1.08, math.pi * 1.92, 11, INK)
    capsule(110, 612, 90, 600, 7, INK)               # squeeze wrinkles
    capsule(268, 610, 288, 598, 7, INK)
    ellipse(192, 642, 16, 11, PINK_D)                # nose
    ellipse(186, 638, 7, 5, (255, 190, 190))
    rrect(162, 666, 60, 32, 10, INK)                 # gritted teeth
    rrect(167, 671, 50, 22, 7, WHITE)
    capsule(192, 671, 192, 693, 4, INK)
    capsule(167, 682, 217, 682, 3.5, INK)
    ellipse(118, 630, 22, 12, PINK, 170, -0.3)       # blush
    ellipse(256, 628, 22, 12, PINK, 170, 0.3)
    polyline([(184, 536), (172, 554), (192, 566), (180, 584)], 5, PINK_D)

    # sweat flying off + effort ticks
    for dx, dy, dr in [(66, 560, 16), (44, 622, 13), (312, 552, 14),
                       (96, 500, 12), (282, 492, 11)]:
        polygon([(dx, dy - dr * 1.9), (dx - dr, dy + dr * 0.4),
                 (dx + dr, dy + dr * 0.4)], SWEAT_D)
        circle(dx, dy + dr * 0.35, dr, SWEAT_D)
        polygon([(dx, dy - dr * 1.55), (dx - dr * 0.72, dy + dr * 0.35),
                 (dx + dr * 0.72, dy + dr * 0.35)], SWEAT)
        circle(dx, dy + dr * 0.35, dr * 0.72, SWEAT)
        circle(dx - dr * 0.28, dy + dr * 0.1, dr * 0.22, WHITE)
    for a in (-2.3, -1.9, -1.5, -1.1):
        capsule(184 + 118 * math.cos(a), 612 + 104 * math.sin(a),
                184 + 142 * math.cos(a), 612 + 128 * math.sin(a), 5, INK, 150)


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = row0 + 2 * x * 3
            i1 = row1 + 2 * x * 3
            for c in range(3):
                raw.append((buf[i0 + c] + buf[i0 + 3 + c] +
                            buf[i1 + c] + buf[i1 + 3 + c]) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "."
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(encode_png())
    print(path)


if __name__ == "__main__":
    main()
