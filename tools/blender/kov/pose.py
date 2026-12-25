"""姿勢の計算。高い水準の指示 (腰・背骨・手先・足先の目標) から、全部の骨の向きを解く。

単位は m と度。座標は Blender (前 = -Y、左 = +X)。向きの変化は「基準姿勢からの回転 D」で持つので、
骨の軸の向きを気にせずに書け、体格の違う骨格にもそのまま使える。
"""
import numpy as np
from .mathx import norm, ortho, rot, body_rot, rot_between, frame, mat_to_quat, UP, FRONT, LEFT
from .rig import GRIP_TILT

REST_GRIP = np.radians(72)      # 手首が真っすぐのときの、前腕と柄の角度
WRIST = np.radians(58)          # 手首を曲げてよい角度

# 指示の一覧と既定値。clips.py はこの名前だけを使う
DEFAULTS = dict(
    root=(0, 0, 0),            # 体全体の移動 (世界)。前へ進むときは y を負に
    hips=(0, 0, 0),            # 腰の位置。基準姿勢からのずれ (root から見て)
    hips_rot=(0, 0, 0),        # 前傾, 左向き, 左傾き
    spine=(0, 0, 0),           # 背骨 3 本に配る回転 (腰から見て)
    head=(0, 0, 0),            # 頭の向き (世界で見た絶対の向き)
    footL=(0.13, 0, 0), footR=(-0.13, 0, 0),   # 足の指の付け根の位置 (世界。z は床からの浮き)
    footL_rot=(0, 0, 0), footR_rot=(0, 0, 0),  # かかと上げ +, 左向き, 左傾き
    foot_local=(0,),           # 1 にすると足は tuckL / tuckR に従う (転がり・宙返り)
    tuckL=(0.11, -0.24, -0.42), tuckR=(-0.11, -0.24, -0.42),  # foot_local のときの足の位置 (腰から見て)
    kneeL=(0.12, -1, 0), kneeR=(-0.12, -1, 0),  # 膝の向き (腰から見て)
    handR=(-0.30, -0.15, -0.35), handL=(0.30, -0.15, -0.35),  # 握りの中心。胸 (UpperChest の付け根+0.12m) から見た位置
    blade=(0, -1, 0),          # 剣の向き (胸から見て)
    edge=(0, 0, 0),            # 刃の向き。0 なら前腕から自然に決める
    roll=(0,),                 # 右手の武器を、握ったまま柄の軸で回す角度 (度)。櫂の面のように、手首をひねらずに武器の面だけを変える
    shield=(0.4, -1, 0),       # 盾の面の向き (胸から見て)
    gripL=(0, 0, 0),           # 左手で握る棒や綱の向き (親指の側。胸から見て)。長さ 1 で shield の代わりになり、0〜1 はその割合で混ぜる
    elbowR=(-0.5, 0.5, -1), elbowL=(0.6, 0.4, -1),  # 肘の向き (胸から見て)
    poleL=(0, 0),              # 両手武器: 左手を右手の武器の柄に付ける (割合 0..1, 右手の握りから刃先の向きへ何 m。負なら石突きの側)。handL・shield・gripL より優先
    turnR=(0,), turnL=(0,),    # 柄を握る手を、柄のまわりに回す角度 (度)。柄と前腕が平行に近いとき、手首のひねりを逃がす
    openR=(0,), openL=(0,),    # 指を開く割合。0 = 握り、1 = 手のひらを開く
    shrugR=(0, 0), shrugL=(0, 0),                   # 鎖骨の足し分 (上げ, 前へ) 度
    ground=(0,),               # 1 にすると、体のいちばん低い所が床に着くように腰を上下する
)

# 床に当たる場所 (骨, 骨の頭からのずれ (基準姿勢の向き), 半径)
CONTACTS = [("Head", (0, 0, .13), .155), ("UpperChest", (0, .06, .06), .15), ("Chest", (0, .05, .04), .13), ("Hips", (0, .04, .02), .13),
            ("LeftShoulder", (.15, .02, 0), .10), ("RightShoulder", (-.15, .02, 0), .10),
            ("LeftLowerLeg", (0, 0, 0), .07), ("RightLowerLeg", (0, 0, 0), .07), ("LeftToes", (0, 0, 0), .022), ("RightToes", (0, 0, 0), .022),
            ("LeftFoot", (0, .04, -.05), .04), ("RightFoot", (0, .04, -.05), .04), ("LeftLowerArm", (0, 0, 0), .06), ("RightLowerArm", (0, 0, 0), .06)]


