"""12 の面。どれも (色 (線形 RGB), 粗さ, 高さ m) を返す。並びの番号 = kit.gdshader の層の番号 (art.md 5 章)。
石の目地は描かない。目地は部品の形で作る (石 1 個ごとに模様の場所をずらすので、描くと石の途中で切れる)。
"""
import numpy as np

import noise as nz
from noise import blur, cells, grid, mix, pick, spectrum, srgb, step, warp

NAMES = ["ashlar", "slab", "rock", "sand", "plaster", "roof_tile", "plank", "iron", "brass", "salt", "cloth", "rope"]
S = np.ones((nz.N, nz.N))


def tone(base, value, warm=None, amount=0.0):
    """base (#色) に明るさの倍率を掛け、warm の所だけ色を寄せる。"""
    c = srgb(base) * value[..., None]
    if warm is not None:
        w = np.clip(warm, -1, 1)[..., None] * amount
        c = c * (1 + w * np.array([1.0, .15, -.9]))
    return c


def cracks(seed, count, width, bend=.012, keep=.5):
    """途切れながら走るひび (0..1)。"""
    _, e, _, _ = cells(seed, count, bend)
    mask = step(spectrum(seed + 5, 1.6, 2, 14), -keep, -keep + .8)
    w = width * (.5 + .8 * step(spectrum(seed + 6, 1.2, 4, 60), -1, 1.5))
    return (1 - step(e, w * .25, w)) * mask


def pits(seed, high, level):
    return step(spectrum(seed, .6, high * .25, high), level, level + .7)


def spall(seed, low, level, sharp=.10):
    """薄く剥がれた所 (0..1)。縁が急で、中は平ら。"""
    a = spectrum(seed, 1.9, low, 180) + .07 * spectrum(seed + 1, .9, 20, 300)
    return step(a, level, level + sharp)


def ashlar():
    fine, mid, big = spectrum(1, 1.0, 40, 420), spectrum(2, 1.7, 5, 90), spectrum(3, 2.2, 1, 7)
    # のみの跡: 斜めの短い筋。所々で消える
    x, y = grid()
    bend = .010 * spectrum(5, 2.0, 2, 14)
    stroke = np.sin((x * 58 + y * 34 + bend * 260 + 1.4 * mid * .3) * 2 * np.pi)
    where = step(spectrum(6, 1.8, 3, 24), -.1, 1.0)
    chisel = np.clip(stroke, -.3, 1) * where
    s1, s2 = spall(8, 3, .85), spall(11, 5, 1.05)
    hole, crack = pits(14, 200, 1.75), cracks(17, 9, .0042, .016, .15)
    hair = cracks(18, 34, .0016, .010, -.35)
    h = .0010 * fine + .0030 * mid + .0011 * chisel - .0075 * s1 - .0055 * s2 - .0035 * hole - .012 * crack - .003 * hair
    lip = np.clip(blur(s1 + s2, 5) - (s1 + s2), 0, 1)           # 剥がれた縁の外側は擦れて明るい
    v = (.86 + .055 * mid + .10 * big + .035 * fine) * (1 - .16 * s1 - .10 * s2) * (1 - .45 * hole) * (1 - .62 * crack) * (1 - .3 * hair) + .16 * lip
    v *= nz.cavity(h, 7, 36)
    c = tone("#747b7d", v, spectrum(20, 2.0, 1, 9), .035)
    streak = step(spectrum(21, 1.5, 2, 200, (1, .10)), .5, 2.2)  # 上から垂れた黒ずみ
    c = c * (1 - .26 * streak[..., None])
    return c, np.clip(.84 + .05 * fine - .06 * lip, .6, 1), h


