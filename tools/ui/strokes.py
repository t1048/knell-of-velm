"""線と円だけで絵を描く土台。4 倍の大きさで描いて縮め、縁をなめらかにする（docs/design/ui.md 7 章）。
座標は、絵の高さを 128 とした px。文字も線分で作り、書体の形は使わない。"""
import math

from PIL import Image, ImageDraw

SCALE = 4
HEIGHT = 128
LINE = (0xE6, 0xEA, 0xE4, 255)
DARK = (0x0A, 0x15, 0x1C, 217)  # 濃さ 0.85
WIDTH = 9


def arc(cx, cy, rx, ry, start, end, steps=24):
    """度。0 が右、90 が下。"""
    return [(cx + rx * math.cos(math.radians(start + (end - start) * i / steps)),
             cy + ry * math.sin(math.radians(start + (end - start) * i / steps))) for i in range(steps + 1)]


def rounded(x0, y0, x1, y1, r):
    return (arc(x1 - r, y0 + r, r, r, -90, 0, 8) + arc(x1 - r, y1 - r, r, r, 0, 90, 8)
            + arc(x0 + r, y1 - r, r, r, 90, 180, 8) + arc(x0 + r, y0 + r, r, r, 180, 270, 8))


# 幅 1・高さ 1 の箱の中の線
LETTERS = {
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.2, 0.64), (0.8, 0.64)]],
    "B": [[(0, 0), (0, 1)], [(0, 0), (0.55, 0)] + arc(0.55, 0.24, 0.38, 0.24, -90, 90) + [(0, 0.48)],
          [(0.55, 0.48)] + arc(0.58, 0.74, 0.42, 0.26, -90, 90) + [(0, 1)]],
    "X": [[(0, 0), (1, 1)], [(1, 0), (0, 1)]],
    "Y": [[(0, 0), (0.5, 0.5), (1, 0)], [(0.5, 0.5), (0.5, 1)]],
    "L": [[(0.05, 0), (0.05, 1), (0.95, 1)]],
    "R": [[(0, 1), (0, 0), (0.55, 0)] + arc(0.55, 0.27, 0.42, 0.27, -90, 90) + [(0, 0.54)], [(0.5, 0.54), (1, 1)]],
    "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    "1": [[(0.2, 0.22), (0.55, 0), (0.55, 1)]],
    "2": [arc(0.5, 0.3, 0.45, 0.3, -170, 30) + [(0.05, 1), (1, 1)]],
}


class Canvas:
    def __init__(self, width=HEIGHT):
        self.size = (width, HEIGHT)
        self.image = Image.new("RGBA", (width * SCALE, HEIGHT * SCALE), LINE[:3] + (0,))
        self.draw = ImageDraw.Draw(self.image)

    def fill(self, points, color=LINE):
        self.draw.polygon([(x * SCALE, y * SCALE) for x, y in points], fill=color)

    def line(self, points, width=WIDTH, color=LINE, closed=False):
        points = [(x * SCALE, y * SCALE) for x, y in points]
        if closed:
            points = points + points[:1]
        self.draw.line(points, fill=color, width=round(width * SCALE))
        r = width * SCALE / 2
        for x, y in points:  # 角と端を丸くつなぐ
            self.draw.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def shape(self, points, width=WIDTH):
        """暗い板と白い縁。"""
        self.fill(points, DARK)
        self.line(points, width, closed=True)

    def circle(self, cx, cy, r, width=WIDTH):
        self.shape(arc(cx, cy, r, r, 0, 360, 72), width)

    def dot(self, cx, cy, r, color=LINE):
        self.fill(arc(cx, cy, r, r, 0, 360, 36), color)

    def text(self, text, cx, cy, height, width=WIDTH, aspect=0.66, gap=0.34):
        """中央ぞろえ。"""
        w = height * aspect
        widths = [w * (0.6 if c == "1" else 1) for c in text]
        x = cx - (sum(widths) + height * gap * (len(text) - 1)) / 2
        for c, cw in zip(text, widths):
            for stroke in LETTERS[c]:
                self.line([(x + px * cw, cy - height / 2 + py * height) for px, py in stroke], width)
            x += cw + height * gap

    def arrow(self, cx, cy, way, size=11):
        """塗った三角。way は left right up down。"""
        dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[way]
        self.fill([(cx + dx * size, cy + dy * size), (cx - dx * size * 0.6 + dy * size, cy - dy * size * 0.6 + dx * size),
                   (cx - dx * size * 0.6 - dy * size, cy - dy * size * 0.6 - dx * size)])

    def save(self, path):
        # 透明な所の色も白のままなので、縮めても縁が黒ずまない
        self.image.resize(self.size, Image.LANCZOS).save(path, optimize=True)