class Solver:
    def __init__(self, rig):
        self.rig = rig
        b = rig.bones
        self.b = b
        self.chest0 = b["UpperChest"].head + UP * 0.12
        self.report = {}
        # 柄を斜めに握る体 (rig.grip) でも、武器の置き方は前からの握り (18 度) で解く。手だけを、後で regrip.py が解き直す
        w, h = b["WeaponR"], rig.hand["Right"]
        self.weapon_R = w.R if h["tilt"] == GRIP_TILT else frame(norm(h["thumb"] * np.cos(np.radians(GRIP_TILT)) + h["along"] * np.sin(np.radians(GRIP_TILT))), h["along"])
        self.regrip = None if h["tilt"] == GRIP_TILT else self.weapon_R @ w.R.T
        self.fingers = {s: self._unfold(s) for s in ("Right", "Left")} if "open" not in rig.hand["Left"] else {}
        self.sway = {n for c in rig.chains.values() for n in c["bones"]}
        self.grown = {S: [n for n in b if b[n].parent == "Weapon" + S and n not in self.sway] for S in "RL"}

    def _unfold(self, side):
        """握った指を開く回転。[(骨, 1 つ前の骨 (無ければ None), 軸, 角度), ...]"""
        h, b, out = self.rig.hand[side], self.b, []
        al, th, pa = h["along"], h["thumb"], h["palm"]
        n = np.cross(al, pa)
        for f in ("Index", "Middle"):
            prev = None
            for seg, curl in (("Proximal", 4), ("Intermediate", 16), ("Distal", 24)):
                d = b[side + f + seg].dir
                out.append((side + f + seg, prev, n, np.radians(curl) - np.arctan2(d @ pa, d @ al)))
                prev = side + f + seg
        prev = None
        for seg, to in (("Proximal", al * .55 + th * .80 + pa * .20), ("Distal", al * .80 + th * .55 + pa * .15)):
            d, to = b[side + "Thumb" + seg].dir, norm(to)
            out.append((side + "Thumb" + seg, prev, np.cross(d, to), np.arccos(np.clip(d @ to, -1, 1))))
            prev = side + "Thumb" + seg
        return out

    def note(self, key, val):
        self.report[key] = max(self.report.get(key, 0), val)

    def solve(self, c, only=""):
        """c: 名前 -> 値。返り値 {骨: (D, 頭の位置)}。揺れ骨は含まない。
        only: "torso" なら腕と脚、"arms" なら脚を、"legs" なら腕を解かない (下ごしらえ用。床合わせもしない)。"""
        g = self._solve(c, np.zeros(3), only)
        if only:
            return g
        w = float(c["ground"][0])
        if w > 0:
            low = min((p + D @ np.asarray(o))[2] - r for D, p, o, r in ((*g[n], o, r) for n, o, r in CONTACTS))
            g = self._solve(c, np.array([0, 0, -low * w]))
        return g

    def _solve(self, c, lift, only=""):
        b, out = self.b, {}
        root = np.asarray(c["root"], float)
        out["Root"] = (np.eye(3), root)
        Dh = body_rot(*c["hips_rot"])
        ph = root + b["Hips"].head + np.asarray(c["hips"], float) + lift
        out["Hips"] = (Dh, ph)
        D, p, prev = Dh, ph, "Hips"
        for n, k in (("Spine", .30), ("Chest", .35), ("UpperChest", .35)):
            p = p + D @ (b[n].head - b[prev].head)
            D = D @ body_rot(*(np.asarray(c["spine"], float) * k))
            out[n] = (D, p)
            prev = n
        Dc, pc = D, p
        Dhead = body_rot(*c["head"])
        rel = Dc.T @ Dhead
        ang = np.arccos(np.clip((np.trace(rel) - 1) / 2, -1, 1))
        ax = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        half = Dc @ rot(ax, ang * .45) if np.linalg.norm(ax) > 1e-6 else Dc
        pn = pc + Dc @ (b["Neck"].head - b["UpperChest"].head)
        out["Neck"] = (half, pn)
        out["Head"] = (Dhead, pn + half @ (b["Head"].head - b["Neck"].head))
        chest = pc + Dc @ (self.chest0 - b["UpperChest"].head)
        for n, r in self.rig.riders.items():        # 背負った物。遅れて付いてくる分は anim.ride が足す
            Dp, pp = out[r["parent"]]
            out[n] = (Dp, pp + Dp @ (b[n].head - b[r["parent"]].head))
        sides = (("Left", 1), ("Right", -1))
        for side, s in sides[::-1] if c["poleL"][0] > 0 else sides:     # 両手武器では、右手を先に解く
            if only in ("", "arms"):
                self._arm(c, out, side, s, Dc, pc, chest)
            if only in ("torso", "arms"):
                continue
            self._leg(c, out, side, s, Dh, ph, root)
        return out

    def _arm(self, c, out, side, s, Dc, pc, chest):
        b, S = self.b, side[0]
        C = chest + Dc @ np.asarray(c["hand" + S], float)
        pole_w = float(c["poleL"][0]) if S == "L" else 0.0
        if pole_w > 0:                              # 解き終わった右手の武器から、左手の握る所と向きを決める
            Dr, pr = out["WeaponR"]
            shaft = Dr @ b["WeaponR"].R[:, 1]
            C = C * (1 - pole_w) + (pr + shaft * float(c["poleL"][1])) * pole_w
            c = dict(c, gripL=np.asarray(c["gripL"], float) * (1 - pole_w) + Dc.T @ shaft * pole_w)
            h = self.rig.hand[side]
            skew = rot(np.cross(h["handle"], h["thumb"]), pole_w * np.arccos(np.clip(h["handle"] @ h["thumb"], -1, 1)))    # 握った指は、親指の向きから 18 度倒れた柄に合わせてある
        cl, ua, la, ha = (b[side + n] for n in ("Shoulder", "UpperArm", "LowerArm", "Hand"))
        w = b["Weapon" + S]
        wR = self.weapon_R if S == "R" else w.R
        pcl = pc + Dc @ (cl.head - b["UpperChest"].head)
        # 鎖骨: 手の目標のほうへ少し付いていく
        want = norm(C - pcl)
        full = rot_between(Dc @ cl.dir, want)
        ang = np.arccos(np.clip((np.trace(full) - 1) / 2, -1, 1))
        ax = np.cross(Dc @ cl.dir, want)
        up = max(0.0, float(np.dot(Dc.T @ want, UP)) + .15)
        k = min(ang * (.10 + .28 * up), np.radians(26))
        Dcl = (rot(ax, k) if np.linalg.norm(ax) > 1e-6 else np.eye(3)) @ Dc
        e, f = np.radians(c["shrug" + S])
        Dcl = Dcl @ rot([0, 1, 0], -e * s) @ rot(UP, -f * s)
        out[side + "Shoulder"] = (Dcl, pcl)
        ps = pcl + Dcl @ (ua.head - cl.head)
        pole = Dc @ norm(np.asarray(c["elbow" + S], float))
        grip0 = w.head - ha.head
        fore = norm(C - ps)
        blade0 = Dc @ norm(np.asarray(c["blade"], float))
        fix = 0.0
        edge = np.asarray(c["edge"], float)
        for it in range(16):                # 剣の向き -> 手首 -> 前腕 -> 剣の向き… を落ち着くまで
            if side == "Right":
                # 手首が曲がりすぎる剣の向きは、前腕から離す (柄と前腕の角度を 72 度 ± WRIST に収める)
                a = np.arccos(np.clip(np.dot(blade0, fore), -1, 1))
                lim = np.clip(a, REST_GRIP - WRIST, REST_GRIP + WRIST)
                if abs(lim - a) > 1e-3:
                    blade = norm(fore * np.cos(lim) + ortho(blade0, fore) * np.sin(lim))
                    fix = abs(lim - a)
                else:
                    blade, fix = blade0, 0.0
                z = fore if np.linalg.norm(edge) < .05 else norm(norm(Dc @ edge) * min(1, np.linalg.norm(edge)) + fore * max(0, 1 - np.linalg.norm(edge)))
                Rw = frame(blade, z)
                if c["turnR"][0]:
                    Rw = rot(blade, np.radians(float(c["turnR"][0]))) @ Rw
            else:                       # 盾: 面の向きを守り、前腕は面に沿わせる
                n = Dc @ norm(np.asarray(c["shield"], float))
                a0 = w.R[:, 0] * np.sign(np.dot(w.R[:, 0], ha.dir))
                x = ortho(fore, n) * np.sign(np.dot(w.R[:, 0], ha.dir))
                Rw = np.stack([x, np.cross(n, x), n], 1)
                hold = min(1.0, float(np.linalg.norm(c["gripL"])))
                if hold > 1e-3:         # 棒や綱を握る、盾を床に立てる: 握りの向きを守る。手首が曲がりすぎる分だけ前腕から離す
                    a0 = Dc @ norm(np.asarray(c["gripL"], float))
                    a = np.arccos(np.clip(np.dot(a0, fore), -1, 1))
                    lim = np.clip(a, np.pi / 2 - WRIST, np.pi / 2 + WRIST)
                    y = norm(fore * np.cos(lim) + ortho(a0, fore) * np.sin(lim)) if abs(lim - a) > 1e-3 else a0
                    self.note("左の握りの向きの補正(度)", np.degrees(abs(lim - a)) * hold)
                    x = ortho(fore, y) * np.sign(np.dot(w.R[:, 0], ha.dir))
                    if c["turnL"][0]:
                        x = rot(y, np.radians(float(c["turnL"][0]))) @ x
                    Rw = blend_rot(Rw, np.stack([x, y, np.cross(x, y)], 1), hold)
            Dw = Rw @ wR.T
            if pole_w > 0:
                Dw = Dw @ skew
            wrist = C - Dw @ grip0
            el, wr, dist = two_bone(ps, wrist, ua.length, la.length, pole)
            new = norm(wr - el)
            done = np.dot(new, fore) > .99995
            fore = new if done else norm(new + fore)
            if done:
                break
        fore = norm(wr - el)
        self.note(f"剣の向きの補正(度)", np.degrees(fix))
        self.note(f"arm{S}_伸び切り(mm)", max(0, dist - (ua.length + la.length)) * 1000)
        hinge0, hinge = norm(np.cross(ua.dir, la.dir)), np.cross(norm(el - ps), fore)
        hinge = norm(hinge) if np.linalg.norm(hinge) > .02 else ortho(np.cross(norm(el - ps), -pole), fore)
        Du = basis(norm(el - ps), hinge) @ basis(ua.dir, hinge0).T
        Dl = basis(fore, hinge) @ basis(la.dir, hinge0).T
        # 前腕のひねりは手と分け合う
        rel = Dl.T @ Dw
        v = ortho(rel @ hinge0, la.dir)
        tw = np.arctan2(np.dot(np.cross(hinge0, v), la.dir), np.dot(hinge0, v))
        Dl = Dl @ rot(la.dir, np.clip(tw, -2.6, 2.6) * .6)
        self.note(f"wrist{S}_曲げ(度)", np.degrees(np.arccos(np.clip(np.dot(Dw @ ha.dir, fore), -1, 1))))
        self.note(f"wrist{S}_ひねり(度)", abs(np.degrees(tw)))
        out[side + "UpperArm"], out[side + "LowerArm"] = (Du, ps), (Dl, el)
        ph = wr
        out[side + "Hand"] = (Dw, ph)
        for n in b:
            if n == "Weapon" + S or (n.startswith(side) and any(f in n for f in ("Index", "Middle", "Thumb"))):
                out[n] = (Dw, ph + Dw @ (b[n].head - ha.head))
        if S == "R" and c["roll"][0]:
            out["WeaponR"] = (rot(Dw @ wR[:, 1], np.radians(float(c["roll"][0]))) @ Dw, out["WeaponR"][1])
        if S == "R" and self.regrip is not None:    # 骨の向きが違うだけで、武器の置き方は同じ
            out["WeaponR"] = (out["WeaponR"][0] @ self.regrip, out["WeaponR"][1])
        for n in self.grown[S]:                     # 武器の骨に付いた、もう 1 本の骨 (塩の刃)。武器と同じ向きで付いていく
            D, p = out["Weapon" + S]
            out[n] = (D, p + D @ (b[n].head - w.head))
        u = float(c["open" + S][0])
        if u > 0:
            for n, prev, ax, ang in self.fingers[side]:
                p = out[n][1] if prev is None else out[prev][1] + out[prev][0] @ (b[n].head - b[prev].head)
                out[n] = (Dw @ rot(ax, ang * u), p)
        if pole_w > .999:
            v = out["WeaponL"][1] - pr
            self.note("左手と柄のへだたり(mm)", np.linalg.norm(v - shaft * (v @ shaft)) * 1000)
            self.note("左手と柄のずれ(mm)", abs(v @ shaft - float(c["poleL"][1])) * 1000)

    def _leg(self, c, out, side, s, Dh, ph, root):
        b, S = self.b, side[0]
        ul, ll, ft, to = (b[side + n] for n in ("UpperLeg", "LowerLeg", "Foot", "Toes"))
        local = float(c["foot_local"][0])
        tgt = np.asarray(c["foot" + S], float) + [0, 0, to.head[2]]
        pit, yaw, lean = c[f"foot{S}_rot"]
        Dw, Dfl = body_rot(pit, yaw, lean), None
        ball = tgt + 0.0
        if local > 0:
            ball = (1 - local) * tgt + local * (ph + Dh @ np.asarray(c["tuck" + S], float))
            Dl = Dh @ body_rot(pit, yaw, lean)
            Dw = blend_rot(Dw, Dl, local)
        ank = ball - Dw @ (to.head - ft.head)
        hp = ph + Dh @ (ul.head - b["Hips"].head)
        pole = Dh @ rot(UP, np.radians(yaw) * .6 * (1 - local)) @ norm(np.asarray(c["knee" + S], float))
        kn, an, dist = two_bone(hp, ank, ul.length, ll.length, pole)
        self.note(f"leg{S}_伸び切り(mm)", max(0, dist - (ul.length + ll.length)) * 1000)
        hinge0 = norm(np.cross(ul.dir, ll.dir))
        hinge = np.cross(norm(kn - hp), norm(an - kn))
        hinge = norm(hinge) if np.linalg.norm(hinge) > .02 else ortho(np.cross(norm(kn - hp), -pole), norm(an - kn))
        out[side + "UpperLeg"] = (basis(norm(kn - hp), hinge) @ basis(ul.dir, hinge0).T, hp)
        out[side + "LowerLeg"] = (basis(norm(an - kn), hinge) @ basis(ll.dir, hinge0).T, kn)
        out[side + "Foot"] = (Dw, an)
        # かかとが上がり、指の付け根が床にあるときは、指を床に沿わせる
        near = np.clip(1 - max(0.0, float(c["foot" + S][2])) / .10, 0, 1) * (1 - local)
        flat = body_rot(max(pit, 0) * (1 - near) + min(pit, 0), yaw, lean) if local < .5 else Dw @ body_rot(-12 * local, 0, 0)
        out[side + "Toes"] = (flat, an + Dw @ (to.head - ft.head))


