"""The fridge at 3 a.m.: condiment bowling league, rendered with stdlib only.

Scene: inside a dark fridge lit by its bulb, the ketchup bottle has just
bowled a cherry tomato down the glass shelf at six milk-bottle pins while
mustard and mayo cheer. A wall clock reads three. No words carry the joke.
"""

import os
import struct
import zlib
from math import cos, hypot, pi, sin

W = H = 1024
buf = bytearray(W * H * 3)


def blend(x, y, rgb, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i:i + 3] = bytes(rgb)
        else:
            for c in range(3):
                buf[i + c] = int(buf[i + c] * (1 - alpha) + rgb[c] * alpha)


def rect(x0, y0, x1, y1, rgb, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, rgb, alpha)


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        span = rx * (1 - t * t) ** 0.5
        for x in range(int(cx - span), int(cx + span) + 1):
            blend(x, y, rgb, alpha)


def circle(cx, cy, r, rgb, alpha=1.0):
    ellipse(cx, cy, r, r, rgb, alpha)


def polygon(points, rgb, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if y1 == y2:
                continue
            if min(y1, y2) <= y < max(y1, y2):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            for x in range(int(a), int(b) + 1):
                blend(x, y, rgb, alpha)


def line(x1, y1, x2, y2, width, rgb, alpha=1.0):
    steps = max(2, int(hypot(x2 - x1, y2 - y1)))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb, alpha)


def arc(cx, cy, r, a0, a1, width, rgb, alpha=1.0):
    steps = 60
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        circle(cx + r * cos(a), cy + r * sin(a), width / 2, rgb, alpha)


def eyes(cx, cy, gap, look_x=6, look_y=2, scale=1.0):
    for dx in (-gap, gap):
        circle(cx + dx, cy, 17 * scale, (255, 255, 255))
        circle(cx + dx + look_x, cy + look_y, 8 * scale, (25, 25, 35))
        circle(cx + dx + look_x + 3, cy + look_y - 3, 3 * scale, (255, 255, 255))


