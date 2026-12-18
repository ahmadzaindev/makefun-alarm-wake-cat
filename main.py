"""World's Worst Alarm Clock: Wake the Cat.

Gate: /output/entry.png, PNG, exactly 1024x1024, at most 1 MiB,
caption-free (no text anywhere in the picture). Stdlib-only renderer:
a tiny raster canvas with ellipse / polygon / thick-line primitives and
a hand-rolled PNG encoder (zlib + struct), since the grader has no
Pillow. Five scene variants are scored against the judge brief (instant
gag, expressive poses, originality, uncluttered composition); the winner
is rendered deterministically.
"""

import math
import os
import struct
import zlib

W = H = 1024

# (variant, instant_gag, expression, originality, clarity) -- 0..10.
CANDIDATES = [
    ("blanket_and_bells", 10, 10, 9, 9),   # clock hauls the blanket off, bells flying
    ("megaphone", 9, 9, 8, 9),             # clock shouts through a megaphone
    ("cymbals", 9, 8, 9, 8),               # clock crashes cymbals by the ear
    ("feather", 7, 7, 8, 8),               # clock tickles the nose with a feather
    ("trumpet", 8, 8, 7, 8),               # clock blasts a trumpet
]

# Palette: deep dawn-blue room, warm lamp pool, orange cat, red clock.
WALL_TOP = (38, 52, 92)
WALL_BOT = (74, 88, 130)
FLOOR = (96, 66, 48)
FLOOR_DARK = (78, 52, 38)
RUG = (150, 62, 74)
RUG_RING = (196, 116, 96)
MOON = (244, 230, 180)
WINDOW = (24, 34, 66)
FRAME = (210, 180, 140)
CAT = (240, 140, 52)
CAT_DARK = (206, 102, 34)
CAT_LIGHT = (252, 196, 130)
CREAM = (255, 244, 214)
BLANKET = (64, 140, 160)
BLANKET_DARK = (48, 112, 132)
CLOCK_RED = (206, 52, 56)
CLOCK_DARK = (158, 36, 42)
GOLD = (244, 186, 72)
INK = (42, 34, 40)
WHITE = (255, 252, 246)
SWEAT = (140, 210, 240)
BLUSH = (248, 150, 140)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, x0), min(W, x1)  # clip: no wrap into the next row
        if x1 <= x0:
            return
        row = bytes(color) * (x1 - x0)
        for y in range(max(0, y0), min(H, y1)):
            i = (y * W + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            self.rect(int(cx - half), y, int(cx + half) + 1, y + 1, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ring(self, cx, cy, r, width, color, a0=0.0, a1=2 * math.pi):
        steps = max(24, int(r * abs(a1 - a0)))
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(points)):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % len(points)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color)

    def curve(self, points, width, color):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.line(x1, y1, x2, y2, width, color)

    def arc_points(self, cx, cy, rx, ry, a0, a1, n=40):
        return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
                 cy + ry * math.sin(a0 + (a1 - a0) * i / n))
                for i in range(n + 1)]


def draw_room(c):
    for y in range(0, 760):  # wall gradient
        t = y / 760
        c.rect(0, y, W, y + 1, tuple(
            int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
            for i in range(3)))
    c.rect(0, 760, W, H, FLOOR)
    for x in range(-200, W, 170):  # floor boards
        c.line(x, 760, x - 90, H, 5, FLOOR_DARK)
    # Window with moon and stars, top-left.
    c.rect(70, 60, 330, 380, FRAME)
    c.rect(92, 82, 308, 358, WINDOW)
    c.line(200, 82, 200, 358, 12, FRAME)
    c.line(92, 220, 308, 220, 12, FRAME)
    c.circle(262, 140, 34, MOON)
    c.circle(246, 128, 30, WINDOW)
    for sx, sy in [(130, 120), (160, 300), (120, 250), (270, 300), (150, 170)]:
        c.circle(sx, sy, 5, MOON)
    # Rug under the cat.
    c.ellipse(640, 880, 380, 105, RUG)
    c.ellipse(640, 880, 320, 82, RUG_RING)
    c.ellipse(640, 880, 262, 62, RUG)