def slab():
    fine, mid, big = spectrum(31, 1.1, 50, 420), spectrum(32, 1.8, 4, 60), spectrum(33, 2.2, 1, 6)
    worn = step(spectrum(34, 2.2, 2, 12), -.6, 1.0)              # 踏まれて滑らかになった所
    s1 = spall(38, 4, 1.15) * (1 - .6 * worn)
    hole, crack = pits(44, 170, 1.7) * (1 - .8 * worn), cracks(47, 11, .0036, .014, .1)
    hair = cracks(48, 40, .0014, .012, -.4)
    scratch = step(spectrum(49, .5, 30, 420, (.12, 1)), 1.9, 2.6) * worn
    h = (.0009 * fine + .0022 * mid) * (1 - .6 * worn) - .006 * s1 - .003 * hole - .011 * crack - .0028 * hair + .0025 * spectrum(35, 2.6, 1, 6)
    v = (.90 + .05 * mid + .085 * big + .03 * fine + .07 * worn) * (1 - .15 * s1) * (1 - .4 * hole) * (1 - .6 * crack) * (1 - .28 * hair) + .05 * scratch
    v *= nz.cavity(h, 7, 34)
    c = tone("#949896", v, spectrum(50, 2.0, 1, 9), .035)
    return c, np.clip(.74 - .17 * worn + .05 * fine + .1 * s1, .42, .95), h


def rock():
    x, y = grid()
    w = .035 * spectrum(61, 2.0, 1, 12)
    t = (y * 9 + x * 3 + w * 9)                                  # 斜めの層 (つながるように整数)
    k = np.floor(t).astype(int) % 9
    f = t - np.floor(t)
    lay = np.random.default_rng(3).uniform(0, 1, 9)
    edge = step(f, 0, .10) * (1 - step(f, .93, 1.0))
    fine, mid = spectrum(62, 1.1, 40, 400), spectrum(63, 1.8, 3, 80)
    crack = cracks(64, 16, .006, .02, .35)
    s1 = spall(66, 4, .5)
    h = .030 * lay[k] * blur(edge, 3) + .008 * mid + .0014 * fine - .016 * crack - .012 * s1
    v = (.78 + .14 * lay[k] + .06 * mid + .04 * fine) * (1 - .5 * crack) * (1 - .14 * s1) * (.66 + .34 * edge) * nz.cavity(h, 9, 16)
    return tone("#5a6264", v, spectrum(67, 2, 1, 9), .06), np.clip(.88 + .05 * fine, .7, 1), h


def sand():
    x, y = grid()
    w = .020 * spectrum(71, 2.0, 1, 9)
    rip = np.sin((y * 26 + x * 3 + w * 26 * 1.6) * 2 * np.pi)
    rip = np.sign(rip) * np.abs(rip) ** .8 * step(spectrum(72, 2, 1, 7), -1.2, .6)
    ids, e, dx, dy = cells(73, 900, 0)
    size = pick(74, ids, .0, 1) ** 6 * .009
    r = np.hypot(dx, dy)
    stone = step(size - r, 0, .0025)
    fine = spectrum(75, .5, 80, 500)
    h = .0045 * rip + .0007 * fine + .006 * stone + .004 * spectrum(76, 2, 2, 20)
    c = tone("#5d5f58", .86 + .10 * rip + .05 * fine, spectrum(77, 2, 1, 8), .05)
    c = mix(c, srgb("#6f7678") * (.6 + .7 * pick(78, ids))[..., None], stone)
    return c, np.clip(.60 - .14 * step(-rip, 0, 1) + .03 * fine - .1 * stone, .3, .9), h


def plaster():
    fine, mid = spectrum(81, 1.0, 30, 420), spectrum(82, 1.9, 3, 60)
    gone = spall(84, 2, .62, .05)
    ids, e, _, _ = cells(86, 60, .006, stretch=(1, 1.9))
    joint = 1 - step(e, .004, .012)
    crack, hair = cracks(88, 14, .003, .02, .2), cracks(89, 50, .0014, .01, .0)
    under_h = -.022 - .010 * joint + .003 * mid + .0012 * fine
    h = np.where(gone > .5, under_h, .0022 * mid + .0006 * fine - .004 * crack - .002 * hair)
    h = blur(h, .8)
    top = tone("#7f8480", (.90 + .06 * mid + .025 * fine) * (1 - .5 * crack) * (1 - .3 * hair), spectrum(90, 2, 1, 8), .07)
    top *= (1 - .3 * step(spectrum(91, 1.5, 2, 200, (1, .10)), .4, 2.0))[..., None]
    under = tone("#5b6163", (.62 + .4 * pick(92, ids)) * (1 - .55 * joint) * (1 + .05 * mid))
    rim = np.clip(blur(gone, 5) - gone, 0, 1)
    c = mix(top * (1 + .35 * rim)[..., None], under, gone) * nz.cavity(h, 6, 14)[..., None]
    return c, np.clip(.92 + .03 * fine, .7, 1), h


