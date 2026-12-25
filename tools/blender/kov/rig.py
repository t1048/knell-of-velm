"""共通の人型骨格。名前は Godot の SkeletonProfileHumanoid に合わせる。

体格 (Build) を変えても、骨の「向き」は変えず「長さ」だけを変える。
だから同じアニメーション (回転キー) を、どの体格でも使い回せる。
"""
from dataclasses import dataclass, field
import numpy as np
from .mathx import norm, ortho, frame, smoothstep, UP, FRONT, LEFT

SIDES = (("Left", 1.0), ("Right", -1.0))
THUMB = [(.022, .026, .010), (.054, .049, .031), (.086, .0465, .0505), (.112, .036, .0525)]      # 斜めに握るときの親指の節 (指先の向き, 親指の側, 手の平の側) m
GRIP_TILT = 18.0  # 握った柄を、指の付け根の向きへ何度倒すか


@dataclass
class Build:
    """体格。長さは m。既定が主人公 (兜の頂で 1.8 m)。"""
    thigh: float = 0.415
    shin: float = 0.405
    ankle: float = 0.095
    foot: float = 0.125
    toe: float = 0.075
    hip_w: float = 0.095
    pelvis: float = 0.10
    spine: float = 0.115
    chest: float = 0.13
    upper: float = 0.165
    neck: float = 0.075
    head: float = 0.27
    shoulder_w: float = 0.19
    arm: float = 0.285
    forearm: float = 0.255
    hand: float = 0.088


@dataclass
class Bone:
    name: str
    parent: str
    head: np.ndarray
    tail: np.ndarray
    z: np.ndarray           # 骨のローカル Z を向ける方向
    deform: bool = True
    R: np.ndarray = field(init=False)

    def __post_init__(self):
        self.head = np.asarray(self.head, float)
        self.tail = np.asarray(self.tail, float)
        self.R = frame(self.tail - self.head, self.z)

    @property
    def dir(self):
        return norm(self.tail - self.head)

    @property
    def length(self):
        return float(np.linalg.norm(self.tail - self.head))


