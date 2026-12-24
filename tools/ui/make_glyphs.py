"""ボタンの絵 45 枚を assets/ui/glyphs/ に作る（docs/design/ui.md 7 章）。
使い方: .venv/Scripts/python tools/ui/make_glyphs.py [一覧の画像の保存先]
キーの枠だけは幅が 128・192・320 px。文字はゲームの側で重ねる。"""
import sys
from pathlib import Path

from PIL import Image

from strokes import DARK, LINE, Canvas, arc, rounded

OUT = Path(__file__).resolve().parents[2] / "assets/ui/glyphs"
C = 64
BODY = rounded(34, 12, 94, 116, 28)  # マウスの形
glyphs = {}


def glyph(name, width=128):
    glyphs[name] = Canvas(width)
    return glyphs[name]


def face(name):
    canvas = glyph(name)
    canvas.circle(C, C, 53)
    return canvas


def buttons():
    for letter in "ABXY":
        face("xb_" + letter.lower()).text(letter, C, C, 48, 10, 0.8)
    face("ps_cross").line([(43, 43), (85, 85)])
    glyphs["ps_cross"].line([(85, 43), (43, 85)])
    face("ps_circle").line(arc(C, C, 24, 24, 0, 360, 48))
    face("ps_square").line([(43, 43), (85, 43), (85, 85), (43, 85)], closed=True)
    face("ps_triangle").line([(64, 36), (90, 80), (38, 80)], closed=True)

    bumper = arc(34, 58, 26, 26, 180, 270, 10) + arc(94, 58, 26, 26, 270, 360, 10) + rounded(8, 40, 120, 98, 12)[9:27]
    trigger = arc(40, 34, 24, 24, 180, 270, 10) + arc(88, 34, 24, 24, 270, 360, 10) \
        + [(112, 72), (100, 96), (64, 119), (28, 96), (16, 72)]
    for name, shape, y in (("xb_lb", bumper, 66), ("xb_rb", bumper, 66), ("ps_l1", bumper, 66), ("ps_r1", bumper, 66),
                           ("xb_lt", trigger, 59), ("xb_rt", trigger, 59), ("ps_l2", trigger, 59), ("ps_r2", trigger, 59)):
        canvas = glyph(name)
        canvas.shape(shape)
        canvas.text(name[3:].upper(), C, y, 38)

    view = face("xb_view")
    view.line([(40, 42), (72, 42), (72, 70), (40, 70)], 7, closed=True)
    view.fill([(56, 58), (90, 58), (90, 88), (56, 88)], DARK[:3] + (255,))
    view.line([(56, 58), (90, 58), (90, 88), (56, 88)], 7, closed=True)
    menu = face("xb_menu")
    for y in (46, 64, 82):
        menu.line([(42, y), (86, y)], 8)
    for name in ("ps_create", "ps_options"):
        canvas = glyph(name)
        canvas.shape(rounded(44, 54, 84, 120, 20))
    for x0, y0, x1, y1 in ((64, 40, 64, 14), (42, 44, 28, 22), (86, 44, 100, 22)):
        glyphs["ps_create"].line([(x0, y0), (x1, y1)], 8)
    for y in (10, 25, 40):
        glyphs["ps_options"].line([(38, y), (90, y)], 7)
    touch = glyph("ps_touch")
    touch.shape(rounded(8, 28, 120, 100, 14))
    touch.dot(C, 58, 10)
    touch.line(arc(C, 58, 22, 22, 20, 160), 6)