def roof_tile():
    fine, mid = spectrum(101, 1.0, 40, 420), spectrum(102, 1.9, 3, 60)
    s1, hole = spall(104, 6, 1.35), pits(106, 160, 1.9)
    hair = cracks(107, 26, .0018, .012, -.1)
    turn = .0009 * np.sin((grid()[1] * 90 + .3 * mid) * 2 * np.pi)          # ろくろの細い筋
    h = .0022 * mid + .0008 * fine + turn - .006 * s1 - .003 * hole - .003 * hair
    v = (.86 + .10 * mid + .04 * fine) * (1 - .4 * hole) * (1 - .4 * hair) * (1 + .22 * s1) * nz.cavity(h, 6, 34)
    return tone("#39424d", v, spectrum(108, 2, 1, 9), .06), np.clip(.46 + .06 * fine + .34 * s1, .3, .95), h


def plank():
    """板は縦 (画像の上下) に長い。幅 0.2〜0.35 m。"""
    x, y = grid()
    edges = np.cumsum([0, .055, .080, .062, .087, .072, .058, .085, .065, .076, .088, .060, .083, .070])
    edges = edges / edges[-1]
    k = np.clip(np.searchsorted(edges, x, side="right") - 1, 0, 12)
    left, right = edges[k], edges[k + 1]
    d = np.minimum(x - left, right - x)
    r = np.random.default_rng(7)
    lift, shade, off, end = r.uniform(-1, 1, 13)[k], r.uniform(.76, 1.12, 13)[k], r.integers(0, nz.N, 13), r.uniform(0, 1, 13)[k]
    grain = spectrum(111, 1.0, 8, 420, (1, .045))
    wave = spectrum(112, 2.0, 2, 30, (1, .10))
    grain = np.take_along_axis(grain, (np.arange(nz.N)[:, None] + off[k]) % nz.N, 0)
    wave = np.take_along_axis(wave, (np.arange(nz.N)[:, None] + off[k]) % nz.N, 0)
    split = step(np.take_along_axis(spectrum(113, .9, 6, 420, (1, .02)), (np.arange(nz.N)[:, None] + off[k]) % nz.N, 0), 1.75, 2.4)
    gap = 1 - step(d + .0010 * wave, .0010, .0036)
    dy = np.abs((y - end + .5) % 1 - .5)
    butt = 1 - step(dy, .0008, .0028)                                      # 板の継ぎ目
    nail = np.zeros_like(x)
    for side in (.25, .75):
        nx, ny = left + (right - left) * side, np.minimum(np.abs(dy - .022), 1)
        nail = np.maximum(nail, 1 - step(np.hypot(x - nx, ny), .0018, .0030))
    h = .0020 * grain + .0030 * wave + .0035 * lift - .016 * np.maximum(gap, butt) - .006 * split + .003 * nail
    h = h - .004 * (1 - step(d, 0, .012))                                  # 角は丸く減る
    v = shade * (.84 + .13 * grain + .10 * wave) * (1 - .75 * np.maximum(gap, butt)) * (1 - .5 * split) * nz.cavity(h, 5, 30)
    c = tone("#5f5b54", v, wave, .05)
    stain = step(np.where(dy < .5, nail, 0) + blur(nail, 9) * 3, .15, 1)
    c = mix(c, srgb("#2a2826") * S[..., None], np.clip(stain * .6 + nail * .4, 0, .9))
    return c, np.clip(.76 - .06 * grain, .5, 1), h


def iron():
    ids, e, dx, dy = cells(121, 1500, .003)
    dent = np.hypot(dx, dy) / .020
    fine, mid = spectrum(122, .9, 40, 420), spectrum(123, 1.8, 3, 60)
    rust = step(spectrum(124, 1.5, 3, 160) + .3 * fine, .5, 1.5)
    h = .0016 * np.clip(dent, 0, 1) ** 2 + .0009 * mid + .0010 * rust * (1 + fine)
    v = (.92 + .12 * mid + .04 * fine) * nz.cavity(h, 6, 60)
    c = mix(tone("#474c50", v), tone("#25282a", 1 + .25 * fine, S, .10), rust)
    return c, np.clip(.46 + .05 * fine + .36 * rust, .3, .95), h