class Rig:
    """骨の並び (親が先)。揺れ骨は add_chain で足す。"""

    def __init__(self, build=None, grip=None):
        """grip: 柄の傾き {"Right": 度}。書かなければ GRIP_TILT。右手を変えると、手は regrip.py が解き直す (武器の位置と向きは変わらない)。"""
        self.build = build or Build()
        self.grip = {"Right": GRIP_TILT, "Left": GRIP_TILT, **(grip or {})}
        self.bones = {}
        self.chains = {}    # 揺れ骨の列: 名前 -> dict(bones=[...], parent=..., **物理の値)
        self.riders = {}    # 背負った物の骨: 名前 -> dict(parent=..., lag=秒, most=度)
        self.girth = 1.0    # 布が当たる体の太さの倍率。大きい敵は、身長の比くらいにする
        self.home = None    # 構えのクリップを返す関数。regrip.py が、始めと終わりの握りをそろえるのに使う
        self.hand = {}      # 手の座標系: 側 -> dict(C, along, thumb, palm, handle)
        self._humanoid()

    def add(self, name, parent, head, tail, z=FRONT, deform=True):
        b = Bone(name, parent, head, tail, np.asarray(z, float), deform)
        self.bones[name] = b
        return b

    def __getitem__(self, name):
        return self.bones[name]

    def add_chain(self, name, parent, points, z=FRONT, **phys):
        """points (n+1 点) をつなぐ n 本の揺れ骨を足す。骨の名前は <name><番号> (根元から 1, 2…)。"""
        names = []
        p = parent
        for i in range(len(points) - 1):
            n = f"{name}{i + 1}"
            self.add(n, p, points[i], points[i + 1], z)
            names.append(n)
            p = n
        self.chains[name] = dict(bones=names, parent=parent, **phys)
        return names

    def add_rider(self, name, parent, head, tail, z=FRONT, lag=.10, most=6.0):
        """背負った重い物の骨。親の向きに lag 秒ほど遅れて付いてくる (most 度まで)。揺れ骨と違い、垂れ下がらない。"""
        self.riders[name] = dict(parent=parent, lag=lag, most=most)
        return self.add(name, parent, head, tail, z)

    def scale(self, k, parts=()):
        """骨格と、できた部品 (Part の並び) をまとめて k 倍にする。形を全部作った後で、身長を決まりの値に合わせるときに使う。
        クリップの側の Rig(BUILD) にも同じ k を掛ける。"""
        for b in self.bones.values():
            b.head, b.tail = b.head * k, b.tail * k
        for h in self.hand.values():
            h["C"], h["wrist"], h["k"] = h["C"] * k, h["wrist"] * k, h["k"] * k
            if "open" in h:
                h["open"] = [p * k for p in h["open"]]
        self.build = Build(**{n: v * k for n, v in vars(self.build).items()})
        self.girth *= k
        for p in parts:
            p.V = p.V * k
        return self

    def _humanoid(self):
        b = self.build
        dl_up, dl_lo = norm([0.035, -0.03, -1]), norm([0.012, 0.055, -1])
        hz = b.ankle - (dl_up * b.thigh + dl_lo * b.shin)[2]
        self.add("Root", None, [0, 0, 0], [0, 0, 0.2], deform=False)
        z = hz + 0.02
        self.add("Hips", "Root", [0, 0, z], [0, 0, z + b.pelvis])
        z += b.pelvis
        for n, p, l in (("Spine", "Hips", b.spine), ("Chest", "Spine", b.chest), ("UpperChest", "Chest", b.upper)):
            self.add(n, p, [0, 0, z], [0, 0, z + l])
            z += l
        neck_z = z
        self.add("Neck", "UpperChest", [0, 0.012, z], [0, 0.0, z + b.neck])
        z += b.neck
        self.add("Head", "Neck", [0, 0.0, z], [0, 0.0, z + b.head])
        for side, s in SIDES:
            m = np.array([s, 1, 1])
            sh = np.array([b.shoulder_w, 0.005, neck_z - 0.045]) * m
            self.add(side + "Shoulder", "UpperChest", np.array([0.035, 0.0, neck_z - 0.04]) * m, sh)
            du, dl = norm([0.70, 0.06, -0.71]) * m, norm([0.62, -0.17, -0.77]) * m
            el = sh + du * b.arm
            wr = el + dl * b.forearm
            self.add(side + "UpperArm", side + "Shoulder", sh, el)
            self.add(side + "LowerArm", side + "UpperArm", el, wr)
            self.add(side + "Hand", side + "LowerArm", wr, wr + dl * b.hand)
            self._hand(side, s, wr, dl)
            hp = np.array([b.hip_w * s, 0.0, hz])
            kn = hp + dl_up * m * b.thigh
            an = kn + dl_lo * m * b.shin
            ball = an + np.array([0.012 * s, -b.foot, -(b.ankle - 0.022)])
            self.add(side + "UpperLeg", "Hips", hp, kn)
            self.add(side + "LowerLeg", side + "UpperLeg", kn, an)
            self.add(side + "Foot", side + "LowerLeg", an, ball, UP)
            self.add(side + "Toes", side + "Foot", ball, ball + np.array([0, -b.toe, 0]), UP)

    def _hand(self, side, s, wrist, along):
        """手は「柄を握った形」を基準姿勢にする。開くときは指の骨を戻し方向へ回す。"""
        k = self.build.hand / 0.088
        thumb = ortho(FRONT, along)
        palm = np.cross(along, thumb)
        if palm[0] * s > 0:
            palm = -palm
        C = wrist + (along * 0.084 + palm * 0.024) * k
        t = np.radians(self.grip[side])
        handle = norm(thumb * np.cos(t) + along * np.sin(t))
        self.hand[side] = dict(C=C, along=along, thumb=thumb, palm=palm, handle=handle, k=k, wrist=wrist, tilt=self.grip[side])
        if side == "Right":
            self.add("WeaponR", "RightHand", C, C + handle * 0.12, along, deform=False)
        else:
            self.add("WeaponL", "LeftHand", C, C + thumb * 0.12, -palm, deform=False)
        for f, off in (("Index", 0.029), ("Middle", -0.012)):
            pts = [self.finger_point(side, a, off) for a in (100, 38, -38, -105)]
            p = side + "Hand"
            for i, seg in enumerate(("Proximal", "Intermediate", "Distal")):
                p = self.add(side + f + seg, p, pts[i], pts[i + 1], thumb).name
        tp = self.thumb_path(side)
        self.add(side + "ThumbProximal", side + "Hand", tp[0], tp[1], along)
        self.add(side + "ThumbDistal", side + "ThumbProximal", tp[1], tp[3], along)

    def finger_point(self, side, deg, off, r=0.0275):
        """柄の中心を回る円弧上の点。deg: 90=手の甲側、0=指先の方向、-90=手のひら側。"""
        h = self.hand[side]
        a = np.radians(deg)
        t = np.radians(h["tilt"])
        c = h["C"] + h["handle"] * off * h["k"] / np.cos(t)
        if h["tilt"] == GRIP_TILT:
            return c + (h["along"] * np.cos(a) - h["palm"] * np.sin(a)) * r * h["k"]
        # 斜めの柄: 指の並ぶ面で切った柄は、指先の向きに長い楕円になる。指の付け根は手に付いたままにする
        r += .002                                   # 太い柄 (大鉈) に食い込まない分
        p = c + (h["along"] * np.cos(a) / np.cos(t) - h["palm"] * np.sin(a)) * r * h["k"]
        root = float(smoothstep(40, 100, deg)) * off * (np.tan(t) - np.tan(np.radians(GRIP_TILT))) * h["k"]
        return p - h["along"] * root

    def thumb_path(self, side):
        h = self.hand[side]
        k, al, th, pa = h["k"], h["along"], h["thumb"], h["palm"]
        w = h["wrist"]
        if h["tilt"] != GRIP_TILT:                  # 斜めの柄: 親指は、柄の手の平の側を通って、鍔のほうへ伸びる
            return [w + (al * a + th * b + pa * c) * k for a, b, c in THUMB]
        return [w + (al * 0.022 + th * 0.026 + pa * 0.010) * k, w + (al * 0.050 + th * 0.048 + pa * 0.030) * k,
                w + (al * 0.078 + th * 0.047 + pa * 0.053) * k, w + (al * 0.104 + th * 0.034 + pa * 0.057) * k]

    def open_hands(self, curl=(14, 38, 58), reach=1.25, splay=9.0):
        """武器を持たない敵の手: 指を伸ばした鉤爪の形を基準姿勢にする。body.claw_hand と組で使う。
        curl: 3 つの節が手のひら側へ曲がる角度、reach: 指の長さの倍率、splay: 指の開き (度)。骨の名前と数は変えない。"""
        for side, _ in SIDES:
            h = self.hand[side]
            k, al, th, pa, w = h["k"], h["along"], h["thumb"], h["palm"], h["wrist"]
            h["open"] = []
            for i, (off, size) in enumerate(((.0325, .96), (.0110, 1.06), (-.0105, 1.0), (-.0310, .84))):
                fan = np.radians(splay) * (1.5 - i) / 1.5
                p = w + (al * (.088 - .004 * abs(i - 1)) + th * off) * k
                pts = [p]
                for c, seg in zip(np.radians(curl), (.047, .035, .031)):
                    d = norm((al * np.cos(c) + pa * np.sin(c)) * np.cos(fan) + th * np.sin(fan))
                    pts.append(pts[-1] + d * seg * reach * size * k)
                h["open"].append(np.array(pts))
            t0 = w + (al * .020 + th * .024 + pa * .008) * k
            t1 = t0 + norm(al * .75 + th * .75 + pa * .25) * .042 * reach * k
            t2 = t1 + norm(al * .95 + th * .35 + pa * .45) * .036 * reach * k
            h["open"].append(np.array([t0, t1, t2]))
            for f, i in (("Index", 0), ("Middle", 1)):
                for j, seg in enumerate(("Proximal", "Intermediate", "Distal")):
                    b = self.bones[side + f + seg]
                    self.add(b.name, b.parent, h["open"][i][j], h["open"][i][j + 1], th)
            for j, seg in enumerate(("Proximal", "Distal")):
                b = self.bones[side + "Thumb" + seg]
                self.add(b.name, b.parent, h["open"][4][j], h["open"][4][j + 1], al)

    # ---- Blender の Armature を作る ----
    def to_armature(self, name="Armature"):
        import bpy
        from mathutils import Vector
        arm = bpy.data.armatures.new(name)
        ob = bpy.data.objects.new(name, arm)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        for b in self.bones.values():
            e = arm.edit_bones.new(b.name)
            e.head, e.tail = Vector(b.head), Vector(b.tail)
            e.align_roll(Vector(b.R[:, 2]))
            e.use_deform = b.deform
            if b.parent:
                e.parent = arm.edit_bones[b.parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in ob.pose.bones:
            pb.rotation_mode = "QUATERNION"
        return ob