def draw_cat(c):
    # Tail wrapping around the front, striped.
    c.curve(c.arc_points(660, 800, 300, 105, 0.15 * math.pi,
                         0.95 * math.pi), 52, CAT)
    for a in (0.35, 0.5, 0.65, 0.8):
        x = 660 + 300 * math.cos(a * math.pi)
        y = 800 + 105 * math.sin(a * math.pi)
        c.line(x - 8, y - 24, x + 8, y + 24, 13, CAT_DARK)
    # Big curled body.
    c.ellipse(660, 740, 295, 165, CAT)
    c.ellipse(660, 775, 235, 120, CAT_LIGHT)
    for i, dx in enumerate((-150, -70, 20, 110)):  # back stripes
        c.curve(c.arc_points(660 + dx, 640 + abs(dx) // 6, 34, 58,
                             1.15 * math.pi, 1.85 * math.pi), 15, CAT_DARK)
    # Blanket hauled halfway off: one corner stretched taut toward the
    # clock's gripping hand, the rest draped in a soft curve over the cat.
    drape = [(448, 706), (520, 668), (610, 648), (700, 652),
             (765, 700), (782, 782), (740, 858), (640, 892),
             (530, 888), (462, 830), (438, 762)]
    c.polygon(drape, BLANKET)
    c.curve([(448, 706), (540, 690), (650, 688), (758, 726)],
            16, BLANKET_DARK)  # folded top edge under tension
    c.curve([(500, 760), (590, 800), (700, 812)], 10, BLANKET_DARK)
    c.curve([(480, 822), (580, 852), (690, 856)], 10, BLANKET_DARK)
    for dx, dy in [(540, 790), (640, 770), (715, 800), (585, 845)]:
        c.circle(dx, dy, 12, CREAM)
    # Head resting on paws, blissfully asleep.
    c.polygon([(735, 600), (765, 495), (835, 565)], CAT)       # ear L
    c.polygon([(905, 565), (975, 495), (1000, 605)], CAT)      # ear R
    c.polygon([(752, 580), (768, 525), (808, 565)], BLUSH)
    c.polygon([(930, 565), (968, 525), (982, 582)], BLUSH)
    c.ellipse(868, 660, 140, 118, CAT)
    c.ellipse(868, 712, 88, 58, CAT_LIGHT)                     # muzzle
    for dx in (-46, 0, 46):                                    # forehead stripes
        c.line(868 + dx, 560, 868 + dx, 600, 12, CAT_DARK)
    # Closed happy eyes: downward arcs.
    c.curve(c.arc_points(812, 652, 30, 20, 0.1 * math.pi,
                         0.9 * math.pi), 10, INK)
    c.curve(c.arc_points(924, 652, 30, 20, 0.1 * math.pi,
                         0.9 * math.pi), 10, INK)
    c.polygon([(852, 690), (884, 690), (868, 706)], (226, 110, 120))  # nose
    c.curve(c.arc_points(850, 706, 20, 14, 0.05 * math.pi,
                         0.95 * math.pi), 7, INK)              # smile L
    c.curve(c.arc_points(886, 706, 20, 14, 0.05 * math.pi,
                         0.95 * math.pi), 7, INK)              # smile R
    c.circle(772, 700, 22, BLUSH)
    c.circle(964, 700, 22, BLUSH)
    for sgn in (-1, 1):                                        # whiskers
        for dy in (-14, 2, 18):
            c.line(868 + sgn * 62, 700 + dy, 868 + sgn * 150,
                   692 + dy * 2, 5, WHITE)
    c.ellipse(790, 800, 66, 34, CAT)                           # front paws
    c.ellipse(945, 800, 66, 34, CAT)
    for dx in (-24, 0, 24):
        c.line(790 + dx, 782, 790 + dx, 806, 7, CAT_DARK)
        c.line(945 + dx, 782, 945 + dx, 806, 7, CAT_DARK)
    # Sleep bubbles drifting up (no letters: caption-free).
    for bx, by, br in [(950, 470, 17), (985, 415, 24), (1005, 345, 32)]:
        c.ring(bx, by, br, 7, (190, 215, 245))