def pads():
    for side in "LR":
        name = "pad_%ss" % side.lower()
        stick = glyph(name)
        stick.circle(C, C, 54, 6)
        stick.circle(C, C, 37)
        stick.text(side, C, C, 34)
        press = glyph(name + "_press")
        press.circle(C, 76, 44)
        press.text(side, C, 78, 34)
        press.arrow(C, 14, "down", 14)
    flick = glyph("pad_rs_lr")
    flick.circle(C, C, 36)
    flick.text("R", C, C, 32)
    flick.arrow(14, C, "left", 13)
    flick.arrow(114, C, "right", 13)

    a, b, e, f = 12, 46, 82, 116
    cross = [(b, a), (e, a), (e, b), (f, b), (f, e), (e, e), (e, f), (b, f), (b, e), (a, e), (a, b), (b, b)]
    arms = {"up": (b, a, e, b), "down": (b, e, e, f), "left": (a, b, b, e), "right": (e, b, f, e)}
    for name, lit in (("dpad", ()), ("up", ("up",)), ("down", ("down",)), ("left", ("left",)), ("right", ("right",)),
                      ("lr", ("left", "right"))):
        canvas = glyph("pad_" + name)
        canvas.shape(cross)
        for way in lit:
            x0, y0, x1, y1 = arms[way]
            canvas.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def mouse(name, x=0):
    canvas = glyph("mouse_" + name)
    body = [(px + x, py) for px, py in BODY]
    canvas.fill(body, DARK)
    return canvas, body


def mice():
    for name in ("left", "right", "middle", "wheel_up", "wheel_down", "x1", "x2"):
        canvas, body = mouse(name)
        if name == "left":
            canvas.fill([p for p in body if p[1] <= 54 and p[0] <= 64] + [(64, 12), (64, 54), (34, 54)])
        elif name == "right":
            canvas.fill([(64, 54), (64, 12)] + [p for p in body if p[1] <= 54 and p[0] >= 64] + [(94, 54)])
        canvas.line(body, 8, closed=True)
        if name in ("left", "right"):
            canvas.line([(34, 54), (94, 54)], 7)
            canvas.line([(64, 14), (64, 54)], 7)
        elif name == "middle":
            canvas.line([(64, 34), (64, 52)], 18)
        elif name.startswith("wheel"):
            canvas.line([(64, 52), (64, 66)], 12)
            canvas.arrow(64, 32 if name == "wheel_up" else 88, name[6:].replace("wheel_", ""), 13)
        else:
            canvas.text(name[1], 66, 74, 34)
            y = 50 if name == "x2" else 78
            canvas.line([(22, y - 9), (22, y + 9)], 11)
    for name, ways in (("move", ("left", "right", "up", "down")), ("lr", ("left", "right"))):
        canvas = glyph("mouse_" + name)
        canvas.shape(rounded(44, 32, 84, 96, 19), 7)
        canvas.line([(64, 46), (64, 56)], 7)
        for way in ways:
            canvas.arrow({"left": 18, "right": 110}.get(way, 64), {"up": 14, "down": 114}.get(way, 64), way, 13)


def keys():
    for name, width in (("key_1", 128), ("key_2", 192), ("key_3", 320)):
        canvas = glyph(name, width)
        canvas.shape(rounded(10, 10, width - 10, 118, 20), 7)
        canvas.line([(30, 104), (width - 30, 104)], 4, LINE[:3] + (150,))
    unknown = glyph("unknown")
    unknown.circle(C, C, 53)
    for x in (40, 64, 88):
        unknown.dot(x, 64, 7)


def sheet(path):
    page = Image.new("RGB", (10 * 150, 5 * 150), (70, 104, 118))
    x = y = 0
    for canvas_name in glyphs:
        image = Image.open(OUT / (canvas_name + ".png"))
        if x + image.width + 22 > page.width:
            x, y = 0, y + 150
        page.paste(image, (x + 11, y + 11), image)
        small = image.resize((image.width * 28 // 128, 28), Image.LANCZOS)
        page.paste(small, (x + 110, y + 118), small)
        x += image.width + 22
    page.save(path)


if __name__ == "__main__":
    buttons(), pads(), mice(), keys()
    OUT.mkdir(parents=True, exist_ok=True)
    for key, canvas in glyphs.items():
        canvas.save(OUT / (key + ".png"))
    print("glyphs:", len(glyphs))
    if len(sys.argv) > 1:
        sheet(sys.argv[1])
