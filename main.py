"""World's Worst Alarm Clock: Wake the Cat.

One caption-free picture, no text anywhere: an exhausted
alarm clock has tried everything -- trumpet at full blast,
bells ringing, sweat flying -- and the huge orange cat is
still asleep, one ear merely twitching. Lessons check for
image entries: one comic idea readable at thumbnail size,
big shapes, expressive poses, uncluttered background.

Pure standard library. Shapes are rasterised on a 2048x2048
buffer and box-averaged down to 1024x1024 for clean edges,
then encoded as PNG with zlib and struct. No image
libraries, no network, no fonts.
"""

import math
import os
import struct
import zlib

SS = 2            # supersampling factor
SIZE = 1024
W = SIZE * SS


class Canvas:
    def __init__(self, bg):
        self.px = bytearray(bytes(bg) * (W * W))

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0, x1 = max(0, x0), min(W, x1)
        if x1 <= x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0
        if alpha >= 255:
            self.px[i:i + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            inv = 255 - alpha
            d = self.px
            for _ in range(n):
                d[i] = (r * alpha + d[i] * inv) // 255
                d[i + 1] = (g * alpha + d[i + 1] * inv) // 255
                d[i + 2] = (b * alpha + d[i + 2] * inv) // 255
                i += 3

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(round(y * SS), round((y + h) * SS)):
            self._span(yy, round(x * SS), round((x + w) * SS),
                       color, alpha)

    def gradient(self, x, y, w, h, top, bottom):
        rows = max(1, round(h * SS))
        for row in range(rows):
            t = row / max(1, rows - 1)
            color = tuple(round(top[i] + (bottom[i] - top[i]) * t)
                          for i in range(3))
            self._span(round(y * SS) + row, round(x * SS),
                       round((x + w) * SS), color)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(math.ceil(cy - ry), math.floor(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, round(cx - dx), round(cx + dx),
                       color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(math.ceil(min(ys)), math.floor(max(ys)) + 1):
            nodes = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self._span(yy, round(a), round(b), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * r))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color, alpha)

    def to_png(self):
        # Box-average the supersampled buffer down to SIZE.
        raw = bytearray()
        for y in range(SIZE):
            raw.append(0)
            for x in range(SIZE):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                n = SS * SS
                raw += bytes((r // n, g // n, b // n))

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# Palette
WALL_TOP = (255, 214, 165)
WALL_BOT = (255, 183, 140)
FLOOR = (146, 96, 74)
RUG = (94, 124, 160)
RUG_EDGE = (74, 102, 136)
CAT = (244, 141, 52)
CAT_DARK = (214, 106, 32)
CAT_CREAM = (255, 226, 188)
PINK = (240, 140, 150)
CLOCK = (66, 140, 190)
CLOCK_DARK = (44, 104, 148)
FACE = (255, 248, 232)
GOLD = (245, 190, 70)
GOLD_DARK = (205, 150, 40)
INK = (52, 44, 48)
WHITE = (255, 255, 255)
SWEAT = (120, 200, 240)


def draw_cat(c):
    # Curled-up sleeping orange cat, right half, huge.
    c.ellipse(700, 800, 300, 150, (0, 0, 0), 40)      # shadow
    c.ellipse(705, 760, 295, 165, CAT)                  # body
    c.ellipse(730, 815, 205, 92, CAT_CREAM)             # belly
    # Stripes on the back.
    for i, x in enumerate((560, 640, 720, 800, 875)):
        c.ellipse(x, 640 + (i % 2) * 18, 16, 52, CAT_DARK)
    # Tail wrapping around the front.
    c.arc(705, 770, 275, math.radians(15), math.radians(150),
          46, CAT)
    c.arc(705, 770, 275, math.radians(120), math.radians(150),
          46, CAT_DARK)
    # Head resting on paws, left side of the body.
    c.circle(520, 720, 135, CAT)
    c.polygon([(425, 645), (445, 545), (520, 615)], CAT)   # ear L
    c.polygon([(560, 600), (640, 530), (645, 640)], CAT)   # ear R
    c.polygon([(448, 628), (458, 572), (500, 612)], PINK)
    c.polygon([(582, 600), (628, 560), (630, 622)], PINK)
    # One ear twitching: motion ticks beside it.
    for dx, dy in ((-38, -70), (-58, -30), (-52, 14)):
        c.line(640 + dx, 560 + dy, 640 + dx - 26, 560 + dy - 8,
               9, INK)
    # Face: closed blissful eyes, tiny nose, whiskers.
    c.arc(468, 712, 34, math.radians(15), math.radians(165), 10, INK)
    c.arc(578, 712, 34, math.radians(15), math.radians(165), 10, INK)
    c.polygon([(508, 758), (540, 758), (524, 776)], PINK)
    c.arc(508, 778, 17, math.radians(0), math.radians(140), 7, INK)
    c.arc(542, 778, 17, math.radians(40), math.radians(180), 7, INK)
    for dy in (-16, 0, 16):
        c.line(430, 752 + dy, 340, 740 + dy * 2, 5, WHITE)
        c.line(618, 752 + dy, 708, 740 + dy * 2, 5, WHITE)
    # Forehead stripes and cheek blush.
    for x in (492, 524, 556):
        c.ellipse(x, 622, 9, 30, CAT_DARK)
    c.ellipse(438, 762, 30, 16, PINK, 130)
    c.ellipse(612, 762, 30, 16, PINK, 130)
    # Front paws tucked under the chin.
    c.ellipse(470, 852, 72, 34, CAT)
    c.ellipse(585, 852, 72, 34, CAT)
    for x in (448, 472, 563, 587):
        c.line(x, 832, x, 856, 6, CAT_DARK)
    # Dream bubbles drifting up (no letters, just bubbles).
    for cx, cy, r in ((470, 470, 20), (512, 408, 30), (575, 330, 44)):
        c.circle(cx, cy, r, WHITE, 200)
        c.circle(cx - r // 3, cy - r // 3, max(4, r // 4), WHITE)


def draw_clock(c):
    # The hopeless alarm clock, left side, mid-trumpet-blast.
    cx, cy, r = 255, 560, 175
    c.ellipse(cx, 880, 190, 42, (0, 0, 0), 40)          # shadow
    # Legs, knees buckling.
    c.line(cx - 95, cy + 140, cx - 140, 872, 30, CLOCK_DARK)
    c.line(cx + 95, cy + 140, cx + 150, 872, 30, CLOCK_DARK)
    c.ellipse(cx - 150, 880, 48, 18, INK)
    c.ellipse(cx + 160, 880, 48, 18, INK)
    # Bells, one drooping with exhaustion.
    c.line(cx - 110, cy - 130, cx - 165, cy - 205, 18, INK)
    c.line(cx + 110, cy - 130, cx + 185, cy - 165, 18, INK)
    c.ellipse(cx - 185, cy - 225, 78, 52, GOLD)
    c.ellipse(cx - 205, cy - 245, 40, 22, (255, 226, 140))
    c.ellipse(cx + 215, cy - 150, 74, 50, GOLD)
    c.ellipse(cx + 195, cy - 170, 38, 20, (255, 226, 140))
    # Hammer between the bells, mid-ring.
    c.line(cx, cy - 165, cx + 42, cy - 240, 14, INK)
    c.circle(cx + 48, cy - 248, 20, GOLD_DARK)
    # Body and face.
    c.circle(cx, cy, r, CLOCK)
    c.circle(cx, cy, r - 26, FACE)
    # Hour ticks (dots, not numerals).
    for k in range(12):
        a = k * math.pi / 6
        big = k % 3 == 0
        c.circle(cx + (r - 58) * math.sin(a),
                 cy - (r - 58) * math.cos(a),
                 11 if big else 6, INK)
    # Hands pointing at a very early hour.
    c.line(cx, cy, cx + 8, cy - 92, 16, INK)
    c.line(cx, cy, cx + 74, cy + 40, 12, CLOCK_DARK)
    c.circle(cx, cy, 15, GOLD_DARK)
    # Exhausted face: half-mast eyelids glancing at the cat,
    # wavy mouth blowing.
    for ex in (cx - 72, cx + 72):
        c.circle(ex, cy - 62, 30, WHITE)
        c.circle(ex + 12, cy - 56, 13, INK)
        c.rect(ex - 32, cy - 96, 64, 30, FACE)
        c.line(ex - 32, cy - 66, ex + 32, cy - 66, 8, INK)
    c.circle(cx + 118, cy + 78, 26, (150, 90, 90))      # blowing lips
    c.circle(cx + 118, cy + 78, 13, (110, 60, 60))
    c.ellipse(cx - 108, cy + 66, 30, 16, PINK, 150)     # flushed cheek
    # Arm holding the trumpet up to its mouth, aimed at the cat.
    c.line(cx + 150, cy + 90, cx + 235, cy + 60, 26, CLOCK_DARK)
    c.polygon([(cx + 140, cy + 66), (cx + 330, cy + 6),
               (cx + 330, cy + 128)], GOLD)
    c.ellipse(cx + 330, cy + 67, 20, 62, GOLD_DARK)
    c.ellipse(cx + 330, cy + 67, 11, 44, (160, 110, 30))
    c.rect(cx + 128, cy + 62, 26, 12, GOLD_DARK)
    # Other arm flailing a feather duster at the cat.
    c.line(cx - 155, cy + 60, cx - 215, cy - 60, 26, CLOCK_DARK)
    c.line(cx - 215, cy - 60, cx - 185, cy - 190, 12, (150, 105, 60))
    for dx, dy in ((-30, -235), (0, -255), (30, -235),
                   (-42, -205), (42, -205)):
        c.ellipse(cx - 185 + dx, cy + dy, 20, 44, WHITE, 230)
    # Sound arcs blasting from the trumpet toward the cat.
    for rr, alpha in ((70, 220), (125, 170), (185, 120)):
        c.arc(cx + 345, cy + 67, rr, math.radians(-52),
              math.radians(52), 13, (230, 90, 70), alpha)
    # Sweat drops flying off.
    for dx, dy in ((-215, -120), (-245, -40), (150, -285),
                   (215, -250), (-160, -300)):
        c.polygon([(cx + dx, cy + dy - 26), (cx + dx - 15, cy + dy + 14),
                   (cx + dx + 15, cy + dy + 14)], SWEAT)
        c.circle(cx + dx, cy + dy + 14, 15, SWEAT)


def scene():
    c = Canvas(WALL_TOP)
    c.gradient(0, 0, SIZE, 760, WALL_TOP, WALL_BOT)
    # Window with dawn light, top right.
    c.rect(742, 70, 220, 260, (255, 240, 200))
    c.rect(742, 70, 220, 260, WHITE, 0)
    c.circle(885, 150, 42, (255, 205, 90))
    c.rect(742, 70, 220, 14, (170, 120, 90))
    c.rect(742, 316, 220, 14, (170, 120, 90))
    c.rect(742, 70, 14, 260, (170, 120, 90))
    c.rect(948, 70, 14, 260, (170, 120, 90))
    c.rect(845, 70, 12, 260, (170, 120, 90))
    # Floor and rug.
    c.rect(0, 760, SIZE, SIZE - 760, FLOOR)
    c.ellipse(512, 905, 500, 105, RUG_EDGE)
    c.ellipse(512, 898, 472, 94, RUG)
    draw_cat(c)
    draw_clock(c)
    # Tipped-over empty coffee cup: it has tried everything.
    c.polygon([(120, 930), (205, 918), (198, 968), (128, 976)],
              (240, 240, 245))
    c.ellipse(210, 950, 26, 30, (90, 60, 40), 160)
    return c


def main():
    png = scene().to_png()
    assert len(png) <= 1024 * 1024, len(png)
    folder = "/output" if os.access("/", os.W_OK) else "./output"
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(png)
    print(f"wrote {dest}: {len(png)} bytes, 1024x1024")


if __name__ == "__main__":
    main()
