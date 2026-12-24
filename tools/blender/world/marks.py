"""大きなむらと塩・苔の模様 (kit_overlay)、印 16 個 (kit_marks)、水面 (water_normal)。"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import noise as nz
from noise import spectrum, step

C = 256         # 印 1 個の大きさ
MARKS = ["bell", "broken_bell", "waves", "crack_a", "crack_b", "script_a", "script_b", "clock",
         "window_a", "window_b", "net", "weed_a", "weed_b", "drip_a", "drip_b", "erased"]


def rank(a):
    """値の分布を 0..1 に均す。しきい値がそのまま面積の割合になる。"""
    o = np.empty(a.size)
    o[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size)
    return o.reshape(a.shape)


def overlay():
    """R = 大きなむら、G = 塩、B = 苔と濡れ、A = 細かいむら。どれも面積の割合で効くように均してある。"""
    n = 512
    big = rank(spectrum(201, 1.9, 2, 70, n=n))
    crust = rank(spectrum(202, 1.3, 4, 200, n=n) + .35 * np.abs(spectrum(203, 1.2, 8, 120, n=n)))
    moss = rank(spectrum(204, 1.35, 3, 200, n=n))
    fine = rank(spectrum(205, .8, 12, 250, n=n))
    return np.stack([big, crust, moss, fine], -1)


def draw(fn, k=4):
    im = Image.new("L", (C * k, C * k), 0)
    d = ImageDraw.Draw(im)
    fn(d, C * k)
    return np.asarray(im.resize((C, C), Image.LANCZOS)) / 255


def bell_line(s, cx=.5, top=.16, bottom=.80, half=.30, n=40):
    """鐘の輪郭 (左下から右下まで)。"""
    t = np.linspace(0, 1, n)
    y = bottom + (top - bottom) * t
    w = half * np.where(t < .12, 1 - t * 1.4, np.where(t < .62, .832 - (t - .12) * .36, 0))
    k = t >= .62
    w[k] = half * .652 * np.sqrt(np.clip(1 - ((t[k] - .62) / .38) ** 2, 0, 1))
    left = [((cx - a) * s, b * s) for a, b in zip(w, y)]
    return left + [((cx + a) * s, b * s) for a, b in zip(w[::-1], y[::-1])]


def bell(d, s, broken=False):
    p, w = bell_line(s), int(s * .030)
    d.line(p + [p[0]], fill=255, width=w, joint="curve")
    d.line([(.235 * s, .70 * s), (.765 * s, .70 * s)], fill=255, width=int(s * .018))
    d.ellipse([.455 * s, .075 * s, .545 * s, .165 * s], outline=255, width=int(s * .022))
    d.ellipse([.455 * s, .80 * s, .545 * s, .89 * s], fill=255)
    if broken:
        d.line([(x * s, y * s) for x, y in ((.55, .82), (.50, .66), (.58, .56), (.47, .43), (.53, .34), (.46, .24))], fill=255, width=int(s * .026), joint="curve")


def waves(d, s):
    x = np.linspace(.06, .94, 120)
    for i, y in enumerate((.36, .50, .64)):
        d.line([(a * s, (y + .035 * np.sin((a * 3 + i * .5) * 2 * np.pi)) * s) for a in x], fill=255, width=int(s * .026), joint="curve")


def crack(seed, origin):
    """origin から放射状に走り、枝分かれするひび。"""
    def fn(d, s):
        r = np.random.default_rng(seed)

        def go(x, y, a, length, w):
            while length > 0 and w > .0025:
                q = min(length, r.uniform(.025, .06))
                a2 = a + r.normal(0, .30)
                nx, ny = x + np.cos(a2) * q, y - np.sin(a2) * q
                d.line([(x * s, y * s), (nx * s, ny * s)], fill=255, width=max(2, int(w * s)))
                if r.random() < .16:
                    go(nx, ny, a2 + r.choice([-1, 1]) * r.uniform(.5, 1.0), length * .35, w * .55)
                x, y, length, w = nx, ny, length - q, w * .90
        for a in np.linspace(.12, .88, 6) * np.pi + r.normal(0, .08, 6):
            go(*origin, a, r.uniform(.70, 1.05), .015)
    return fn


def script(seed, rows=4):
    """読めない彫り跡。縦の短い線と弧だけで、文字に見えて文字ではない。"""
    def fn(d, s):
        r, w = np.random.default_rng(seed), int(s * .014)
        for i in range(rows):
            y, x = .17 + i * (.68 / rows), .10
            end = .90 if i < rows - 1 else r.uniform(.5, .7)
            while x < end:
                k, h = r.integers(0, 5), .105
                if k == 0:
                    d.line([(x * s, y * s), (x * s, (y + h) * s)], fill=255, width=w)
                elif k == 1:
                    d.arc([(x - .02) * s, y * s, (x + .035) * s, (y + h) * s], 90, 300, fill=255, width=w)
                elif k == 2:
                    d.line([(x * s, (y + h) * s), ((x + .025) * s, y * s), ((x + .03) * s, (y + h) * s)], fill=255, width=w)
                elif k == 3:
                    d.line([(x * s, y * s), (x * s, (y + h * .6) * s)], fill=255, width=w)
                    d.ellipse([(x - .008) * s, (y + h * .8) * s, (x + .010) * s, (y + h) * s], fill=255)
                else:
                    d.arc([(x - .01) * s, (y + .02) * s, (x + .04) * s, (y + h) * s], 180, 360, fill=255, width=w)
                x += r.uniform(.045, .070) + (.045 if r.random() < .2 else 0)
    return fn


def clock(d, s):
    d.ellipse([.06 * s, .06 * s, .94 * s, .94 * s], outline=255, width=int(.025 * s))
    d.ellipse([.17 * s, .17 * s, .83 * s, .83 * s], outline=255, width=int(.012 * s))
    for i in range(12):
        a, r0 = i * np.pi / 6, .22 if i % 3 == 0 else .29
        d.line([((.5 + r0 * np.sin(a) * 1.0) * s, (.5 - r0 * np.cos(a)) * s), ((.5 + .33 * np.sin(a)) * s, (.5 - .33 * np.cos(a)) * s)], fill=255, width=int(.02 * s))
    for a, l in ((2.6, .20), (5.1, .28)):
        d.line([(.5 * s, .5 * s), ((.5 + l * np.sin(a)) * s, (.5 - l * np.cos(a)) * s)], fill=255, width=int(.022 * s))


def window(seed):
    def fn(d, s):
        r, x = np.random.default_rng(seed), .06
        while x < .90:
            w = r.uniform(.13, .20)
            t = r.normal(0, .012)
            d.polygon([(x * s, (.05 + r.uniform(0, .05)) * s), (min(x + w, .95) * s, (.05 + r.uniform(0, .05)) * s),
                       (min(x + w + t, .95) * s, (.95 - r.uniform(0, .06)) * s), ((x + t) * s, (.95 - r.uniform(0, .06)) * s)], fill=255)
            x += w + .018
        a = .30 if seed % 2 else .62
        d.polygon([(.02 * s, a * s), (.98 * s, (a + .10) * s), (.98 * s, (a + .20) * s), (.02 * s, (a + .10) * s)], fill=255)
    return fn


def net(d, s):
    for i in range(-10, 21):
        for sgn in (1, -1):
            y = np.linspace(0, 1, 40)
            d.line([((i / 10 + sgn * a + .012 * np.sin(a * 20 + i)) * s, a * s) for a in y], fill=255, width=int(.010 * s))


def strands(seed, count, long, wide):
    """上から垂れる海藻・塩。"""
    def fn(d, s):
        r = np.random.default_rng(seed)
        for x in np.linspace(.08, .92, count) + r.normal(0, .02, count):
            n, ph = 30, r.uniform(0, 6)
            t = np.linspace(0, 1, n)
            l, w = r.uniform(.35, 1) * long, wide * r.uniform(.6, 1.3)
            px = x + .025 * t * np.sin(t * 7 + ph)
            hw = w * (1 - t ** 1.6) * (1 + .25 * np.sin(t * 24 + ph))
            d.polygon([((a - b) * s, c * l * s) for a, b, c in zip(px, hw, t)] + [((a + b) * s, c * l * s) for a, b, c in zip(px[::-1], hw[::-1], t[::-1])], fill=255)
    return fn


def erased(d, s):
    script(99, 2)(d, s)


def marks():
    """R・G = 法線、B = 明るさ、A = 抜き。4 x 4 に並べる。"""
    fns = [bell, lambda d, s: bell(d, s, True), waves, crack(3, (.5, 1.0)), crack(8, (.5, 1.0)), script(21), script(22), clock,
           window(1), window(2), net, strands(5, 11, .95, .022), strands(6, 7, .80, .034), strands(7, 13, .85, .020), strands(8, 8, .95, .032), erased]
    out = np.zeros((C * 4, C * 4, 4))
    chip = spectrum(301, .9, 6, 200, n=C)
    for i, fn in enumerate(fns):
        a = draw(fn)
        carved = MARKS[i] in ("bell", "broken_bell", "waves", "crack_a", "crack_b", "script_a", "script_b", "clock", "erased")
        if MARKS[i] == "erased":                     # 削られた名前: 荒い削り跡が文字を消す
            scrape = step(spectrum(303, .8, 4, 100, (.2, 1), n=C), .2, 1.1)
            y, x = np.mgrid[0:C, 0:C] / C
            zone = step(.42 - np.abs(x - .5), 0, .1) * step(.20 - np.abs(y - .34), 0, .08)
            a = np.clip(a * (1 - scrape) + scrape * zone * .8, 0, 1)
        a = np.clip(a - .55 * step(chip, 1.1, 1.8) * (a > .1), 0, 1) if carved else a
        h = gaussian_filter(a, 1.3) * (-1 if carved else 1)
        if MARKS[i].startswith("window"):
            h = h + .10 * spectrum(311 + i, .9, 6, 200, (1, .05), n=C) * a
        nrm = nz.normal(h * .010, 1.0)
        tone = np.clip(.5 + .10 * chip + (.25 if not carved else -.05), 0, 1)
        r, c = divmod(i, 4)
        alpha = gaussian_filter(a, .7) if not carved else np.clip(gaussian_filter(a, 1.4) * 1.5, 0, 1)
        out[r * C:(r + 1) * C, c * C:(c + 1) * C] = np.dstack([nrm[..., 0], nrm[..., 1], tone, alpha])
    return out


def water():
    n = 512
    h = .5 * spectrum(401, 2.0, 3, 40, n=n) + .35 * spectrum(402, 1.6, 6, 90, (1, .6), n=n)
    return nz.normal(h * .030, 4.0)
