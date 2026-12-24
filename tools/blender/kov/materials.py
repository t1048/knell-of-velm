"""手続きの素材と、画像への焼き込み (色 / 遮蔽・粗さ・金属 / 法線)。

素材は「色・粗さ・金属・高さ」を返す関数で書く。頂点の値 edge (縁からの距離 m)・wet・wear と、
m 単位の UV (metric) が使えるので、縁の擦れ・彫り線・縫い目を部品の形に合わせて描ける。
"""
import os

try:
    import bpy
except ModuleNotFoundError:    # check_clips.py は、Blender を起動せずに素材の名前だけを読む
    bpy = None


class S:
    """ノードの出力に四則を付けた薄い包み。"""

    def __init__(self, g, sock):
        self.g, self.s = g, sock

    def _m(self, op, *a):
        return self.g.math(op, self, *a)

    def __add__(self, o): return self._m("ADD", o)
    def __radd__(self, o): return self._m("ADD", o)
    def __sub__(self, o): return self._m("SUBTRACT", o)
    def __rsub__(self, o): return self.g.math("SUBTRACT", o, self)
    def __mul__(self, o): return self._m("MULTIPLY", o)
    def __rmul__(self, o): return self._m("MULTIPLY", o)
    def clamp(self): return self.g.math("MINIMUM", self.g.math("MAXIMUM", self, 0.0), 1.0)
    def step(self, a, b): return self.g.ramp(self, a, b)


