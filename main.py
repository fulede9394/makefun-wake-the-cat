#!/usr/bin/env python3
"""Caption-free gag: a frantic alarm clock versus an un-wakeable orange cat.

Pure standard library. The scene is painted with span fills on a 2048x2048
canvas, box-downsampled to 1024x1024, and encoded as a PNG by hand.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
SIZE = 1024
W = H = SIZE * SS
pixels = bytearray(W * H * 3)


def put_span(y, x0, x1, rgb):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    pixels[base:base + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x, y, w, h, rgb):
    for yy in range(int(y * SS), int((y + h) * SS)):
        put_span(yy, x * SS, (x + w) * SS - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        put_span(yy, (cx - half) * SS, (cx + half) * SS, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def ring(cx, cy, rx, ry, thick, rgb):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        outer = rx * math.sqrt(1 - t * t)
        inner_rx, inner_ry = rx - thick, ry - thick
        ti = (yy / SS - cy) / inner_ry if inner_ry > 0 else 2
        if abs(ti) >= 1:
            put_span(yy, (cx - outer) * SS, (cx + outer) * SS, rgb)
        else:
            inner = inner_rx * math.sqrt(1 - ti * ti)
            put_span(yy, (cx - outer) * SS, (cx - inner) * SS, rgb)
            put_span(yy, (cx + inner) * SS, (cx + outer) * SS, rgb)


def polygon(points, rgb):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        hits = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            put_span(yy, hits[i] * SS, hits[i + 1] * SS, rgb)


def stroke(points, width, rgb):
    for i in range(len(points) - 1):
        (x1, y1), (x2, y2) = points[i], points[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 3))
        for s in range(steps + 1):
            circle(x1 + (x2 - x1) * s / steps, y1 + (y2 - y1) * s / steps,
                   width / 2, rgb)


def arc(cx, cy, r, a0, a1, width, rgb):
    pts = []
    steps = max(8, int(abs(a1 - a0) * r / 6))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    stroke(pts, width, rgb)


# palette
WALL_TOP = (38, 48, 92)
WALL_BOT = (74, 92, 140)
FLOOR = (92, 62, 78)
RUG = (196, 84, 96)
RUG_IN = (226, 128, 116)
CREAM = (255, 243, 214)
INK = (34, 30, 52)
TEAL = (24, 158, 160)
TEAL_D = (14, 110, 118)
GOLD = (250, 184, 64)
GOLD_D = (214, 138, 36)
RED = (226, 72, 72)
ORANGE = (244, 140, 44)
ORANGE_D = (204, 102, 26)
ORANGE_L = (255, 178, 92)
PINK = (250, 160, 160)
WHITE = (255, 255, 255)
SKY = (168, 220, 245)
SUN = (255, 214, 84)


def backdrop():
    for y in range(760):
        t = y / 760
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        rect(0, y, SIZE, 1, c)
    rect(0, 760, SIZE, SIZE - 760, FLOOR)
    # window with a sun already high: it is VERY late
    rect(716, 64, 244, 300, CREAM)
    rect(732, 80, 212, 268, SKY)
    circle(884, 150, 46, SUN)
    for a in range(0, 360, 45):
        rad = math.radians(a)
        stroke([(884 + 56 * math.cos(rad), 150 + 56 * math.sin(rad)),
                (884 + 74 * math.cos(rad), 150 + 74 * math.sin(rad))], 9, SUN)
    ellipse(790, 150, 44, 20, WHITE)
    ellipse(824, 138, 34, 18, WHITE)
    rect(830, 80, 14, 268, CREAM)
    rect(732, 206, 212, 14, CREAM)
    # picture frame, tilted by the racket
    polygon([(96, 96), (300, 76), (316, 228), (112, 248)], GOLD_D)
    polygon([(118, 114), (286, 98), (298, 212), (130, 228)], (150, 190, 220))
    circle(252, 138, 24, SUN)
    polygon([(130, 228), (196, 158), (244, 206), (276, 176), (298, 212)], TEAL_D)
    # rug
    ellipse(560, 852, 470, 132, RUG)
    ellipse(560, 852, 390, 102, RUG_IN)
    ellipse(560, 852, 300, 74, RUG)


def sleep_bubbles():
    for cx, cy, r in ((512, 470, 26), (566, 402, 36), (636, 318, 48)):
        circle(cx, cy, r, (210, 228, 252))
        circle(cx, cy, r - 5, (235, 244, 255))
        # crescent moon inside, no letters anywhere
        circle(cx - r * 0.12, cy, r * 0.52, GOLD)
        circle(cx + r * 0.22, cy - r * 0.18, r * 0.46, (235, 244, 255))


def cat():
    # tail curling round the back, striped tip
    arc(880, 742, 92, -0.4, 2.4, 52, ORANGE)
    arc(880, 742, 92, 1.9, 2.4, 54, ORANGE_D)
    # sprawled body
    ellipse(668, 726, 292, 158, ORANGE)
    ellipse(668, 756, 214, 108, ORANGE_L)
    # back stripes
    for x, y, ln in ((600, 600, 64), (690, 584, 72), (782, 602, 62),
                     (856, 646, 48)):
        stroke([(x, y), (x + 16, y + ln)], 20, ORANGE_D)
    # hind paw flopped out
    ellipse(846, 838, 96, 44, ORANGE)
    for dx in (-44, -8, 28):
        stroke([(846 + dx, 812), (846 + dx, 838)], 8, ORANGE_D)
    ellipse(846, 852, 52, 22, PINK)
    # head resting sideways on the rug
    polygon([(330, 556), (356, 452), (428, 522)], ORANGE)      # ear L
    polygon([(478, 516), (548, 440), (556, 556)], ORANGE)      # ear R
    polygon([(348, 538), (362, 482), (406, 522)], PINK)
    polygon([(500, 514), (534, 474), (538, 536)], PINK)
    circle(446, 636, 158, ORANGE)
    ellipse(446, 700, 104, 74, CREAM)                          # muzzle
    for x in (392, 446, 500):                                  # forehead stripes
        stroke([(x, 492), (x, 536)], 16, ORANGE_D)
    # blissfully shut eyes
    arc(382, 624, 34, 0.25, math.pi - 0.25, 13, INK)
    arc(508, 624, 34, 0.25, math.pi - 0.25, 13, INK)
    # nose and tiny contented mouth
    polygon([(428, 676), (464, 676), (446, 696)], (232, 96, 110))
    arc(428, 694, 20, 0.15, math.pi * 0.85, 8, INK)
    arc(464, 694, 20, 0.15, math.pi * 0.85, 8, INK)
    # whiskers, utterly unbothered
    for dy, tilt in ((-16, -12), (0, 0), (16, 12)):
        stroke([(352, 686 + dy), (262, 686 + dy + tilt)], 6, WHITE)
        stroke([(540, 686 + dy), (630, 686 + dy + tilt)], 6, WHITE)
    circle(340, 676, 26, (250, 176, 140))                      # cheek blush
    circle(552, 676, 26, (250, 176, 140))
    # front paws tucked under the chin
    ellipse(386, 796, 82, 40, ORANGE)
    ellipse(512, 796, 82, 40, ORANGE)
    for cx in (386, 512):
        for dx in (-30, 0, 30):
            stroke([(cx + dx, 774), (cx + dx, 798)], 7, ORANGE_D)
    # one paw pressed over an ear against the noise
    stroke([(548, 716), (566, 606)], 46, ORANGE)
    ellipse(566, 592, 44, 34, ORANGE_L)


def clock():
    cx, cy, r = 196, 486, 142
    # legs straining, feet skidding
    stroke([(150, 604), (118, 706)], 26, TEAL_D)
    stroke([(248, 604), (292, 700)], 26, TEAL_D)
    ellipse(104, 718, 44, 18, INK)
    ellipse(308, 712, 44, 18, INK)
    # arm hoisting a cymbal overhead
    stroke([(96, 440), (40, 292)], 30, TEAL)
    ellipse(52, 262, 62, 20, GOLD)
    ellipse(52, 253, 62, 18, GOLD_D)
    circle(52, 240, 13, GOLD)
    # arm ramming a megaphone toward the cat
    stroke([(306, 520), (392, 560)], 30, TEAL)
    # bells on top, hammer flailing between them
    stroke([(128, 372), (96, 308)], 18, INK)
    stroke([(268, 372), (302, 308)], 18, INK)
    ellipse(92, 292, 62, 42, GOLD)
    ellipse(306, 292, 62, 42, GOLD)
    ellipse(92, 282, 62, 34, GOLD_D)
    ellipse(306, 282, 62, 34, GOLD_D)
    stroke([(198, 356), (238, 282)], 16, INK)
    circle(244, 272, 24, RED)
    # body and face (no numerals: hands only)
    circle(cx, cy, r + 14, TEAL_D)
    circle(cx, cy, r, TEAL)
    circle(cx, cy, r - 26, CREAM)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        circle(cx + (r - 48) * math.cos(rad), cy + (r - 48) * math.sin(rad),
               9 if a % 90 else 13, TEAL_D)
    stroke([(cx, cy), (cx - 8, cy - 78)], 16, INK)             # hour hand
    stroke([(cx, cy), (cx + 66, cy + 30)], 12, RED)            # minute hand
    circle(cx, cy, 15, INK)
    # squeezed-shut shouting eyes above the hands
    stroke([(128, 420), (164, 442), (128, 464)], 13, INK)
    stroke([(268, 420), (232, 442), (268, 464)], 13, INK)
    # wide open yelling mouth
    ellipse(cx, 560, 42, 34, (120, 34, 44))
    ellipse(cx, 576, 28, 16, (232, 110, 120))
    # sweat flying off
    for x, y in ((52, 420), (348, 404), (70, 540), (338, 610)):
        polygon([(x, y - 26), (x - 14, y + 12), (x + 14, y + 12)], SKY)
        circle(x, y + 10, 14, SKY)
    # megaphone aimed at the cat's ear, clear of its face
    polygon([(356, 462), (466, 398), (466, 548), (356, 524)], RED)
    ellipse(466, 473, 22, 76, (248, 120, 110))
    ellipse(466, 473, 12, 52, (120, 34, 44))
    rect(336, 474, 34, 42, INK)
    # sound waves blasting at the cat, dying before they reach it
    for rr, col in ((42, GOLD), (76, GOLD_D), (110, (240, 200, 130))):
        arc(476, 473, rr, -0.62, 0.62, 14, col)
    # bell motion arcs
    arc(92, 292, 80, math.pi * 0.98, math.pi * 1.5, 11, GOLD)
    arc(306, 292, 80, -math.pi * 0.5, math.pi * 0.02, 11, GOLD)


def spent_props():
    # everything else it already tried, abandoned on the floor
    ellipse(150, 872, 84, 30, (120, 120, 150))                # drum
    rect(66, 812, 168, 62, RED)
    ellipse(150, 812, 84, 28, CREAM)
    stroke([(96, 780), (150, 806)], 12, GOLD_D)               # drumsticks
    stroke([(214, 776), (168, 804)], 12, GOLD_D)
    polygon([(952, 968), (852, 928), (852, 1004)], GOLD)      # trumpet bell
    rect(756, 956, 102, 22, GOLD_D)
    circle(792, 944, 12, GOLD_D)
    circle(826, 944, 12, GOLD_D)
    polygon([(330, 918), (420, 918), (404, 982), (346, 982)], TEAL)  # bucket
    ellipse(375, 918, 46, 13, SKY)
    for x, y in ((300, 884), (452, 896), (486, 940)):          # spilled drops
        circle(x, y, 12, SKY)
    ellipse(640, 950, 58, 16, CREAM)                           # coffee saucer
    polygon([(606, 896), (674, 896), (662, 946), (618, 946)], WHITE)
    ellipse(640, 896, 34, 10, (110, 66, 40))
    arc(676, 920, 18, -1.2, 1.2, 9, WHITE)



def render():
    backdrop()
    spent_props()
    cat()
    sleep_bubbles()
    clock()


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    o = base + dx * 3
                    acc[0] += pixels[o]
                    acc[1] += pixels[o + 1]
                    acc[2] += pixels[o + 2]
            o = (y * SIZE + x) * 3
            n = SS * SS
            out[o] = acc[0] // n
            out[o + 1] = acc[1] // n
            out[o + 2] = acc[2] // n
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, rgb):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    print(f"entry.png {SIZE}x{SIZE} {size} bytes")


if __name__ == "__main__":
    main()
