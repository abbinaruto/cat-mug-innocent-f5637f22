#!/usr/bin/env python3
"""The cat clearly did not knock over that mug.

A ginger cat sits bolt upright beside a tipped mug and a spreading
coffee spill, halo tilted, eyes sliding sideways, one paw still
resting on the mug it definitely never touched. Coffee paw prints
lead from the spill straight back to the suspect. No caption: the
contrast between the saintly pose and the evidence is the joke.

Standard library only: scanline shapes on a 2x supersampled canvas,
box-downsampled to 1024x1024 and PNG-encoded with zlib.
Deterministic bytes on every run, no assets, no randomness.
"""
import math
import os
import struct
import zlib

SS = 2
SIZE = 1024
W = SIZE * SS


def _rgb(hex_color):
    return bytes((int(hex_color[1:3], 16), int(hex_color[3:5], 16),
                  int(hex_color[5:7], 16)))


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(round(x0 * SS)))
        x1 = min(W - 1, int(round(x1 * SS)))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.buf[start:start + (x1 - x0 + 1) * 3] = color * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        c = _rgb(color)
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, x0, x1, c)

    def vgradient(self, y0, y1, top, bottom):
        t, b = _rgb(top), _rgb(bottom)
        steps = int((y1 - y0) * SS)
        for i in range(steps):
            f = i / max(1, steps - 1)
            c = bytes(int(t[k] + (b[k] - t[k]) * f) for k in range(3))
            self.span(int(y0 * SS) + i, 0, SIZE, c)

    def ellipse(self, cx, cy, rx, ry, color):
        c = _rgb(color)
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, cx - dx, cx + dx, c)

    def polygon(self, points, color):
        c = _rgb(color)
        ys = [p[1] for p in points]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for i in range(len(points)):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % len(points)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], c)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
        for i in range(steps + 1):
            f = i / steps
            self.ellipse(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f,
                         width / 2, width / 2, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) * SS / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def draw(cv):
    # room: warm wall, wooden floor, crooked picture (also not the cat)
    cv.vgradient(0, 700, "#f7e8cf", "#efd9b4")
    cv.rect(0, 700, SIZE, SIZE, "#b07a45")
    for i in range(6):
        cv.rect(0, 716 + i * 52, SIZE, 720 + i * 52, "#9c6836")
    cv.rect(0, 688, SIZE, 702, "#fff6e3")
    cv.polygon([(90, 120), (330, 92), (352, 300), (112, 328)], "#7a4a21")
    cv.polygon([(112, 140), (312, 116), (330, 282), (130, 306)], "#a8d8e8")
    cv.ellipse(220, 190, 42, 42, "#ffd94d")
    cv.polygon([(130, 306), (220, 220), (290, 300), (330, 282)], "#6fae6a")
    # rug
    cv.ellipse(512, 872, 410, 104, "#2e7f86")
    cv.ellipse(512, 872, 356, 84, "#379aa2")
    cv.ellipse(512, 872, 300, 64, "#2e7f86")

    # coffee spill spreading from the mug, with droplets
    cv.ellipse(300, 838, 190, 44, "#5a3317")
    cv.ellipse(210, 866, 120, 30, "#6b3f1d")
    cv.ellipse(420, 862, 90, 24, "#6b3f1d")
    for x, y, r in [(96, 820, 12), (140, 892, 9), (500, 896, 10),
                    (452, 818, 7), (70, 866, 7)]:
        cv.ellipse(x, y, r, r * 0.55, "#5a3317")
    # coffee paw prints leading from the spill to the suspect
    for x, y in [(470, 848), (528, 876), (584, 850)]:
        cv.ellipse(x, y, 17, 12, "#5a3317")
        for dx, dy in [(-16, -14), (-5, -19), (6, -19), (16, -13)]:
            cv.ellipse(x + dx, y + dy, 6, 8, "#5a3317")

    # tipped mug on its side, mouth toward the spill
    cv.arc(430, 742, 44, 40, -1.2, 1.9, 15, "#c63b3b")      # handle
    cv.polygon([(268, 706), (428, 724), (420, 806), (262, 788)], "#e04848")
    cv.polygon([(268, 706), (428, 724), (426, 752), (266, 734)], "#ef6a5e")
    cv.ellipse(266, 747, 26, 42, "#8f2424")                  # mouth rim
    cv.ellipse(264, 747, 17, 33, "#3d2110")                  # coffee inside
    cv.ellipse(348, 762, 34, 20, "#ffffff")                  # mug spot

    # tail curled around the body, striped tip
    cv.arc(648, 800, 190, 92, 0.15, 2.9, 46, "#e8862e")
    cv.arc(648, 800, 190, 92, 2.45, 2.9, 46, "#c96a1b")

    # body, sitting bolt upright and saintly
    cv.ellipse(648, 668, 176, 216, "#f09a3e")
    cv.ellipse(648, 706, 104, 156, "#ffe3bd")                # chest
    for i, y in enumerate([560, 606, 652]):
        cv.arc(520, y, 44, 26, -0.6, 1.2, 13, "#c96a1b")     # flank stripes
        cv.arc(776, y, 44, 26, 1.9, 3.7, 13, "#c96a1b")
    # front legs: one planted, one still resting on the mug
    cv.line(600, 700, 592, 856, 52, "#f09a3e")
    cv.ellipse(590, 868, 44, 20, "#ffe3bd")
    cv.line(560, 680, 448, 742, 48, "#f09a3e")
    cv.ellipse(440, 748, 40, 24, "#ffe3bd")
    for dx in (-18, 0, 18):
        cv.line(440 + dx, 734, 440 + dx, 752, 5, "#c96a1b")

    # head with ears, forehead stripes and a tilted halo
    cv.polygon([(536, 330), (512, 196), (622, 262)], "#f09a3e")
    cv.polygon([(760, 330), (784, 196), (674, 262)], "#f09a3e")
    cv.polygon([(545, 308), (534, 232), (600, 272)], "#f6a8b8")
    cv.polygon([(751, 308), (762, 232), (696, 272)], "#f6a8b8")
    cv.ellipse(648, 392, 162, 148, "#f5a84b")
    cv.ellipse(648, 452, 96, 72, "#ffe3bd")                  # muzzle
    for dx in (-52, 0, 52):
        cv.line(648 + dx, 262, 648 + dx, 306, 13, "#c96a1b")
    cv.arc(648, 196, 104, 30, 0, 6.29, 13, "#ffd94d")        # halo
    cv.arc(648, 196, 104, 30, 0.4, 2.2, 13, "#f2b93c")
    # wide eyes sliding sideways, away from the evidence
    for cx in (584, 712):
        cv.ellipse(cx, 392, 34, 40, "#ffffff")
        cv.ellipse(cx - 15, 396, 15, 24, "#2e7d4f")
        cv.ellipse(cx - 17, 396, 7, 17, "#1c1c1c")
        cv.ellipse(cx - 21, 384, 5, 7, "#ffffff")
    cv.polygon([(632, 448), (664, 448), (648, 466)], "#e87a90")  # nose
    cv.arc(632, 462, 17, 13, 0.2, 2.6, 6, "#8a4b1d")         # innocent mouth
    cv.arc(664, 462, 17, 13, 0.5, 2.9, 6, "#8a4b1d")
    for side in (-1, 1):                                     # whiskers
        for dy, tilt in [(-12, -16), (2, 0), (16, 16)]:
            cv.line(648 + side * 62, 452 + dy,
                    648 + side * 168, 452 + dy + tilt, 4, "#ffffff")


def png_bytes(cv):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    p = base + dx * 3
                    acc[0] += cv.buf[p]
                    acc[1] += cv.buf[p + 1]
                    acc[2] += cv.buf[p + 2]
            raw += bytes(v // (SS * SS) for v in acc)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png_bytes(cv))


if __name__ == "__main__":
    main()
