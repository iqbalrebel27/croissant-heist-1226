#!/usr/bin/env python3
"""The Great Croissant Heist - wordless comedy, pure stdlib rasterizer.

A tiny hamster drags an enormous croissant across a cozy kitchen counter.
Rendered at 2x supersampling with hand-rolled primitives, written as a
1024x1024 PNG via zlib/struct only. No text anywhere in the picture.
"""
import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersampling factor
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

# ---------- palette ----------
INK      = (74, 42, 28)     # warm brown outline
CREAM    = (250, 238, 214)
WALL     = (246, 226, 190)
WALL2    = (238, 205, 158)
TEAL     = (43, 122, 118)
TEAL_D   = (28, 84, 86)
TEAL_L   = (126, 190, 178)
SKY      = (196, 230, 226)
SUN      = (255, 214, 110)
WOOD     = (176, 112, 62)
WOOD_D   = (138, 82, 42)
WOOD_L   = (205, 146, 88)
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
    # capsules already have round caps; stamping every joint would bead
    # translucent lines darker at each point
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
    # ---- wall: warm morning gradient ----
    for y in range(0, 660, 4):
        rect(0, y, W, 4, lerp(WALL, WALL2, y / 660))
    # teal tile backsplash
    rect(0, 452, W, 208, TEAL)
    for ty in range(452, 660, 52):
        rect(0, ty, W, 4, TEAL_D)
    for row in range(4):
        off = 64 if row % 2 else 0
        for tx in range(off, W, 128):
            rect(tx, 452 + row * 52, 4, 52, TEAL_D)
    rect(0, 452, W, 208, TEAL_L, 26)
    rect(0, 444, W, 10, TEAL_D)

    # ---- window, top right, with a small lurking silhouette ----
    rrect(688, 44, 296, 330, 26, TEAL_D)
    rrect(706, 62, 260, 294, 18, SKY)
    circle(896, 140, 44, SUN)
    circle(896, 140, 60, SUN, 60)
    polygon([(706, 356), (706, 308), (790, 272), (880, 308),
             (966, 282), (966, 356)], TEAL_L, 170)  # distant hills, clipped
    polygon([(706, 356), (800, 312), (900, 340), (966, 318),
             (966, 356)], TEAL, 150)
    rect(828, 62, 10, 294, TEAL_D)                   # muntins
    rect(706, 200, 260, 10, TEAL_D)
    # cat: just ears + crown of head over the sill, eyes fixed on the prize
    ellipse(766, 360, 52, 34, (38, 58, 62))
    polygon([(726, 346), (716, 292), (758, 328)], (38, 58, 62))
    polygon([(806, 346), (818, 292), (776, 328)], (38, 58, 62))
    polygon([(730, 336), (726, 308), (748, 328)], PINK_D)
    polygon([(802, 336), (808, 308), (786, 328)], PINK_D)
    circle(748, 350, 6, SUN)
    circle(786, 350, 6, SUN)
    rrect(676, 368, 320, 22, 8, WOOD_D)              # sill
    rrect(676, 368, 320, 9, 4, WOOD_L)

    # morning light shaft
    polygon([(706, 90), (966, 90), (560, 760), (180, 760)], SUN, 34)
    polygon([(760, 90), (880, 90), (430, 760), (300, 760)], SUN, 30)

    # ---- shelf with jars, top left (kept clear of the action) ----
    rrect(52, 196, 300, 16, 6, WOOD_D)
    rrect(52, 196, 300, 6, 3, WOOD_L)
    for jx, jc, jh in [(78, RED, 74), (150, GOLD, 96), (232, TEAL, 66)]:
        rrect(jx, 196 - jh, 56, jh, 12, jc)
        rrect(jx + 6, 196 - jh + 10, 13, jh - 26, 6, WHITE, 90)
        rrect(jx - 3, 196 - jh - 14, 62, 16, 6, INK)
    # hanging ladle + whisk silhouettes
    capsule(452, 70, 452, 150, 5, INK)
    ellipse(452, 176, 24, 30, TEAL_D)
    ellipse(452, 170, 16, 21, TEAL_L)
    capsule(522, 70, 522, 128, 5, INK)
    for dx in (-18, -9, 0, 9, 18):
        bezier((522, 128), (522 + dx * 1.6, 168), (522 + dx * 1.6, 196),
               (522, 218), 3.5, TEAL_D)
    rect(430, 58, 140, 10, WOOD_D)

    # ---- counter ----
    for y in range(660, H, 4):
        rect(0, y, W, 4, lerp(WOOD_L, WOOD_D, (y - 660) / 364))
    rect(0, 660, W, 12, WOOD_D)
    rect(0, 672, W, 5, (226, 170, 110))
    for py in (756, 852, 948):                       # plank seams
        capsule(-10, py, W + 10, py - 14, 3, WOOD_D, 150)
    for gx, gy, gl in [(120, 720, 150), (560, 716, 190), (830, 800, 150),
                       (180, 900, 170), (700, 920, 200), (420, 800, 120)]:
        arc(gx, gy, gl, 16, math.pi * 1.08, math.pi * 1.92, 3, WOOD_D, 90)

    # empty plate in the foreground + crumb trail to the croissant
    ellipse(512, 946, 150, 40, INK, 70)
    ellipse(512, 934, 148, 42, TEAL_D)
    ellipse(512, 930, 140, 38, WHITE)
    ellipse(512, 930, 104, 26, (238, 228, 204))
    ellipse(512, 928, 96, 22, WHITE)
    crumbs = [(560, 896, 9), (604, 868, 7), (646, 842, 10), (700, 822, 7),
              (752, 806, 9), (806, 792, 6), (470, 902, 6), (620, 902, 6),
              (716, 866, 6), (840, 820, 8), (428, 872, 7), (660, 790, 6)]
    for cx, cy, r in crumbs:
        circle(cx, cy + 3, r, INK, 70)
        circle(cx, cy, r, GOLD_D)
        circle(cx - r * 0.3, cy - r * 0.3, r * 0.45, GOLD_L)

    # checkered cloth being dragged under the croissant, bunched at left
    cloth = [(446, 706), (620, 698), (800, 704), (944, 700),
             (972, 754), (880, 772), (760, 762), (640, 774),
             (520, 764), (420, 772), (428, 734)]
    polygon(cloth, TEAL)
    for i in range(8):
        x = 470 + i * 64
        polygon([(x, 704), (x + 30, 703), (x + 22, 768), (x - 8, 769)],
                WHITE, 95)
    polyline(cloth + [cloth[0]], 4, TEAL_D)
    ellipse(448, 728, 48, 30, TEAL, 255, -0.5)       # bunched fold
    arc(448, 728, 36, 20, 0.2, 2.8, 5, TEAL_D, 200, -0.5)
    arc(452, 720, 24, 13, 0.4, 2.6, 4, WHITE, 140, -0.5)

    # ================= the enormous croissant =================
    ellipse(675, 764, 300, 40, INK, 80)              # shadow
    # Crescent built along a curved spine: fat crown, tips tapering down.
    # Segments are bands wrapped around the spine, like real rolled dough.
    CCX, CCY, CR = 675, 909, 360

    def spine(t):
        a = math.radians(-142.5 + 105 * t)
        return a, CCX + CR * math.cos(a), CCY + CR * math.sin(a)

    def half_w(t):
        return 12 + 106 * (math.sin(math.pi * t) ** 0.65)

    def band(t0, t1, grow=0.0, shrink=1.0, bulge=0.0):
        # outer edge follows the crown; inner edge hangs 25% deeper so the
        # belly rests on the cloth instead of arching like a bridge
        outer, inner = [], []
        steps = 26
        for i in range(steps + 1):
            t = t0 + (t1 - t0) * i / steps
            a, x, y = spine(t)
            w = half_w(t) * shrink + grow
            if bulge:
                w *= 1 + bulge * math.sin(math.pi * i / steps)
            outer.append((x + w * math.cos(a), y + w * math.sin(a)))
            inner.append((x - w * 1.25 * math.cos(a),
                          y - w * 1.25 * math.sin(a)))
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

    polygon(band(0.0, 1.0, grow=8), CRUST)           # outline silhouette
    polygon(band(0.0, 1.0, grow=1), GOLD_D)          # groove colour between
    seg_edges = [0.0, 0.13, 0.27, 0.41, 0.59, 0.73, 0.87, 1.0]
    seg_shades = [GOLD_D, GOLD, (238, 166, 64), GOLD_L,
                  (238, 166, 64), GOLD, GOLD_D]
    for i in range(len(seg_edges) - 1):
        t0, t1 = seg_edges[i] + 0.010, seg_edges[i + 1] - 0.010
        polygon(band(t0, t1, shrink=0.97, bulge=0.055), seg_shades[i])
        # pale flaky crest + toasted underside as flat bands (no beading)
        polygon(strip(t0, t1, 0.34, 0.74), GOLD_XL, 105)
        polygon(strip(t0, t1, -1.18, -0.82), GOLD_D, 105)
    # flake strokes across segments, following the wrap direction
    for t in (0.20, 0.34, 0.50, 0.66, 0.80):
        a, x, y = spine(t)
        w = half_w(t)
        pts = []
        for k in range(9):
            f = -0.55 + 1.25 * k / 8
            bend = 14 * math.sin(math.pi * k / 8)
            tx, ty = -math.sin(a), math.cos(a)
            pts.append((x + f * w * math.cos(a) + bend * tx,
                        y + f * w * math.sin(a) + bend * ty))
        polyline(pts, 4, (172, 104, 46))
    # glossy butter sheen along the crown + one melting drip
    polygon(strip(0.30, 0.70, 0.74, 0.93), GOLD_XL, 140)
    ellipse(742, 442, 30, 15, (255, 232, 140), 220, -0.3)
    bezier((748, 450), (756, 482), (746, 506), (750, 530), 13,
           (255, 232, 140), 230)
    circle(750, 536, 10, (255, 232, 140), 230)
    # toasted speckles scattered along the spine
    for t, f in [(0.24, 0.2), (0.36, -0.3), (0.46, 0.35), (0.55, -0.15),
                 (0.64, 0.3), (0.76, -0.25), (0.50, -0.55), (0.31, 0.55),
                 (0.69, 0.6), (0.42, -0.6)]:
        a, x, y = spine(t)
        w = half_w(t)
        ellipse(x + f * w * math.cos(a), y + f * w * math.sin(a),
                9, 5, CRUST, 150, a)
    # curled spiral at each tip
    arc(394, 692, 19, 19, 0.6, 5.2, 6, CRUST, 190)
    arc(956, 692, 19, 19, -2.0, 2.6, 6, CRUST, 190)

    # ---- rope: tied round the left tip, pulled taut to the hamster ----
    # strap bands wrapped across the tip segment (front face only)
    for tt, wd, col in [(0.052, 16, RED), (0.088, 11, (176, 44, 38))]:
        a, x, y = spine(tt)
        w = half_w(tt)
        pts = []
        for k in range(13):
            f = -1.18 + 2.10 * k / 12
            bend = 10 * math.sin(math.pi * k / 12)
            pts.append((x + f * w * math.cos(a) - bend * math.sin(a),
                        y + f * w * math.sin(a) + bend * math.cos(a)))
        polyline(pts, wd / 2, col)
    circle(372, 682, 16, RED)                        # knot
    arc(372, 682, 16, 16, 0, math.tau, 4, (150, 36, 30))
    bezier((372, 682), (348, 644), (322, 632), (308, 646), 9, RED)   # loose end
    # two taut strands = the action diagonal
    capsule(366, 694, 338, 746, 7, RED)
    capsule(378, 700, 352, 762, 7, (176, 44, 38))
    capsule(366, 694, 338, 746, 2.5, (245, 150, 130))
    # tension ticks along the rope
    for tx, ty in [(346, 708), (358, 726)]:
        capsule(tx - 16, ty - 8, tx - 30, ty - 16, 4, INK, 160)
        capsule(tx + 8, ty + 14, tx + 4, ty + 30, 4, INK, 160)

    # ================= the hamster =================
    ellipse(238, 912, 150, 30, INK, 80)              # shadow
    # backward strain lines: the whole body is hauling away from the prize
    for ly, lx in [(742, 66), (792, 48), (842, 62)]:
        capsule(lx, ly, lx + 52, ly - 14, 5, INK, 130)
    # dust puffs at slipping feet
    for dx, dy, dr in [(318, 896, 26), (356, 878, 19), (292, 918, 20),
                       (382, 902, 14)]:
        circle(dx, dy, dr, CREAM, 190)
        arc(dx, dy, dr, dr, math.pi * 0.9, math.pi * 1.9, 4, WOOD_D, 120)
    # slip streaks on the counter
    for sy in (884, 906, 928):
        capsule(300, sy, 408, sy - 8, 4, WOOD_D, 130)

    # body leaning back ~45 degrees, away from the prize
    ellipse(238, 808, 102, 120, INK, 255, 0.95)
    ellipse(238, 808, 94, 112, HAM, 255, 0.95)
    ellipse(216, 832, 60, 82, BELLY, 255, 0.95)
    ellipse(192, 784, 38, 60, HAM_L, 200, 0.95)
    # stubby tail
    circle(142, 884, 24, INK)
    circle(142, 884, 18, BELLY)
    # braced feet overlapping the body, soles slipping toward the viewer
    for fx, fy, fr in [(288, 896, 0.30), (216, 914, -0.12)]:
        ellipse(fx, fy, 52, 27, INK, 255, fr)
        ellipse(fx, fy - 3, 46, 22, HAM_D, 255, fr)
        ellipse(fx + 24, fy - 6, 17, 10, PINK, 255, fr)
        for t in (-14, 2, 18):
            capsule(fx + 34, fy - 12 + t * 0.4, fx + 48, fy - 14 + t * 0.4,
                    3.5, INK, 180)
    # arms stretched to the rope, elbows bent, paws gripping below the cheek
    polyline([(288, 792), (320, 790), (338, 748)], 19, INK)
    polyline([(288, 792), (320, 790), (338, 748)], 13, HAM)
    polyline([(304, 826), (338, 812), (352, 764)], 19, INK)
    polyline([(304, 826), (338, 812), (352, 764)], 13, HAM_D)
    circle(338, 748, 21, INK)
    circle(338, 748, 16, PINK)
    circle(352, 764, 21, INK)
    circle(352, 764, 16, PINK)
    for px, py in [(338, 748), (352, 764)]:
        arc(px, py, 11, 11, -0.6, 2.2, 3.5, PINK_D)

    # head: big and readable even at thumbnail size
    # folded-back ears
    ellipse(128, 596, 40, 26, INK, 255, -0.8)
    ellipse(128, 596, 33, 20, HAM_D, 255, -0.8)
    ellipse(130, 598, 19, 11, PINK, 255, -0.8)
    ellipse(300, 588, 40, 26, INK, 255, 0.8)
    ellipse(300, 588, 33, 20, HAM_D, 255, 0.8)
    ellipse(298, 590, 19, 11, PINK, 255, 0.8)
    ellipse(214, 678, 118, 104, INK)
    ellipse(214, 678, 110, 96, HAM)
    ellipse(178, 632, 62, 44, HAM_L, 220, -0.3)
    # bulging cheek pouches
    circle(136, 728, 40, INK)
    circle(136, 728, 34, BELLY)
    circle(292, 728, 40, INK)
    circle(292, 728, 34, BELLY)
    ellipse(214, 736, 62, 42, BELLY)                 # muzzle
    # determined squint: slanted brows + squeezed eyes below them
    capsule(122, 622, 188, 648, 11, INK)
    capsule(306, 622, 240, 648, 11, INK)
    arc(156, 688, 29, 19, math.pi * 1.08, math.pi * 1.92, 11, INK)
    arc(272, 688, 29, 19, math.pi * 1.08, math.pi * 1.92, 11, INK)
    capsule(126, 676, 104, 664, 7, INK)              # squeeze wrinkles
    capsule(302, 676, 324, 664, 7, INK)
    # nose + gritted teeth
    ellipse(214, 716, 17, 12, PINK_D)
    ellipse(208, 712, 7, 5, (255, 190, 190))
    rrect(182, 742, 64, 34, 10, INK)
    rrect(187, 747, 54, 24, 7, WHITE)
    capsule(214, 747, 214, 771, 4, INK)
    capsule(187, 759, 241, 759, 3.5, INK)
    # blush + strain vein
    ellipse(140, 700, 24, 13, PINK, 170, -0.3)
    ellipse(288, 700, 24, 13, PINK, 170, 0.3)
    polyline([(214, 596), (202, 614), (222, 626), (210, 644)], 5, PINK_D)

    # sweat drops flying off
    for dx, dy, dr, flip in [(84, 612, 17, -1), (58, 676, 13, -1),
                             (344, 612, 14, 1), (112, 548, 12, -1)]:
        polygon([(dx, dy - dr * 1.9), (dx - dr, dy + dr * 0.4),
                 (dx + dr, dy + dr * 0.4)], SWEAT_D)
        circle(dx, dy + dr * 0.35, dr, SWEAT_D)
        polygon([(dx, dy - dr * 1.55), (dx - dr * 0.72, dy + dr * 0.35),
                 (dx + dr * 0.72, dy + dr * 0.35)], SWEAT)
        circle(dx, dy + dr * 0.35, dr * 0.72, SWEAT)
        circle(dx - dr * 0.28, dy + dr * 0.1, dr * 0.22, WHITE)
    # short effort ticks above the head only (side ticks read as whiskers)
    for a in (-2.25, -1.85, -1.45, -1.05):
        x1 = 214 + 132 * math.cos(a)
        y1 = 678 + 118 * math.sin(a)
        x2 = 214 + 156 * math.cos(a)
        y2 = 678 + 142 * math.sin(a)
        capsule(x1, y1, x2, y2, 5, INK, 150)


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