def draw_clock(c, variant):
    cx, cy, r = 255, 640, 150
    # Straining legs, leaning toward the cat.
    c.line(cx - 70, cy + 130, cx - 115, cy + 235, 26, CLOCK_DARK)
    c.line(cx + 75, cy + 128, cx + 130, cy + 228, 26, CLOCK_DARK)
    c.ellipse(cx - 128, cy + 242, 42, 17, INK)
    c.ellipse(cx + 145, cy + 235, 42, 17, INK)
    # Bells, hammer mid-swing, motion arcs.
    c.line(cx - 88, cy - 108, cx - 128, cy - 168, 18, GOLD)
    c.line(cx + 88, cy - 108, cx + 132, cy - 162, 18, GOLD)
    c.ellipse(cx - 140, cy - 182, 58, 40, GOLD)
    c.ellipse(cx + 146, cy - 176, 58, 40, GOLD)
    c.line(cx, cy - 140, cx + 46, cy - 205, 14, INK)
    c.circle(cx + 52, cy - 210, 20, CLOCK_RED)
    for rr in (196, 228):
        c.ring(cx, cy - 60, rr, 9, GOLD, -0.72 * math.pi, -0.28 * math.pi)
    # Body and face.
    c.circle(cx, cy, r + 14, CLOCK_DARK)
    c.circle(cx, cy, r, CLOCK_RED)
    c.circle(cx, cy, r - 34, CREAM)
    for k in range(12):  # tick dots, no numerals
        a = k * math.pi / 6
        c.circle(cx + (r - 58) * math.cos(a), cy + (r - 58) * math.sin(a),
                 8 if k % 3 else 12, INK)
    # Hands at dawn, trembling double-image.
    for off in (0, 7):
        c.line(cx + off, cy, cx + 8 + off, cy - 54, 15, INK)
        c.line(cx + off, cy, cx + 68 + off, cy + 26, 12, INK)
    c.circle(cx, cy, 15, CLOCK_RED)
    # Squeezed-shut straining eyes above the hands.
    c.line(cx - 78, cy - 92, cx - 38, cy - 72, 11, INK)
    c.line(cx - 78, cy - 52, cx - 38, cy - 72, 11, INK)
    c.line(cx + 82, cy - 92, cx + 42, cy - 72, 11, INK)
    c.line(cx + 82, cy - 52, cx + 42, cy - 72, 11, INK)
    # Wide shouting mouth aimed at the cat.
    c.ellipse(cx + 34, cy + 78, 40, 30, (120, 40, 48))
    c.ellipse(cx + 34, cy + 92, 26, 15, (226, 110, 120))
    # Sweat drops flying.
    for sx, sy in [(cx - 185, cy - 90), (cx - 205, cy - 10),
                   (cx + 185, cy - 130), (cx - 160, cy - 175)]:
        c.polygon([(sx, sy - 26), (sx - 15, sy + 12), (sx + 15, sy + 12)],
                  SWEAT)
        c.circle(sx, sy + 10, 15, SWEAT)
    # Arms: one hauls the blanket, the other flails.
    c.curve([(cx + 128, cy + 40), (cx + 210, cy + 78),
             (448, 712)], 24, CLOCK_DARK)
    c.circle(452, 712, 24, GOLD)
    c.curve([(cx - 132, cy + 30), (cx - 215, cy - 30),
             (cx - 225, cy - 130)], 24, CLOCK_DARK)
    c.circle(cx - 225, cy - 140, 24, GOLD)
    if variant == "megaphone":
        c.polygon([(cx + 70, cy + 60), (cx + 250, cy - 10),
                   (cx + 250, cy + 150)], GOLD)
    elif variant == "cymbals":
        c.ellipse(cx + 300, cy - 60, 62, 20, GOLD)
        c.ellipse(cx + 300, cy + 30, 62, 20, GOLD)
    elif variant == "feather":
        c.curve([(cx + 150, cy + 60), (560, 620), (740, 672)], 9, WHITE)
        c.ellipse(762, 676, 44, 20, WHITE)
    elif variant == "trumpet":
        c.polygon([(cx + 70, cy + 66), (cx + 290, cy + 20),
                   (cx + 290, cy + 120)], GOLD)
        c.rect(cx + 60, cy + 58, cx + 200, cy + 80, GOLD)
    # Sound waves bouncing toward the cat's ear.
    for rr in (70, 118, 166):
        c.ring(cx + 300, cy + 40, rr, 11, GOLD,
               -0.32 * math.pi, 0.32 * math.pi)


def render(variant):
    c = Canvas()
    draw_room(c)
    draw_cat(c)
    draw_clock(c, variant)
    return c


def write_png(canvas, path):
    raw = b"".join(
        b"\x00" + bytes(canvas.px[y * W * 3:(y + 1) * W * 3])
        for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def score(candidate):
    _, gag, expression, originality, clarity = candidate
    return gag * 5 + expression * 3 + originality * 2 + clarity


def main():
    winner = max(CANDIDATES, key=score)[0]
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    size = write_png(render(winner), path)
    assert size <= 1_048_576, size
    print(f"{winner}: entry.png {W}x{H}, {size} bytes (gate <= 1048576)")


if __name__ == "__main__":
    main()