def bottle(cx, base, w, h, body, cap, label):
    """A condiment bottle standing on `base`, cheering with both arms up."""
    top = base - h
    polygon([(cx - w // 2, base), (cx - w // 2, top + 70),
             (cx - 22, top + 26), (cx + 22, top + 26),
             (cx + w // 2, top + 70), (cx + w // 2, base)], body)
    rect(cx - 24, top, cx + 24, top + 30, cap)
    ellipse(cx, base - h // 4, w // 2 - 18, h // 6, label)
    arc(cx, top + 128, 24, pi * 0.15, pi * 0.85, 8, (60, 30, 30))
    rect(cx - w // 2 + 10, top + 78, cx - w // 2 + 26, base - 16,
         (255, 255, 255), 0.22)
    line(cx - w // 2 + 4, base - h // 2, cx - w // 2 - 52, base - h // 2 - 66,
         15, body)
    line(cx + w // 2 - 4, base - h // 2, cx + w // 2 + 52, base - h // 2 - 66,
         15, body)
    circle(cx - w // 2 - 54, base - h // 2 - 70, 13, body)
    circle(cx + w // 2 + 54, base - h // 2 - 70, 13, body)
    eyes(cx, top + 108, 26)


def pin(cx, base, scale=1.0):
    """A milk-bottle bowling pin."""
    w, h = int(58 * scale), int(150 * scale)
    polygon([(cx - w // 2, base), (cx - w // 2, base - h + 46),
             (cx - 15, base - h + 18), (cx - 15, base - h),
             (cx + 15, base - h), (cx + 15, base - h + 18),
             (cx + w // 2, base - h + 46), (cx + w // 2, base)],
            (246, 248, 250))
    rect(cx - w // 2, base - h + 58, cx + w // 2, base - h + 78, (214, 48, 49))
    rect(cx - w // 2 + 7, base - h + 84, cx - w // 2 + 17, base - 12,
         (190, 215, 230), 0.7)


def jar(cx, base, w, h, body, lid):
    rect(cx - w // 2, base - h, cx + w // 2, base, body)
    rect(cx - w // 2 - 4, base - h - 18, cx + w // 2 + 4, base - h, lid)
    rect(cx - w // 2 + 8, base - h + 12, cx - w // 2 + 20, base - 12,
         (255, 255, 255), 0.25)


def draw():
    # Night kitchen around the open fridge.
    for y in range(H):
        t = y / H
        rect(0, y, W, y + 1, (int(8 + 10 * t), int(14 + 16 * t),
                              int(34 + 26 * t)))
    # Fridge shell and cold interior.
    rect(72, 44, 952, 980, (176, 198, 214))
    rect(104, 76, 920, 948, (38, 74, 96))
    rect(104, 76, 920, 948, (70, 130, 160), 0.25)
    # Bulb glow from the top.
    for r, a in ((430, 0.10), (330, 0.12), (235, 0.14), (150, 0.16)):
        circle(512, 118, r, (255, 238, 180), a)
    circle(512, 104, 30, (255, 244, 190))
    circle(512, 104, 17, (255, 255, 240))
    rect(486, 72, 538, 84, (120, 130, 140))

    # Clock reading three, top right.
    circle(826, 176, 58, (240, 246, 250))
    circle(826, 176, 58, (0, 0, 0), 0.0)
    arc(826, 176, 54, 0, 2 * pi, 7, (90, 110, 130))
    for k in range(12):
        a = k * pi / 6
        circle(826 + 44 * cos(a), 176 + 44 * sin(a), 4, (90, 110, 130))
    line(826, 176, 826, 140, 9, (30, 40, 55))
    line(826, 176, 860, 176, 9, (30, 40, 55))
    circle(826, 176, 8, (214, 48, 49))

    # Top shelf with sleepy jars.
    jar(196, 318, 84, 128, (196, 84, 60), (240, 200, 90))
    jar(300, 318, 70, 104, (110, 170, 90), (220, 230, 235))
    jar(392, 318, 62, 88, (232, 180, 70), (180, 60, 60))
    eyes(196, 252, 20, look_x=0, look_y=5, scale=0.8)
    rect(120, 318, 904, 334, (190, 220, 235))
    rect(120, 334, 904, 342, (90, 140, 165))

    # The bowling lane: a glass shelf with a polished run.
    polygon([(150, 726), (874, 726), (904, 790), (120, 790)], (150, 200, 220))
    polygon([(196, 726), (828, 726), (852, 776), (172, 776)], (214, 236, 244))
    for x in range(240, 820, 72):
        line(x, 742, x + 34, 742, 6, (150, 195, 215), 0.75)
    rect(120, 790, 904, 806, (90, 140, 165))

    # Pins racked at the far end of the shelf.
    for cx, base, s in ((742, 664, 0.82), (800, 664, 0.82), (858, 664, 0.82),
                        (716, 714, 0.95), (786, 714, 0.95), (856, 714, 0.95)):
        ellipse(cx, base + 6, 34 * s, 9, (20, 50, 70), 0.35)
        pin(cx, base, s)

    # Cherry-tomato ball mid-roll, motion arcs behind it.
    for r, a in ((96, 0.55), (128, 0.4), (160, 0.28)):
        arc(520, 652, r, pi * 0.72, pi * 1.28, 10, (255, 240, 200), a)
    ellipse(520, 720, 62, 13, (20, 50, 70), 0.4)
    circle(520, 652, 64, (222, 52, 44))
    circle(520, 652, 64, (255, 120, 90), 0.18)
    polygon([(492, 596), (520, 578), (548, 596), (532, 606), (520, 594),
             (508, 606)], (70, 160, 80))
    line(520, 584, 528, 562, 9, (60, 140, 70))
    circle(496, 626, 15, (255, 255, 255), 0.75)
    circle(490, 620, 7, (255, 255, 255), 0.9)
    eyes(520, 656, 24, look_x=9, look_y=0, scale=0.9)
    for y, x0, a in ((606, 448, 0.9), (646, 436, 0.75), (686, 452, 0.6)):
        line(x0, y, 502, y, 11, (255, 240, 200), a)

    # The league: ketchup bowled it, mustard and mayo are losing it.
    ellipse(238, 730, 86, 14, (20, 50, 70), 0.4)
    bottle(238, 726, 128, 318, (206, 44, 40), (245, 245, 245),
           (250, 240, 220))
    ellipse(392, 730, 58, 11, (20, 50, 70), 0.4)
    bottle(392, 726, 92, 238, (240, 186, 44), (206, 44, 40),
           (252, 246, 226))
    # Mayo peeking from behind the lane edge, far left.
    jar(150, 726, 66, 150, (248, 244, 230), (90, 140, 200))
    eyes(150, 632, 18, look_x=7, scale=0.8)

    # Bottom shelf: cheese wedge and carrots keeping score, asleep.
    rect(120, 806, 904, 948, (30, 62, 84), 0.55)
    polygon([(210, 922), (420, 922), (420, 838)], (246, 196, 74))
    for cx, cy, r in ((380, 884, 20), (330, 902, 14), (398, 852, 11)):
        circle(cx, cy, r, (224, 164, 48))
    for i, cx in enumerate((560, 626, 692)):
        polygon([(cx - 24, 826), (cx + 24, 826), (cx, 930)], (238, 124, 52))
        for dx in (-14, 0, 14):
            line(cx + dx // 2, 828, cx + dx, 786, 8, (80, 170, 90))
    jar(820, 930, 92, 118, (150, 90, 160), (240, 200, 90))
    eyes(820, 862, 20, look_x=-6, look_y=4, scale=0.8)
    rect(120, 930, 904, 946, (190, 220, 235))

    # Cold mist pooling at the bottom.
    for cx, cy, rx in ((300, 958, 260), (640, 966, 300), (512, 940, 380)):
        ellipse(cx, cy, rx, 34, (220, 240, 250), 0.16)


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