def basis(d, h):
    h = ortho(h, d)
    return np.stack([d, h, np.cross(d, h)], 1)


def blend_rot(A, B, w):
    R = A.T @ B
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    if a < 1e-6:
        return A
    return A @ rot([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]], a * w)


def two_bone(a, t, l1, l2, pole):
    """根元 a、目標 t。返り値 (中の関節, 先端, 目標までの距離)。届かなければ手前で止める。"""
    v = t - a
    d = float(np.linalg.norm(v))
    u = v / max(d, 1e-9)
    dd = np.clip(d, abs(l1 - l2) + .02, (l1 + l2) * .998)
    x = (l1**2 - l2**2 + dd**2) / (2 * dd)
    h = np.sqrt(max(l1**2 - x**2, 0))
    p = ortho(pole, u)
    return a + u * x + p * h, a + u * dd, d


def to_local(rig, G):
    """{骨: (D, 位置)} を Blender の pose 用 {骨: (移動, 四元数)} へ。"""
    out = {}
    for n, b in rig.bones.items():
        D, p = G[n]
        R = D @ b.R
        if b.parent is None:
            Rp, pr = b.R, b.head
        else:
            pb = rig.bones[b.parent]
            Dp, pp = G[b.parent]
            Rp, pr = Dp @ b.R, pp + Dp @ (b.head - pb.head)
        out[n] = (Rp.T @ (p - pr), mat_to_quat(Rp.T @ R))
    return out
