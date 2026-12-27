#!/usr/bin/env python3
"""Hamster vs Croissant: The Wordless Rescue.

Stdlib-only procedural illustration -> $MAKEFUN_OUTPUT_DIR/entry.png
(1024x1024, no text anywhere). Rendered at 2x supersampling and
box-downsampled for smooth anti-aliased curves.

Scene: one bold wordless gag. A huge, clearly-read hamster wearing
a red gingham napkin bib + harness belt leans its whole body away
from a gigantic golden croissant (fat segmented middle, curled tips),
hauling it across a clean kitchen counter on two taut ropes tied
with a napkin bow. Calm warm backdrop so the pair reads in a
3-second thumbnail.
"""
import math
import os
import random
import struct
import zlib

S = 1024          # output size
SS = 2            # supersampling factor
W = S * SS        # canvas size
random.seed(2709)

buf = bytearray(W * W * 3)
_tables = {}


def _table(src, alpha):
    key = (src, alpha)
    t = _tables.get(key)
    if t is None:
        inv = 255 - alpha
        t = bytes((src * alpha + i * inv) // 255 for i in range(256))
        _tables[key] = t
    return t


def span(y, x0, x1, color, alpha=255):
    """Fill horizontal span [x0, x1) on canvas row y."""
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    width = x1 - x0
    base = (y * W + x0) * 3
    if alpha >= 255:
        buf[base:base + width * 3] = bytes(color) * width
    elif alpha > 0:
        for ch in range(3):
            start = base + ch
            end = start + width * 3
            seg = bytes(buf[start:end:3])
            buf[start:end:3] = seg.translate(_table(color[ch], alpha))


def ellipse(cx, cy, rx, ry, color, alpha=255, rot=0.0):
    """Filled ellipse; coords in output (1024) space, rot in degrees."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    th = math.radians(rot)
    c, s = math.cos(th), math.sin(th)
    ex = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    ey = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    A = (c / rx) ** 2 + (s / ry) ** 2
    for yy in range(int(cy - ey), int(cy + ey) + 1):
        dy = yy - cy
        B = 2.0 * dy * c * s * (1.0 / rx ** 2 - 1.0 / ry ** 2)
        C = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1.0
        disc = B * B - 4.0 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        x0 = int(cx + (-B - root) / (2.0 * A))
        x1 = int(cx + (-B + root) / (2.0 * A)) + 1
        span(yy, x0, x1, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def poly_spans(points):
    """Yield (canvas_y, x0, x1) scanline spans for a polygon (1024 space)."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(max(0, int(min(ys))), min(W, int(max(ys)) + 1)):
        yc = yy + 0.5
        nodes = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            yield yy, int(nodes[i]), int(nodes[i + 1]) + 1


def poly(points, color, alpha=255):
    for yy, x0, x1 in poly_spans(points):
        span(yy, x0, x1, color, alpha)


def poly_gingham(points, cell, c1, c2):
    """Checkerboard-filled polygon (napkin cloth)."""
    cell_px = int(cell * SS)
    for yy, x0, x1 in poly_spans(points):
        row_par = (yy // cell_px) % 2
        x = x0
        while x < x1:
            par = (x // cell_px) % 2
            nxt = min(x1, (x // cell_px + 1) * cell_px)
            span(yy, x, nxt, c1 if par == row_par else c2)
            x = nxt


def seg(p, q, width, color, alpha=255):
    """Thick straight segment with round caps."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
    poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
          (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], color, alpha)
    circle(p[0], p[1], width / 2.0, color, alpha)
    circle(q[0], q[1], width / 2.0, color, alpha)


def line(points, width, color, alpha=255, closed=False):
    pts = list(points) + ([points[0]] if closed else [])
    for p, q in zip(pts, pts[1:]):
        seg(p, q, width, color, alpha)


def bezier(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        out.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
        ))
    return out


def arc(cx, cy, rx, ry, a0, a1, n=36):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def vgrad(y0, y1, top, bottom):
    for yy in range(int(y0 * SS), int(y1 * SS)):
        t = (yy / SS - y0) / max(1.0, y1 - y0)
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        span(yy, 0, W, col)


def outlined_ellipse(cx, cy, rx, ry, color, outline, ow=5.0, rot=0.0, alpha=255):
    ellipse(cx, cy, rx + ow, ry + ow, outline, alpha, rot)
    ellipse(cx, cy, rx, ry, color, alpha, rot)


# ---------------------------------------------------------------- palette
INK = (89, 51, 26)
CREAM = (255, 243, 220)
FUR = (238, 145, 62)
FUR_DARK = (205, 108, 40)
FUR_LIGHT = (250, 183, 106)
BELLY = (255, 238, 205)
PINK = (244, 139, 152)
RED = (199, 62, 52)
RED_DARK = (158, 42, 38)
ROPE = (176, 128, 74)
ROPE_DARK = (128, 88, 46)


def background():
    vgrad(0, 760, (250, 226, 190), (243, 205, 158))          # warm wall
    # soft morning glow behind the croissant, no outline
    circle(812, 238, 190, (255, 240, 200), 46)
    # sage backsplash band
    vgrad(600, 762, (158, 182, 160), (138, 166, 144))
    for x in range(0, 1025, 128):
        seg((x, 604), (x, 758), 4, (120, 148, 126), 110)
    seg((0, 681), (1024, 681), 4, (120, 148, 126), 110)
    seg((0, 600), (1024, 600), 7, (196, 160, 112))
    # wooden counter
    vgrad(762, 1024, (196, 132, 76), (150, 94, 50))
    seg((0, 762), (1024, 762), 8, (116, 72, 38))
    for y, a in ((838, 90), (922, 80)):
        seg((0, y), (1024, y - 14), 5, (124, 78, 42), a)
    # counter front edge: darker face below, gives the surface depth
    vgrad(938, 1024, (138, 86, 46), (112, 66, 34))
    seg((0, 938), (1024, 938), 7, (96, 58, 30))
    seg((0, 946), (1024, 946), 4, (210, 154, 96), 120)
    for _ in range(26):                                       # wood grain
        x = random.uniform(0, 980)
        y = random.uniform(790, 1000)
        ln = random.uniform(50, 170)
        line(bezier((x, y), (x + ln * .3, y - 4), (x + ln * .7, y + 4), (x + ln, y)),
             3, (128, 80, 44), 55)
    # (no vignette: corner washes read as stray shapes at thumbnail size)


def shadows_and_trail():
    ellipse(720, 778, 320, 40, (90, 52, 24), 90)              # croissant shadow
    ellipse(720, 774, 260, 30, (90, 52, 24), 70)
    ellipse(250, 902, 230, 34, (90, 52, 24), 90)              # hamster shadow
    # skid marks + crumb trail behind (to the right of) the croissant
    for dy in (0, 26):
        line(bezier((760, 786 + dy), (860, 778 + dy), (940, 790 + dy), (1010, 782 + dy)),
             7, (120, 76, 40), 70)
    for _ in range(20):
        x = random.uniform(720, 1010)
        y = 782 + random.gauss(0, 13) + (x - 720) * 0.03
        r = random.uniform(2.5, 6)
        circle(x, y, r, (226, 160, 78))
        circle(x - r * .3, y - r * .3, r * .45, (250, 205, 130))


def croissant():
    """Giant croissant, classic icon shape: fat segmented middle,
    overlapping oval segments tapering to curled pointed tips,
    resting on the counter. Returns segment list; [1] is the
    left segment the ropes tie to."""
    # silhouette first so gaps between segments never show background
    silhouette = (bezier((444, 656), (496, 492), (608, 398), (728, 394), 20)
                  + bezier((728, 394), (852, 398), (964, 494), (1004, 642), 20)
                  + bezier((1004, 642), (954, 744), (848, 778), (728, 778), 20)
                  + bezier((728, 778), (604, 778), (498, 750), (444, 656), 20))
    poly(silhouette, (206, 116, 34))
    line(silhouette, 7, (122, 68, 22), 255, closed=True)
    placed = [  # x, y, rx, ry, rot, gold  (tips -> centre draw order below)
        (500, 626, 76, 106, 30, (220, 132, 40)),
        (600, 600, 114, 154, 16, (234, 148, 48)),
        (728, 590, 148, 188, 0, (246, 164, 56)),
        (854, 600, 114, 154, -16, (234, 148, 48)),
        (952, 626, 76, 106, -30, (220, 132, 40)),
    ]
    # curled pointed tips first, so segment bases cover their roots
    for (x, y, lrx, lry, rot, _), flip in ((placed[0], -1), (placed[4], 1)):
        tip = (bezier((x + flip * 6, y - 84), (x + flip * 72, y - 52),
                      (x + flip * 98, y + 2), (x + flip * 88, y + 34), 14)
               + bezier((x + flip * 88, y + 34), (x + flip * 48, y + 58),
                        (x + flip * 8, y + 66), (x - flip * 30, y + 44), 14))
        poly(tip, (212, 124, 38))
        line(tip, 6, (122, 68, 22), 255, closed=True)
    order = [0, 4, 1, 3, 2]
    for idx in order:
        x, y, lrx, lry, rot, gold = placed[idx]
        outlined_ellipse(x, y, lrx, lry, gold, (122, 68, 22), 5.5, rot)
        # baked shadow low on the lobe, buttery highlight high-left
        ellipse(x + lrx * .08, y + lry * .64, lrx * .76, lry * .30,
                (170, 90, 26), 45, rot)
        ellipse(x - lrx * .20, y - lry * .50, lrx * .48, lry * .20,
                (255, 216, 138), 52, rot)
        ellipse(x - lrx * .32, y - lry * .60, lrx * .22, lry * .09,
                (255, 240, 190), 65, rot)
        # toasted speckles
        for _ in range(16):
            a = random.uniform(0, 2 * math.pi)
            d = math.sqrt(random.uniform(0, 0.72))
            px = x + lrx * d * math.cos(a)
            py = y + lry * d * math.sin(a)
            circle(px, py, random.uniform(2.5, 5.5), (168, 94, 32), 110)
    # buttery top light + baked base
    ellipse(728, 472, 200, 56, (255, 224, 150), 45)
    ellipse(728, 750, 250, 40, (150, 82, 28), 42)
    return placed


def ropes(knot):
    """Two taut harness ropes from the croissant knot to the hamster."""
    for target in ((428, 598), (362, 682)):
        line([knot, target], 19, ROPE_DARK)
        line([knot, target], 12, ROPE)
        # twist dashes
        for i in range(1, 9):
            t = i / 9
            px = knot[0] + (target[0] - knot[0]) * t
            py = knot[1] + (target[1] - knot[1]) * t
            seg((px - 7, py - 7), (px + 7, py + 7), 4, ROPE_DARK, 170)
    # red napkin bow tied at the knot
    kx, ky = knot
    for flip in (-1, 1):
        wing = [(kx, ky), (kx + flip * 46, ky - 28), (kx + flip * 50, ky + 14)]
        poly(wing, RED)
        line(wing, 5, RED_DARK, 255, closed=True)
    circle(kx, ky, 15, RED_DARK)
    circle(kx - 5, ky - 5, 6, (232, 110, 96))


def hamster():
    # tail puff + feet planted, slipping
    outlined_ellipse(118, 796, 40, 40, CREAM, INK, 5)
    # stubby legs connecting body to feet
    for lx, ly, rot in ((178, 846, 24), (322, 852, -16)):
        outlined_ellipse(lx, ly, 44, 58, FUR, INK, 5, rot)
    for fx, fy, rot in ((158, 884, -12), (338, 892, 6)):
        outlined_ellipse(fx, fy, 72, 31, FUR_DARK, INK, 5, rot)
        ellipse(fx + 26, fy + 4, 34, 17, (250, 196, 150), 220, rot)
        for toe in (-18, 8):
            seg((fx + 52, fy + toe), (fx + 70, fy + toe + 4), 4, INK, 160)
    # slip arcs + dust at the feet
    for cx0 in (120, 300):
        line(arc(cx0, 902, 66, 20, 200, 335, 20), 5, (110, 68, 36), 130)
    for dx, dy, r in ((84, 858, 20), (116, 838, 14), (398, 862, 16), (428, 842, 11)):
        circle(dx, dy, r, (255, 240, 214), 55)

    # body leaning hard away from the load
    outlined_ellipse(252, 688, 148, 162, FUR, INK, 6, -18)
    ellipse(196, 640, 104, 128, FUR_LIGHT, 110, -18)          # lit side
    ellipse(312, 742, 92, 112, BELLY, 255, -14)               # belly
    ellipse(340, 770, 58, 74, (250, 222, 182), 160, -14)
    # red harness belt hugging the waist curve
    belt = (bezier((106, 682), (240, 656), (332, 658), (392, 682), 16)
            + bezier((396, 728), (318, 714), (232, 730), (118, 746), 16))
    poly(belt, RED)
    line(belt, 6, RED_DARK, 255, closed=True)
    # redraw the body's left outline over the belt end so it wraps
    ca, sa = math.cos(math.radians(-18)), math.sin(math.radians(-18))
    edge = []
    for i in range(25):
        t = math.radians(128 + 104 * i / 24)
        ex, ey = 152 * math.cos(t), 166 * math.sin(t)
        edge.append((252 + ex * ca - ey * sa, 688 + ex * sa + ey * ca))
    line(edge, 6, INK)
    circle(370, 690, 15, (240, 196, 92))                      # brass ring
    circle(370, 690, 8, RED_DARK)
    # gingham napkin bib tucked at the neck: dressed for dinner,
    # hauling the main course home himself (the freshness gag)
    bib = (bezier((196, 606), (252, 632), (316, 632), (356, 604), 14)
           + bezier((356, 604), (340, 668), (306, 700), (272, 706), 14)
           + bezier((272, 706), (232, 696), (204, 656), (196, 606), 14))
    poly_gingham(bib, 20, (214, 74, 62), (250, 226, 205))
    line(bib, 5, RED_DARK, 255, closed=True)

    # arms reaching back, gripping the ropes
    for shoulder, paw in (((352, 636), (428, 598)), ((338, 700), (404, 668))):
        line([shoulder, paw], 56, INK)
        line([shoulder, paw], 44, FUR)
        outlined_ellipse(paw[0], paw[1], 34, 30, FUR_LIGHT, INK, 5)
        for f in (-14, 0, 14):
            seg((paw[0] - 6, paw[1] + f), (paw[0] + 20, paw[1] + f - 4), 4, INK, 170)

    # ears behind the head
    for ex, ey, r in ((140, 372, 60), (376, 362, 56)):
        outlined_ellipse(ex, ey, r, r, FUR, INK, 6)
        circle(ex, ey, r * .55, PINK)
        circle(ex - 6, ey - 8, r * .30, (250, 184, 190))

    # big head, face turned back toward the croissant
    outlined_ellipse(256, 482, 158, 142, FUR, INK, 6, -6)
    ellipse(196, 428, 104, 84, FUR_LIGHT, 120, -10)
    # small fur tuft
    tuft = [(238, 352), (252, 326), (264, 348), (282, 330), (288, 354), (262, 362)]
    poly(tuft, FUR)
    # stuffed cheek pouches
    outlined_ellipse(158, 552, 76, 62, (250, 196, 130), INK, 5, 8)
    outlined_ellipse(366, 546, 78, 64, (250, 196, 130), INK, 5, -8)
    ellipse(150, 566, 40, 26, PINK, 105, 8)                   # blush
    ellipse(376, 560, 40, 26, PINK, 105, -8)
    # muzzle + nose + gritted tooth
    ellipse(272, 562, 88, 62, BELLY)
    outlined_ellipse(292, 534, 24, 16, (226, 96, 116), INK, 4)
    circle(284, 528, 7, (255, 196, 204))
    # clenched-teeth grimace of effort
    teeth = [(246, 584), (302, 584), (306, 602), (298, 616), (252, 616), (242, 602)]
    poly(teeth, (255, 255, 250))
    line(teeth, 5, INK, 255, closed=True)
    seg((248, 600), (302, 600), 4, INK, 190)
    for tx in (264, 282):
        seg((tx, 586), (tx, 614), 4, INK, 190)
    # whiskers
    for wy, tilt in ((540, -8), (562, 2), (584, 12)):
        seg((348, wy), (428, wy + tilt), 4, (120, 80, 50), 170)
        seg((196, wy), (122, wy + tilt), 4, (120, 80, 50), 170)
    # eyes straining back at the load + determined brows
    for ex, ey in ((196, 472), (336, 464)):
        outlined_ellipse(ex, ey, 36, 42, (255, 255, 252), INK, 5)
        circle(ex + 15, ey + 2, 19, (46, 28, 18))
        circle(ex + 21, ey - 8, 7, (255, 255, 255))
        circle(ex + 9, ey + 10, 4, (255, 255, 255), 220)
    line([(146, 410), (238, 438)], 13, INK)
    line([(392, 404), (306, 434)], 13, INK)
    # sweat drops flying
    for sx, sy, r in ((84, 440, 17), (58, 534, 13), (428, 420, 12)):
        poly([(sx, sy - r * 1.7), (sx + r * .8, sy + r * .5), (sx - r * .8, sy + r * .5)],
             (110, 196, 232))
        circle(sx, sy + r * .35, r * .78, (110, 196, 232))
        circle(sx - r * .3, sy, r * .28, (220, 244, 255))


def foreground_crumbs():
    for _ in range(16):
        x = random.uniform(430, 1000)
        y = random.uniform(856, 922)
        r = random.uniform(3, 7)
        circle(x, y, r, (222, 154, 74), 200)
        circle(x - r * .3, y - r * .3, r * .45, (248, 200, 126), 200)


def downsample_and_write(path):
    raw = bytearray()
    for y in range(S):
        raw.append(0)
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(S):
            i = row0 + 6 * x
            j = row1 + 6 * x
            raw.append((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) // 4)
            raw.append((buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) // 4)
            raw.append((buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", S, S, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    background()
    shadows_and_trail()
    placed = croissant()
    knot = (placed[1][0] - 62, placed[1][1] - 6)
    ropes(knot)
    hamster()
    foreground_crumbs()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    downsample_and_write(path)
    print(path)


if __name__ == "__main__":
    main()