class Graph:
    lift = 0.0                      # ゲームへ渡す遮蔽の下限 (0..1)。素材の関数の中で g.lift = .5 のように書く

    def __init__(self, mat):
        self.mat = mat
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.pos = S(self, self.node("ShaderNodeTexCoord").outputs["Object"])
        self.uv = S(self, self.node("ShaderNodeUVMap", uv_map="metric").outputs[0])
        self.edge, self.wet, self.wear = (self._attr(k) for k in ("edge", "wet", "wear"))
        b = self.node("ShaderNodeBevel")
        b.samples = 6
        b.inputs["Radius"].default_value = 0.003
        self.bevel = b.outputs[0]
        geo = self.node("ShaderNodeNewGeometry")
        dot = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.t.links.new(self.bevel, dot.inputs[0])
        self.t.links.new(geo.outputs["Normal"], dot.inputs[1])
        self.convex = (1.0 - S(self, dot.outputs["Value"])).step(0.02, 0.2)   # 角の近く (Cycles だけ)
        ao = self.node("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.05
        self.ao = S(self, ao.outputs["AO"])
        sep = self.node("ShaderNodeSeparateXYZ")
        self.t.links.new(self.uv.s, sep.inputs[0])
        self.u, self.v = S(self, sep.outputs[0]), S(self, sep.outputs[1])

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def _attr(self, name):
        return S(self, self.node("ShaderNodeAttribute", attribute_name=name).outputs["Fac"])

    def put(self, sock, v):
        if isinstance(v, S):
            self.t.links.new(v.s, sock)
        elif isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def math(self, op, *a):
        n = self.node("ShaderNodeMath", operation=op)
        for i, v in enumerate(a):
            self.put(n.inputs[i], v)
        return S(self, n.outputs[0])

    def ramp(self, x, a, b):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], x)
        # 逆向き (a > b) は 1 から引いて表す
        lo, hi = min(a, b), max(a, b)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        r = S(self, n.outputs[0])
        return r if a < b else 1.0 - r

    def noise(self, scale, detail=4.0, rough=0.55, coord=None, stretch=None):
        n = self.node("ShaderNodeTexNoise")
        c = coord or self.pos
        if stretch:
            m = self.node("ShaderNodeMapping")
            self.put(m.inputs["Vector"], c)
            m.inputs["Scale"].default_value = stretch
            c = S(self, m.outputs[0])
        self.put(n.inputs["Vector"], c)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return S(self, n.outputs[0])

    def mix(self, a, b, f):
        n = self.node("ShaderNodeMix", data_type="RGBA")
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return S(self, n.outputs[2])

    def picture(self, img, center, size):
        """基準姿勢の (x, z) へ画像を貼った 0..1 の値。"""
        sep = self.node("ShaderNodeSeparateXYZ")
        self.put(sep.inputs[0], self.pos)
        com = self.node("ShaderNodeCombineXYZ")
        self.put(com.inputs[0], (S(self, sep.outputs[0]) - center[0]) * (1 / size) + 0.5)
        self.put(com.inputs[1], (S(self, sep.outputs[2]) - center[1]) * (1 / size) + 0.5)
        t = self.node("ShaderNodeTexImage", extension="CLIP")
        t.image = img
        self.put(t.inputs[0], S(self, com.outputs[0]))
        return S(self, t.outputs[0])

    def wave(self, x, period):
        """周期 period (m) の 0..1 の波。"""
        return self.math("SINE", x * (6.28318 / period)) * 0.5 + 0.5

    def finish(self, color, rough, metal, height, strength=1.0):
        t = self.t
        self.out = self.node("ShaderNodeOutputMaterial")
        bump = self.node("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 1.0
        self.put(bump.inputs["Height"], height)
        t.links.new(self.bevel, bump.inputs["Normal"])
        p = self.node("ShaderNodeBsdfPrincipled")
        self.put(p.inputs["Base Color"], color)
        self.put(p.inputs["Roughness"], rough)
        self.put(p.inputs["Metallic"], metal)
        t.links.new(bump.outputs[0], p.inputs["Normal"])
        t.links.new(p.outputs[0], self.out.inputs[0])
        orm = self.node("ShaderNodeCombineColor")
        ao2 = self.node("ShaderNodeAmbientOcclusion")
        ao2.samples = 12
        ao2.inputs["Distance"].default_value = 0.12
        shade = S(self, ao2.outputs["AO"])
        if self.lift:                                       # 環境光しか無い部屋で、襞の多い白が沈まないよう、遮蔽に下限を付ける
            shade = shade * (1.0 - self.lift) + self.lift
        self.put(orm.inputs[0], shade)
        self.put(orm.inputs[1], rough)
        self.put(orm.inputs[2], metal)
        self.e_col, self.e_orm = self.node("ShaderNodeEmission"), self.node("ShaderNodeEmission")
        self.put(self.e_col.inputs[0], color)
        self.put(self.e_orm.inputs[0], S(self, orm.outputs[0]))
        self.pbr = p
        self.img = self.node("ShaderNodeTexImage")

    def show(self, what):
        s = {"pbr": self.pbr, "color": self.e_col, "orm": self.e_orm}[what]
        self.t.links.new(s.outputs[0], self.out.inputs[0])


# ---------------------------------------------------------------- 素材
def emblem_image(n=512):
    """割れた鐘と三筋の波の紋 (白い線画)。"""
    import numpy as np
    old = bpy.data.images.get("emblem")
    if old:
        return old
    x, y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    r = np.interp(y, [-.30, -.24, -.10, .15, .40, .56, .66, .70], [.52, .50, .39, .33, .29, .22, .10, 0])
    inside = (y > -.30) & (y < .70)
    line = inside & (np.abs(np.abs(x) - r) < .030 + .02 * (y > .5))
    line |= (np.abs(y + .285) < .028) & (np.abs(x) < .54)
    line |= (np.abs(y + .155) < .012) & (np.abs(x) < r) & inside
    line |= (np.abs(y - .43) < .014) & (np.abs(x) < r) & inside
    line |= np.abs(np.hypot(x, y - .765) - .062) < .022
    line |= np.hypot(x, y + .37) < .055
    crack = np.interp(y, [-.32, -.20, -.10, .02, .12, .24], [.10, .02, .12, .03, .10, .06])
    gap = np.abs(x - crack) < np.interp(y, [-.32, .24], [.060, .012])
    line &= ~(gap & (y < .24) & (y > -.33))
    line |= (np.abs(np.abs(x - crack) - np.interp(y, [-.32, .24], [.060, .010])) < .012) & (y < .24) & (y > -.25)
    for i, yy in enumerate((-.52, -.66, -.80)):
        line |= (np.abs(y - yy - .035 * np.sin(x * 14 + i * 1.6)) < .020) & (np.abs(x) < .66 - .13 * i)
    a = line.astype(np.float32)
    k = np.array([1, 2, 1]) / 4
    for ax in (0, 1):
        a = np.apply_along_axis(np.convolve, ax, a, k, "same")
    img = bpy.data.images.new("emblem", n, n, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.stack([a, a, a, np.ones_like(a)], -1).astype(np.float32).ravel())
    img.update()
    img.pack()
    return img


def metal(g, base, bright, dark, verdigris=None, rust=None, rough=0.36, metalness=0.9, groove=True, verd=1.0, scratch=(1, 1, 9), scratch_h=0.00022):
    n1, n2, n3 = g.noise(6, 5), g.noise(38, 4), g.noise(150, 2)
    cav = 1.0 - g.ao
    streak = g.noise(14, 3, stretch=(6.0, 6.0, 0.7))        # 縦に流れる汚れ
    c = g.mix(dark, base, (n1 * 0.7 + n2 * 0.5 - cav * 0.8).step(0.28, 0.68))
    grime = (cav * 1.5 + (n2 - 0.5) * 0.7 + (streak - 0.5) * 0.9).step(0.35, 0.95)
    c = g.mix(c, tuple(x * 0.35 for x in dark), grime * 0.75)
    pat = grime * 0.0
    if verdigris or rust:
        pat = ((cav * 1.3 + (streak - 0.5) * 1.8 + (n1 - 0.5) * 1.3 + g.wet * 0.35) * verd).step(0.32, 0.72) * n2.step(0.32, 0.58)
        c = g.mix(c, verdigris or rust, pat * 0.8)
    line = grime * 0.0
    if groove:                                              # 縁に沿う 2 本の彫り線
        line = g.edge.step(0.0085, 0.0100) * g.edge.step(0.0125, 0.0110)
        c = g.mix(c, tuple(x * 0.3 for x in dark), line * 0.85)
    worn = ((g.edge.step(0.0045, 0.0012) * 0.8 + g.convex) * n2.step(0.30, 0.55) + (g.wear - 0.5) * n1.step(0.5, 0.75)).clamp()
    worn = (worn * (1.0 - pat * 0.6)).clamp()
    c = g.mix(c, bright, worn * 0.85)
    r = (rough + (n2 - 0.5) * 0.25 + (n3 - 0.5) * 0.12 + pat * 0.40 + grime * 0.18 - worn * 0.10).clamp()
    m = (metalness - pat * 0.75 - grime * 0.25).clamp()
    dent = g.noise(16, 2)
    h = dent * 0.0016 + n3 * 0.00025 + pat * n3 * 0.0010 - line * 0.0012 + g.noise(60, 2, stretch=scratch) * scratch_h
    g.finish(c, r, m, h)


def cloth(g, dark, light, trim=None, wet_dark=0.5, salt=0.0, quilt=0.0, weave=0.008, rough=0.86, emblem=None, emblem_at=((0.0, 0.80), 0.40)):
    n1, n2 = g.noise(5, 5), g.noise(60, 3)
    fiber = g.noise(1.0, 3, coord=g.uv, stretch=(260, 26, 1)) * 0.5 + g.noise(1.0, 3, coord=g.uv, stretch=(26, 260, 1)) * 0.5
    c = g.mix(dark, light, (n1 * 0.9 + (fiber - 0.5) * 1.1 + g.ao * 0.25).step(0.35, 0.95))
    c = g.mix(c, tuple(x * 1.7 + 0.015 for x in light), g.edge.step(0.007, 0.0015) * n2.step(0.35, 0.6) * 0.7)
    wet = (g.wet + (n1 - 0.5) * 0.55).step(0.25, 0.75)
    c = g.mix(c, tuple(x * wet_dark for x in dark), wet * 0.8)
    r = (rough + (fiber - 0.5) * 0.15 - wet * 0.42).clamp()
    h = fiber * 0.0012 + g.wave(g.u, weave) * g.wave(g.v, weave) * 0.0004 + g.noise(22, 3) * 0.0022
    m = n1 * 0.0
    if quilt:
        d1 = g.math("ABSOLUTE", g.math("SINE", (g.u + g.v) * (3.14159 / quilt)))
        d2 = g.math("ABSOLUTE", g.math("SINE", (g.u - g.v) * (3.14159 / quilt)))
        q = g.math("MINIMUM", d1, d2)
        h = h + q.step(0.0, 0.75) * 0.0045
        c = g.mix(c, tuple(x * 0.4 for x in dark), q.step(0.16, 0.02) * 0.8)
    if salt:                                                # 潮が乾いた白い線
        line = (g.wet + (n1 - 0.5) * 0.5)
        band = line.step(0.52, 0.60) * line.step(0.72, 0.62)
        c = g.mix(c, (0.27, 0.32, 0.32), (band * (n2 * 0.6 + g.noise(16, 4) * 0.6).step(0.45, 0.80) * salt).clamp())
        r = (r + band * 0.25).clamp()
    if emblem:                                              # 背に縫い取った、割れた鐘の紋
        k = g.picture(emblem_image(), center=emblem_at[0], size=emblem_at[1]) * n2.step(0.30, 0.52) * (n1 * 0.7 + 0.35)
        c = g.mix(c, emblem, k.clamp())
        h = h + k * 0.0012
    if trim:
        b = g.edge.step(0.011, 0.013) * g.edge.step(0.025, 0.023) * n2.step(0.22, 0.42)
        c = g.mix(c, trim, b * 0.9)
        h = h + b * 0.0010
    c = g.mix(c, tuple(x * 0.25 for x in dark), (1.0 - g.ao).step(0.35, 0.95) * 0.7)
    g.finish(c, r, m, h)


def leather(g, dark, light, rough=0.55, stitch=True, wrap=0.0):
    n1, n2 = g.noise(10, 5), g.noise(110, 3)
    c = g.mix(dark, light, (n1 * 0.9 + n2 * 0.3 - (1.0 - g.ao) * 0.7).step(0.35, 0.85))
    worn = (g.edge.step(0.006, 0.001) * 0.7 + g.convex * 0.8) * n2.step(0.35, 0.6)
    c = g.mix(c, tuple(x * 2.0 + 0.02 for x in light), worn.clamp() * 0.7)
    h = n2 * 0.0009 + g.noise(26, 3) * 0.0022
    if stitch:
        s = g.edge.step(0.006, 0.0068) * g.edge.step(0.0090, 0.0082) * g.wave(g.u + g.v, 0.010).step(0.35, 0.55)
        c = g.mix(c, (0.20, 0.17, 0.12), s * 0.8)
        h = h + s * 0.0010
    if wrap:
        w = g.math("ABSOLUTE", g.math("SINE", (g.v + g.u * 0.35) * (3.14159 / wrap)))
        h = h + w.step(0.0, 0.8) * 0.0030
        c = g.mix(c, tuple(x * 0.3 for x in dark), w.step(0.25, 0.03) * 0.9)
    r = (rough + (n2 - 0.5) * 0.3 - g.wet * 0.2).clamp()
    g.finish(c, r, n1 * 0.0, h)


def wood(g, dark, light, rough=0.80, crack=1.0, fine=1.0, moss=None, salt=0.0, edge_salt=0.0):
    """水に晒された木・藁。木目は格子の縦 (UV の v) に沿う。moss は濡れた所に付く藻の色、edge_salt は縁に残る塩の白さ。"""
    n1, n2 = g.noise(5, 5), g.noise(46, 3)
    grain = g.noise(1.0, 4, coord=g.uv, stretch=(70 * fine, 3.2 * fine, 1))
    fib = g.noise(1.0, 3, coord=g.uv, stretch=(330 * fine, 12 * fine, 1))
    c = g.mix(dark, light, (grain * 0.9 + (n1 - 0.5) * 0.7 + (fib - 0.5) * 0.6 + g.ao * 0.2).step(0.30, 0.95))
    worn = (g.edge.step(0.010, 0.001) * 0.6 + g.convex * 0.7) * n2.step(0.35, 0.62)
    c = g.mix(c, tuple(x * 1.55 + 0.02 for x in light), worn.clamp() * 0.75)
    wet = (g.wet + (n1 - 0.5) * 0.55).step(0.25, 0.80)
    c = g.mix(c, tuple(x * 0.55 for x in dark), wet * 0.62)
    if moss:
        c = g.mix(c, moss, wet * (n2 * 0.6 + g.noise(13, 4) * 0.7).step(0.55, 0.85) * 0.75)
    split = g.math("ABSOLUTE", g.noise(1.0, 2, coord=g.uv, stretch=(26, 0.9, 1)) - 0.5).step(0.016, 0.003) * n1.step(0.42, 0.55) * crack
    c = g.mix(c, tuple(x * 0.22 for x in dark), split * 0.9)
    r = (rough + (fib - 0.5) * 0.2 - wet * 0.38).clamp()
    if salt:
        line = g.wet + (n1 - 0.5) * 0.5
        band = line.step(0.42, 0.52) * line.step(0.74, 0.60)
        c = g.mix(c, (0.40, 0.45, 0.45), (band * (n2 * 0.6 + g.noise(16, 4) * 0.6).step(0.45, 0.80) * salt).clamp())
    if edge_salt:
        k = (g.edge.step(0.050, 0.006) + (n2 - 0.5) * 0.9 + (g.noise(17, 4) - 0.5) * 1.2).step(0.45, 0.80) * edge_salt
        c = g.mix(c, (0.52, 0.58, 0.57), k.clamp())
        r = (r + k * 0.2).clamp()
    c = g.mix(c, tuple(x * 0.2 for x in dark), (1.0 - g.ao).step(0.35, 0.95) * 0.75)
    g.finish(c, r, n1 * 0.0, grain * 0.0030 + fib * 0.0009 - split * 0.0040 + n2 * 0.0006)


def plain(g, color, rough=0.9):
    n = g.noise(40, 2)
    g.finish(g.mix(tuple(x * 0.7 for x in color), color, n), n * 0.1 + rough - 0.05, n * 0.0, n * 0.0002)


def dusty(g, fn, dust=.6, tone=(.36, .385, .375), up=.8, rim=0.0, cut=(.18, .80), **kw):
    """どの素材にも、石の粉と乾いた塩を上からかぶせる。上を向いた所と、まだらな所が白い。rim は、角の近くに足す量。
    cut は白くなり始める所と白くなり切る所。始まりを上げると、白い所が狭くなり、境がはっきりする。"""
    done = g.finish

    def finish(c, r, m, h, *a):
        sep = g.node("ShaderNodeSeparateXYZ")
        g.t.links.new(g.node("ShaderNodeNewGeometry").outputs["Normal"], sep.inputs[0])
        z = type(c)(g, sep.outputs[2])
        n1, n2 = g.noise(7, 5), g.noise(55, 3)
        k = z * up * .5 + (n1 - .5) * 1.5 + (n2 - .5) * .9 + g.ao * .25 - g.wet * .5
        k = ((k + g.convex * rim) if rim else k).step(*cut) * dust
        done(g.mix(c, tone, k), (r + k * .25).clamp(), m * (1.0 - k), h + k * n2 * .0008, *a)
    g.finish = finish
    fn(g, **kw)


def salt(g, deep=(0.20, 0.29, 0.31), white=(0.66, 0.72, 0.72), rough=0.42):
    """塩の結晶と貝。奥は青く沈み、角と先が白い。"""
    n1, n2 = g.noise(14, 4), g.noise(90, 3)
    c = g.mix(deep, white, (g.ao * 0.75 + g.convex * 0.5 + (n1 - 0.5) * 0.9).step(0.30, 0.95))
    c = g.mix(c, tuple(x * 0.35 for x in deep), (1.0 - g.ao).step(0.45, 1.0) * 0.8)
    g.finish(c, (rough + (n2 - 0.5) * 0.5).clamp(), n1 * 0.0, n2 * 0.0012 + n1 * 0.0030)


def wicker(g, dark, light, pitch=0.016):
    """編んだ籠。横の編みひごが、縦の骨を 1 つおきに越える。"""
    n1 = g.noise(12, 4)
    row = g.math("ABSOLUTE", g.math("SINE", g.v * (3.14159 / pitch)))
    cell = g.math("SINE", g.u * (3.14159 / (pitch * 1.8)) + g.math("FLOOR", g.v * (1 / pitch)) * 3.14159)
    h = row.step(0.0, 0.9) * (cell * 0.35 + 0.65)
    c = g.mix(dark, light, (h * 0.75 + (n1 - 0.5) * 0.8 + g.ao * 0.2).step(0.25, 0.95))
    c = g.mix(c, tuple(x * 0.25 for x in dark), row.step(0.35, 0.05) * 0.8)
    g.finish(c, n1 * 0.2 + 0.55, n1 * 0.0, h * 0.0050)


BRASS = dict(base=(0.255, 0.180, 0.085), bright=(0.56, 0.435, 0.235), dark=(0.078, 0.054, 0.030), verdigris=(0.075, 0.165, 0.140), rough=0.43)
LIBRARY = {
    # 名前: (関数, 引数)。敵はここに足すか、同じ関数を別の色で呼ぶ
    "brass": (metal, BRASS),
    "brass_plain": (metal, dict(BRASS, groove=False)),
    "iron": (metal, dict(base=(0.085, 0.090, 0.095), bright=(0.36, 0.36, 0.34), dark=(0.028, 0.030, 0.034), rust=(0.12, 0.052, 0.022), rough=0.42, metalness=0.85, verd=0.75)),
    "steel": (metal, dict(base=(0.36, 0.38, 0.39), bright=(0.72, 0.73, 0.72), dark=(0.13, 0.14, 0.15), rust=(0.13, 0.085, 0.05), rough=0.27, metalness=0.95, groove=False, verd=0.62, scratch=(3, 3, 0.15), scratch_h=0.00012)),
    "cloak": (cloth, dict(dark=(0.016, 0.025, 0.029), light=(0.042, 0.058, 0.062), salt=0.5, wet_dark=0.55)),
    "cloak_back": (cloth, dict(dark=(0.016, 0.025, 0.029), light=(0.042, 0.058, 0.062), salt=0.5, wet_dark=0.55, emblem=(0.30, 0.31, 0.27))),
    "cowl": (cloth, dict(dark=(0.019, 0.030, 0.034), light=(0.050, 0.068, 0.071), wet_dark=0.6)),
    "indigo": (cloth, dict(dark=(0.011, 0.019, 0.058), light=(0.034, 0.054, 0.138))),
    "indigo_trim": (cloth, dict(dark=(0.012, 0.021, 0.064), light=(0.037, 0.059, 0.150), trim=(0.27, 0.215, 0.12), salt=0.3)),
    "padded": (cloth, dict(dark=(0.040, 0.050, 0.080), light=(0.105, 0.125, 0.170), quilt=0.036)),
    "trousers": (cloth, dict(dark=(0.018, 0.021, 0.030), light=(0.046, 0.052, 0.066))),
    "leather": (leather, dict(dark=(0.045, 0.026, 0.015), light=(0.135, 0.078, 0.042))),
    "glove": (leather, dict(dark=(0.026, 0.021, 0.018), light=(0.080, 0.062, 0.048), stitch=False)),
    "grip": (leather, dict(dark=(0.020, 0.026, 0.055), light=(0.060, 0.075, 0.140), stitch=False, wrap=0.012)),
    "cord": (leather, dict(dark=(0.10, 0.075, 0.040), light=(0.27, 0.21, 0.12), stitch=False, wrap=0.010)),
    "salt": (salt, dict()),
    "kelp": (leather, dict(dark=(0.010, 0.022, 0.014), light=(0.040, 0.068, 0.034), stitch=False, rough=0.30)),
    "drowned": (leather, dict(dark=(0.050, 0.075, 0.074), light=(0.165, 0.210, 0.198), stitch=False, rough=0.50)),
    "nail": (leather, dict(dark=(0.120, 0.130, 0.115), light=(0.360, 0.390, 0.350), stitch=False, rough=0.45)),
    "wicker": (wicker, dict(dark=(0.040, 0.040, 0.030), light=(0.150, 0.145, 0.108))),
    "void": (plain, dict(color=(0.004, 0.005, 0.007))),
}


def make(names, extra=None, suffix=""):
    """名前の並びから素材を作る。返り値 {名前: Material}。素材の Graph は GRAPHS に残る。suffix は色違いの素材の名前に付ける。"""
    lib = dict(LIBRARY, **(extra or {}))
    out = {}
    for n in names:
        m = bpy.data.materials.new(n + suffix)
        if m.node_tree is None:
            m.use_nodes = True
        fn, kw = lib[n]
        tone = kw.get("light") or kw.get("base") or kw.get("color") or (.6, .65, .65)
        m.diffuse_color = (*(x**.6 for x in tone), 1)              # 形だけを見る下見 (render.grid の clay) の色
        g = Graph(m)
        fn(g, **kw)
        GRAPHS[n + suffix] = g
        out[n] = m
    return out


GRAPHS = {}


def bake(ob, size, samples, outdir, prefix, colors=None, extra=None):
    """ob の全素材を 3 枚の画像に焼き、1 つの素材に置き換える。返り値は画像の path。
    colors {"b": {素材名: (関数, 引数)}} を渡すと、その素材だけを差し替えた色の画像も焼き、返り値の "materials" に {"b": 素材} で返す
    (遮蔽・粗さ・法線の画像は元と共有する)。"""
    sc = bpy.context.scene
    old = sc.render.engine
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.bake.margin = max(4, size // 170)
    sc.render.bake.use_clear = True
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    hidden = [o for o in sc.objects if o.type == "MESH" and o != ob and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    outdir = os.path.join(outdir, prefix)       # glb の中の画像名はファイル名になるので、名前は color / orm / normal だけにする
    os.makedirs(outdir, exist_ok=True)
    base = list(ob.data.materials)
    images = {}
    for kind, what, typ, ext in [("color", "color", "EMIT", "jpg"), ("orm", "orm", "EMIT", "jpg"), ("normal", "pbr", "NORMAL", "jpg")] + [(f"color_{c}", "color", "EMIT", "jpg") for c in colors or {}]:
        if kind.startswith("color_"):
            lib = colors[kind[6:]]
            alt = make([m.name for m in base if m.name in lib], {**(extra or {}), **lib}, "@" + kind[6:])
            for i, m in enumerate(base):
                ob.data.materials[i] = alt.get(m.name, m)
        gs = [GRAPHS[m.name] for m in ob.data.materials]
        img = bpy.data.images.new(f"{prefix}_{kind}", size, size, alpha=False)
        img.colorspace_settings.name = "sRGB" if kind.startswith("color") else "Non-Color"
        for g in gs:
            g.show(what)
            g.img.image = img
            g.t.nodes.active = g.img
        bpy.ops.object.bake(type=typ)
        path = os.path.join(outdir, f"{kind}.{ext}")
        img.filepath_raw = path
        img.file_format = "JPEG" if ext == "jpg" else "PNG"
        img.save(quality=95 if kind == "normal" else 92) if ext == "jpg" else img.save()
        images[kind] = path
    for o in hidden:
        o.hide_render = False
    sc.render.engine = old
    loaded = {}
    main = apply_baked(images, prefix, loaded)
    if colors:
        images["materials"] = {c: apply_baked({**images, "color": images["color_" + c]}, f"{prefix}_{c}", loaded, "color_" + c) for c in colors}
    ob.data.materials.clear()
    ob.data.materials.append(main)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    ob.data.update()
    return images


def void(name):
    """光の計算をしない黒 (glb の KHR_materials_unlit)。黒い布や金属は、すぐ横の灯の反射で茶色く浮くため。"""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, b = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBackground")      # 背景のシェーダーを、書き出しが unlit として扱う
    b.inputs["Color"].default_value = (0.0006, 0.0008, 0.0011, 1)
    t.links.new(b.outputs[0], out.inputs[0])
    return m


def apply_baked(images, name, loaded, color="color"):
    """焼いた画像を使う素材を作る。loaded: 読み込み済みの画像 (素材どうしで共有する)。"""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, p = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(p.outputs[0], out.inputs[0])

    def tex(kind):
        n = t.nodes.new("ShaderNodeTexImage")
        key = color if kind == "color" else kind
        if key not in loaded:
            loaded[key] = bpy.data.images.load(images[kind], check_existing=False)
            loaded[key].name = key      # 取り込み後の画像は <glb 名>_<kind>.* になる
        n.image = loaded[key]
        n.image.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        return n.outputs[0]
    t.links.new(tex("color"), p.inputs["Base Color"])
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(tex("orm"), sep.inputs[0])
    t.links.new(sep.outputs[1], p.inputs["Roughness"])
    t.links.new(sep.outputs[2], p.inputs["Metallic"])
    nm = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(tex("normal"), nm.inputs["Color"])
    t.links.new(nm.outputs[0], p.inputs["Normal"])
    # 遮蔽は glTF の書き出しが読む決まった名前のグループで渡す
    grp = bpy.data.node_groups.get("glTF Material Output")
    if grp is None:
        grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gn = t.nodes.new("ShaderNodeGroup")
    gn.node_tree = grp
    t.links.new(sep.outputs[0], gn.inputs["Occlusion"])
    return m
