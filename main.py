#!/usr/bin/env python3
"""The Fridge at 3 A.M. - The Great Escape.

One deterministic 1024x1024 PNG, drawn with the standard library only.
No Pillow, no assets, no randomness: a tiny scanline rasterizer renders
at 2x and box-downsamples, then zlib writes the PNG.

The joke: at 3:00 sharp the food stages a prison break. An egg with a
backpack climbs a ladder of linked sausages toward the vent, a cheese
wedge strains to hold the ladder steady, a carrot keeps lookout with a
flashlight, a strawberry already at the vent hauls the rope, and a
tomato queues below with its suitcase - next in line to escape before
anyone gets eaten.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor for clean edges
W = H = 1024
CW, CH = W * SS, H * SS

# palette ---------------------------------------------------------------
INK = (24, 28, 44)          # outlines / pupils
NIGHT = (10, 14, 34)        # outside the fridge
STEEL = (203, 216, 222)     # fridge frame
STEEL_D = (148, 168, 178)
WALL_T = (38, 74, 102)      # fridge interior, top
WALL_B = (16, 38, 62)       # fridge interior, bottom
GLASS = (150, 205, 222)
BULB = (255, 224, 130)
CREAM = (255, 246, 220)
EGG = (255, 251, 240)
YOLK = (255, 176, 32)
PACK = (216, 52, 64)
SAUSAGE = (196, 84, 62)
SAUSAGE_D = (150, 52, 40)
CHEESE = (255, 196, 48)
CHEESE_D = (232, 152, 24)
CARROT = (244, 124, 32)
LEAF = (64, 176, 84)
BERRY = (226, 44, 66)
TOMATO = (232, 62, 48)
ROPE = (238, 220, 180)
BLUSH = (255, 150, 140)
SHADOW = (6, 18, 34)


class Canvas:
    def __init__(self):
        self.buf = bytearray(CW * CH * 3)

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        row = y * CW * 3
        r, g, b = color
        if alpha >= 255:
            seg = bytes((r, g, b)) * (x1 - x0 + 1)
            self.buf[row + x0 * 3: row + (x1 + 1) * 3] = seg
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            buf = self.buf
            for x in range(x0, x1 + 1):
                i = row + x * 3
                buf[i] = int(r * a + buf[i] * ia)
                buf[i + 1] = int(g * a + buf[i + 1] * ia)
                buf[i + 2] = int(b * a + buf[i + 2] * ia)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        # inclusive logical coords -> SS canvas pixels per logical pixel
        for y in range(int(y0 * SS), int((y1 + 1) * SS)):
            self.span(y, int(x0 * SS), int((x1 + 1) * SS) - 1,
                      color, alpha)

    def rrect(self, x0, y0, x1, y1, rad, color, alpha=255):
        for yy in range(int(y0), int(y1) + 1):
            dy = 0
            if yy < y0 + rad:
                dy = (y0 + rad) - yy
            elif yy > y1 - rad:
                dy = yy - (y1 - rad)
            inset = 0
            if dy:
                inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy))
            self.rect(x0 + inset, yy, x1 - inset, yy, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self.rect(cx - dx, yy, cx + dx, yy, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if min(y0, y1) <= yy < max(y0, y1):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(nodes[i], yy, nodes[i + 1], yy, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * 4 / max(4.0, width)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         r, r, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        steps = 48
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p


def face(cv, cx, cy, scale=1.0, look=(0, 0), mouth="smile", brow=False):
    """Two eyes, blush, and a mouth. look = pupil offset in px."""
    ex = 30 * scale
    for sgn in (-1, 1):
        cv.ellipse(cx + sgn * ex, cy, 15 * scale, 18 * scale, (255, 255, 255))
        cv.ellipse(cx + sgn * ex + look[0], cy + look[1],
                   7.5 * scale, 9 * scale, INK)
        cv.ellipse(cx + sgn * ex + look[0] + 3 * scale,
                   cy + look[1] - 4 * scale, 2.6 * scale, 2.6 * scale,
                   (255, 255, 255))
        cv.ellipse(cx + sgn * (ex + 26 * scale), cy + 22 * scale,
                   13 * scale, 8 * scale, BLUSH, 170)
        if brow:
            cv.line(cx + sgn * ex - 13 * scale, cy - 26 * scale,
                    cx + sgn * ex + 13 * scale,
                    cy - 26 * scale + (7 * scale if sgn < 0 else -7 * scale)
                    * (1 if look[0] >= 0 else -1), 6 * scale, INK)
    my = cy + 34 * scale
    if mouth == "smile":
        cv.arc(cx, my - 8 * scale, 20 * scale, 16 * scale, 15, 165,
               6 * scale, INK)
    elif mouth == "o":
        cv.ellipse(cx, my, 11 * scale, 14 * scale, INK)
        cv.ellipse(cx, my + 5 * scale, 6 * scale, 6 * scale, (200, 90, 90))
    elif mouth == "grit":
        cv.rrect(cx - 20 * scale, my - 8 * scale, cx + 20 * scale,
                 my + 10 * scale, 7 * scale, (255, 255, 255))
        for i in (-10, 0, 10):
            cv.line(cx + i * scale, my - 8 * scale, cx + i * scale,
                    my + 10 * scale, 3 * scale, INK)
        cv.line(cx - 20 * scale, my + 1 * scale, cx + 20 * scale,
                my + 1 * scale, 3 * scale, INK)
    elif mouth == "determined":
        cv.line(cx - 16 * scale, my + 4 * scale, cx + 16 * scale,
                my - 3 * scale, 7 * scale, INK)


def fridge(cv):
    cv.rect(0, 0, W, H, NIGHT)
    for sx, sy in [(28, 120), (992, 200), (24, 700), (996, 820),
                   (500, 18), (120, 1006), (900, 1008)]:
        cv.ellipse(sx, sy, 4, 4, (200, 220, 255), 200)
    cv.rrect(44, 34, 980, 990, 46, STEEL)
    cv.rrect(58, 48, 966, 976, 38, STEEL_D)
    # interior wall gradient
    for yy in range(68, 957):
        t = (yy - 68) / 889.0
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                    for i in range(3))
        cv.rect(78, yy, 946, yy, col)
    # back-wall panel seams
    for x in (300, 512, 724):
        cv.line(x, 80, x, 946, 3, (255, 255, 255), 26)
    # bulb glow, top left of centre
    for r, a in [(230, 34), (170, 44), (115, 60), (70, 84)]:
        cv.ellipse(330, 128, r, r * 0.82, BULB, a)
    cv.rrect(306, 78, 354, 104, 8, STEEL_D)
    cv.ellipse(330, 132, 34, 40, BULB)
    cv.ellipse(330, 132, 20, 26, (255, 246, 200))
    for ang in (35, 75, 115, 155):
        a = math.radians(ang)
        cv.line(330 + 52 * math.cos(a), 132 + 52 * math.sin(a),
                330 + 76 * math.cos(a), 132 + 76 * math.sin(a),
                7, BULB, 210)
    # glass shelves
    for sy in (372, 626, 884):
        cv.rect(92, sy, 932, sy + 12, GLASS, 120)
        cv.rect(92, sy, 932, sy + 4, (230, 248, 255), 190)
        for bx in (120, 884):
            cv.rect(bx, sy + 12, bx + 16, sy + 34, STEEL_D, 160)
    # dim background jars and bottles, kept to the edges
    jar = (120, 168, 186)
    for jx, jy, jw, jh, lid in [(118, 286, 62, 86, (206, 84, 72)),
                                (196, 302, 50, 70, (84, 160, 110)),
                                (856, 540, 58, 86, (240, 180, 60)),
                                (128, 548, 54, 78, (120, 140, 220))]:
        cv.rrect(jx, jy, jx + jw, jy + jh, 12, jar, 150)
        cv.rrect(jx - 3, jy - 16, jx + jw + 3, jy + 2, 6, lid, 200)
        cv.rect(jx + 9, jy + 14, jx + 18, jy + jh - 14,
                (255, 255, 255), 70)
    # vent grate, top right: the way out, ladder head under its lip
    cv.rrect(664, 82, 918, 196, 16, (10, 26, 44))
    for i in range(4):
        vy = 104 + i * 22
        cv.rrect(680, vy, 902, vy + 10, 5, (96, 128, 148))
    for vx in (678, 904):
        cv.ellipse(vx, 96, 6, 6, STEEL)
    # wall clock: exactly 3:00
    cv.ellipse(178, 222, 64, 64, INK)
    cv.ellipse(178, 222, 56, 56, CREAM)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        r0 = 44 if ang % 90 else 40
        cv.line(178 + r0 * math.cos(a), 222 + r0 * math.sin(a),
                178 + 50 * math.cos(a), 222 + 50 * math.sin(a), 5, INK)
    cv.line(178, 222, 178, 186, 9, INK)          # minute hand up
    cv.line(178, 222, 212, 222, 11, INK)         # hour hand on 3
    cv.ellipse(178, 222, 8, 8, PACK)


def ladder(cv):
    """Linked-sausage ladder from the bottom shelf to the vent."""
    x0, y0, x1, y1 = 372, 876, 724, 214
    # rope rails
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    px, py = -dy / length, dx / length      # perpendicular
    for sgn in (-1, 1):
        cv.line(x0 + sgn * px * 34, y0 + sgn * py * 34,
                x1 + sgn * px * 34, y1 + sgn * py * 34, 7, ROPE)
    # sausage rungs
    links = 11
    for i in range(links):
        t = i / (links - 1)
        cx, cy = x0 + dx * t, y0 + dy * t
        ax, ay = cx - px * 46, cy - py * 46
        bx, by = cx + px * 46, cy + py * 46
        cv.line(ax, ay, bx, by, 40, SAUSAGE_D)
        cv.line(ax, ay, bx, by, 31, SAUSAGE)
        cv.line(ax + px * 6, ay + py * 6 - 6, bx + px * 6,
                by + py * 6 - 6, 8, (232, 140, 110), 190)
        for ex, ey in [(ax, ay), (bx, by)]:
            cv.ellipse(ex, ey, 9, 9, SAUSAGE_D)
    return (x0, y0, x1, y1)


def strawberry(cv):
    """Already at the vent, hauling the rope for the others."""
    cv.line(716, 238, 742, 196, 7, ROPE)
    cv.poly([(668, 196), (736, 196), (702, 282)], BERRY)
    cv.ellipse(702, 206, 38, 30, BERRY)
    for sx, sy in [(684, 222), (716, 226), (700, 248), (690, 262),
                   (712, 258)]:
        cv.ellipse(sx, sy, 4, 6, (255, 220, 150))
    for ang in (-50, -18, 18, 50):
        a = math.radians(ang - 90)
        cv.ellipse(702 + 30 * math.cos(a), 186 + 16 * math.sin(a),
                   17, 9, LEAF)
    cv.line(702, 178, 702, 160, 7, (46, 130, 66))
    face(cv, 702, 216, 0.52, look=(-3, 4), mouth="grit")
    # little arms pulling down on the rope
    cv.line(736, 224, 716, 244, 13, BERRY)
    cv.line(668, 224, 700, 252, 13, BERRY)


def egg(cv):
    """The climber, centre frame, backpack on, eyes on the vent."""
    cx, cy = 548, 552
    cv.ellipse(cx, 700, 118, 20, SHADOW, 110)
    # backpack behind the left shoulder
    cv.rrect(cx - 168, cy - 66, cx - 78, cy + 88, 34, PACK)
    cv.rrect(cx - 168, cy - 66, cx - 78, cy - 6, 30, (176, 36, 50))
    cv.rrect(cx - 150, cy + 22, cx - 96, cy + 74, 16, (240, 120, 90))
    cv.ellipse(cx - 123, cy - 36, 13, 13, BULB)
    # expiry tag fluttering off the pack: red dot, no words needed
    cv.line(cx - 160, cy + 84, cx - 188, cy + 122, 4, ROPE)
    cv.poly([(cx - 212, cy + 112), (cx - 164, cy + 104),
             (cx - 170, cy + 146), (cx - 214, cy + 152)], CREAM)
    cv.ellipse(cx - 190, cy + 128, 10, 10, PACK)
    # legs stepping on rungs
    cv.line(cx - 46, cy + 118, cx - 86, cy + 168, 26, EGG)
    cv.line(cx + 52, cy + 112, cx + 96, cy + 140, 26, EGG)
    cv.ellipse(cx - 96, cy + 176, 30, 15, PACK)
    cv.ellipse(cx + 108, cy + 146, 30, 15, PACK)
    # body: a proper egg, narrower at the top, widest below centre
    for yy in range(int(cy - 152), int(cy + 140)):
        v = (yy - cy + 6) / 146.0
        rx = 114 * math.sqrt(max(0.0, 1.0 - v * v)) * (1.0 + 0.13 * v)
        cv.rect(cx - rx, yy, cx + rx, yy, EGG)
    cv.ellipse(cx - 52, cy - 58, 30, 62, (255, 255, 255), 150)
    # yolk belly badge
    cv.ellipse(cx, cy + 72, 44, 40, YOLK)
    cv.ellipse(cx - 14, cy + 56, 14, 10, (255, 214, 110))
    # arms reaching out to grip visible sausage rungs, ink-edged so
    # white limbs read against the white shell and the dark wall
    for x0, y0, x1, y1 in [(cx + 88, cy - 24, 652, 404),
                           (cx - 94, cy + 30, 436, 656)]:
        cv.line(x0, y0, x1, y1, 31, INK)
        cv.line(x0, y0, x1, y1, 23, EGG)
        cv.ellipse(x1, y1, 19, 19, INK)
        cv.ellipse(x1, y1, 15, 15, EGG)
    # headband, because escape is serious business
    cv.arc(cx, cy - 30, 92, 114, 198, 342, 18, PACK)
    face(cv, cx + 8, cy - 18, 1.06, look=(6, -6),
         mouth="determined", brow=True)
    # sweat of effort
    for sx, sy in [(cx + 128, cy - 150), (cx - 132, cy - 118)]:
        cv.poly([(sx, sy - 18), (sx + 11, sy + 8), (sx - 11, sy + 8)],
                (150, 215, 245))
        cv.ellipse(sx, sy + 8, 11, 9, (150, 215, 245))


def cheese(cv):
    """Holding the ladder foot, straining, feet braced."""
    cv.ellipse(292, 902, 118, 18, SHADOW, 120)
    cv.line(238, 856, 206, 896, 24, CHEESE_D)
    cv.line(330, 856, 366, 892, 24, CHEESE_D)
    cv.ellipse(196, 902, 30, 14, INK)
    cv.ellipse(376, 898, 30, 14, INK)
    cv.poly([(186, 868), (186, 700), (420, 868)], CHEESE)
    cv.line(186, 700, 420, 868, 10, CHEESE_D)
    for hx, hy, hr in [(232, 800, 24), (300, 838, 17), (238, 742, 14),
                       (340, 856, 11)]:
        cv.ellipse(hx, hy, hr, hr * 0.82, CHEESE_D)
        cv.ellipse(hx - 4, hy - 4, hr * 0.6, hr * 0.46, (255, 214, 96))
    # arms up, gripping the lowest rung
    cv.line(352, 824, 398, 768, 24, CHEESE)
    cv.line(306, 846, 368, 806, 24, CHEESE)
    cv.ellipse(402, 762, 16, 16, CHEESE)
    face(cv, 252, 782, 0.78, look=(5, -5), mouth="grit", brow=True)
    for sx, sy in [(176, 700), (150, 752)]:
        cv.poly([(sx, sy - 16), (sx + 10, sy + 7), (sx - 10, sy + 7)],
                (150, 215, 245))
        cv.ellipse(sx, sy + 7, 10, 8, (150, 215, 245))


def carrot(cv):
    """Lookout on the bottom shelf, flashlight sweeping the door."""
    cx = 806
    cv.ellipse(cx, 902, 84, 16, SHADOW, 120)
    for ang in (-38, -12, 14, 40):
        a = math.radians(ang - 90)
        cv.line(cx, 648, cx + 62 * math.cos(a), 648 + 74 * math.sin(a),
                17, LEAF)
        cv.ellipse(cx + 62 * math.cos(a), 648 + 74 * math.sin(a),
                   15, 15, LEAF)
    cv.poly([(cx - 58, 652), (cx + 58, 652), (cx, 892)], CARROT)
    cv.ellipse(cx, 656, 58, 26, CARROT)
    for wy, ww in [(716, 40), (772, 29), (826, 18)]:
        cv.line(cx - ww, wy, cx + ww, wy - 8, 8, (206, 92, 20), 200)
    # arm raised: hold on, someone's coming
    cv.line(cx + 44, 716, cx + 102, 648, 21, CARROT)
    cv.ellipse(cx + 106, 642, 15, 15, CARROT)
    cv.line(cx - 44, 730, cx - 88, 788, 21, CARROT)
    face(cv, cx, 700, 0.74, look=(6, -2), mouth="o")
    # flashlight in the raised hand, beam sweeping the door side:
    # the lookout has heard something
    cv.poly([(cx + 126, 622), (946, 520), (946, 716)], BULB, 46)
    for r, a in [(58, 40), (38, 58)]:
        cv.ellipse(cx + 138, 618, r, r, BULB, a)
    cv.line(cx + 92, 652, cx + 124, 628, 24, (70, 84, 104))
    cv.line(cx + 112, 638, cx + 132, 622, 30, (240, 90, 120))
    cv.ellipse(cx + 136, 620, 13, 13, (255, 246, 200))


def tomato(cv):
    """Next in the escape queue, suitcase packed."""
    cx, cy = 512, 812
    cv.ellipse(cx, 902, 92, 16, SHADOW, 120)
    # suitcase
    cv.rrect(cx + 66, cy + 18, cx + 162, cy + 92, 14, (96, 140, 196))
    cv.rect(cx + 66, cy + 48, cx + 162, cy + 58, (70, 108, 158))
    cv.arc(cx + 114, cy + 20, 26, 20, 180, 360, 9, INK)
    for sx in (cx + 86, cx + 142):
        cv.ellipse(sx, cy + 98, 11, 11, INK)
    cv.ellipse(cx + 114, cy + 74, 15, 11, BULB)
    # body
    cv.ellipse(cx, cy, 72, 66, TOMATO)
    cv.ellipse(cx - 28, cy - 30, 24, 16, (255, 150, 130), 180)
    for ang in (-60, -25, 10, 45):
        a = math.radians(ang - 90)
        cv.ellipse(cx + 34 * math.cos(a), cy - 62 + 12 * math.sin(a),
                   20, 10, LEAF)
    cv.line(cx, cy - 66, cx + 4, cy - 88, 8, (46, 130, 66))
    cv.line(cx + 62, cy + 22, cx + 92, cy + 34, 20, TOMATO)
    cv.line(cx - 62, cy + 26, cx - 92, cy - 6, 20, TOMATO)
    cv.ellipse(cx - 96, cy - 12, 14, 14, TOMATO)
    face(cv, cx, cy - 6, 0.72, look=(4, -6), mouth="smile")
    cv.ellipse(cx - 30, cy + 76, 24, 12, INK)
    cv.ellipse(cx + 32, cy + 76, 24, 12, INK)


def cold_air(cv):
    for cx, cy, s in [(250, 470, 1.0), (880, 430, 0.8), (660, 330, 0.7),
                      (180, 640, 0.75)]:
        for dx, dy, r in [(-26, 4, 20), (0, -8, 27), (28, 5, 19)]:
            cv.ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.72 * s,
                       (225, 244, 252), 66)
    for sx, sy in [(452, 240), (612, 168), (262, 330), (896, 300),
                   (140, 452)]:
        for ang in (0, 60, 120):
            a = math.radians(ang)
            cv.line(sx - 13 * math.cos(a), sy - 13 * math.sin(a),
                    sx + 13 * math.cos(a), sy + 13 * math.sin(a),
                    5, (210, 238, 252), 200)


def downsample(cv):
    out = bytearray(W * H * 3)
    src = cv.buf
    stride = CW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        orow = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = orow + 3 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    cv = Canvas()
    fridge(cv)
    cold_air(cv)
    ladder(cv)
    strawberry(cv)
    cheese(cv)
    tomato(cv)
    carrot(cv)
    egg(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample(cv))


if __name__ == "__main__":
    main()