def brass():
    x, y = grid()
    line = spectrum(131, .7, 20, 420, (.03, 1))
    fine, mid = spectrum(132, .9, 40, 420), spectrum(133, 1.8, 3, 50)
    run = step(spectrum(134, 1.4, 2, 220, (1, .07)) + .45 * mid, .35, 1.5)      # 上から流れる緑青
    ids, _, dx, dy = cells(135, 500, .002)
    dent = np.clip(np.hypot(dx, dy) / .03, 0, 1) ** 2
    h = .00012 * line + .0014 * dent + .0010 * mid + .0008 * run * (1 + fine)
    v = (.86 + .13 * mid + .018 * line) * nz.cavity(h, 6, 60)
    c = mix(tone("#78694a", v), tone("#4f6e66", .85 + .14 * fine + .1 * mid), run * .85)
    return c, np.clip(.46 + .02 * line + .05 * mid + .40 * run, .3, .95), h


def salt():
    h, v, turn = np.zeros((nz.N, nz.N)), 1.0, []
    for s, count, size in ((141, 420, .011), (143, 2600, .0045)):
        ids, e, dx, dy = cells(s, count, .0015)
        a, k = pick(s + 1, ids, 0, 2 * np.pi), pick(s + 2, ids, .15, .55)
        face = (dx * np.cos(a) + dy * np.sin(a)) * nz.M * k              # 結晶 1 つごとに傾いた面
        h = h + face + size * pick(s + 3, ids) - size * .7 * (1 - step(e, 0, .0035))
        v = v * (.88 + .20 * pick(s + 4, ids)) * (.74 + .26 * step(e, 0, .0045))
    mid = spectrum(147, 2, 2, 20)
    c = mix(srgb("#8e9a9a") * S[..., None], srgb("#d2d9d6") * S[..., None], np.clip(v * .95 + .10 * mid, 0, 1)) * (.62 + .42 * np.clip(v, 0, 1.2))[..., None]
    return c * nz.cavity(h, 6, 16)[..., None], np.clip(.40 + .08 * spectrum(148, 1, 30, 300), .2, .7), blur(h, .6)


def cloth():
    x, y = grid()
    warp_, weft = np.sin(x * 256 * 2 * np.pi), np.sin(y * 256 * 2 * np.pi)
    check = np.where(((np.floor(x * 512) + np.floor(y * 512)) % 2) > 0, warp_ * .5 + .5, weft * .5 + .5)
    slub = spectrum(151, .8, 20, 400, (.05, 1)) + spectrum(152, .8, 20, 400, (1, .05))
    mid = spectrum(153, 1.9, 2, 40)
    line = step(np.sin((y * 5 + .25 * mid * .3) * 2 * np.pi), .90, 1.0)       # 横に潮の線
    hole = pits(154, 60, 2.5)
    h = .0008 * check + .0005 * slub + .003 * mid - .003 * hole
    v = (.82 + .10 * check + .06 * slub + .10 * mid) * (1 - .6 * hole)
    c = mix(tone("#4a5157", v), srgb("#8e9a9a") * (.6 + .4 * check)[..., None], line * .30)
    return c, np.clip(.95 + .02 * slub, .8, 1), h


def rope():
    x, y = grid()
    t = x * 24 + y * 24                                                     # 斜めのより
    k, f = np.floor(t).astype(int) % 24, t - np.floor(t)
    round_ = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1))
    fib = np.sin((x * 24 * 9 - y * 24 * 3 + .4 * spectrum(161, 1.4, 8, 90)) * 2 * np.pi)
    fine = spectrum(162, .6, 60, 500)
    h = .020 * round_ + .0016 * fib + .0010 * fine
    v = (.42 + .58 * round_) * (.92 + .10 * fib + .07 * fine)
    return tone("#6a645a", v, spectrum(163, 2, 1, 9), .05), np.clip(.92 + .03 * fine, .8, 1), h
