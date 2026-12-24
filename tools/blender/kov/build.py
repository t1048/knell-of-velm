"""キャラクター 1 体を組み立てる共通の流れ: 形 -> 焼き込み -> 動き -> glb -> 確認画像。

キャラクターごとの build_<ID>.py は Character を 1 つ書いて run() を呼ぶだけ (手本は build_risen_folk.py)。
blender --background --python tools/blender/build_<ID>.py -- [引数]
  (引数なし)  形 -> 焼き込み -> 動き -> glb をすべて行う
  --look     形だけ作り、確認画像を出して終わる。--fast を付けると、全部の姿を 1 回の描画に並べる (約 20 秒。大きさは --px 440)。--at も一緒に並ぶ。さらに --clay で、素材を省いて形だけを見る (約 6 秒)
  --wear 姿  --look・--looks・--sheets などで撮る姿を 1 つに絞る (下見が速くなる)
  --looks    焼いた後の姿 (色違いと部品の組み合わせ) を並べた画像も出す (--reuse と一緒に使うと速い)
  --bake N   焼く画像の大きさ (既定は Character.bake)
  --reuse    前回の形と焼き込み (tools/blender/_tmp/<ID>.blend) を使い、動きと書き出しだけやり直す
  --sheets [名前,...]  動きのコマ並びの画像も出す (名前を省くと全部)
  --fast     --sheets のコマ並びを、1 枚の描画にまとめる (下見用。1 クリップ約 1.5 秒)
  --az 0,90  --fast のコマ並びを見る角度 (既定 35,90)。--size 3.2 で縮尺を変える (長い武器を振り回す技)
  --at 名前@秒@横の角度,...  好きな瞬間を並べる (--fast と同じ描き方。<--close-name>.png)
  --close 名前@秒@横@縦@高さ@距離,...  拡大画像を <--close-name>.png に並べる
  --shots 名  確認画像を置くフォルダ docs/screenshots/<名>/
  --no-glb   glb を書き出さない (動きの下見)
  --out 先   glb と中間生成物を、assets と _tmp でなく、このフォルダへ書く (作り直して比べるとき。普段の --reuse に影響しない)
"""
import inspect
import json
import os
import pickle
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Matrix

from . import anim, export, materials, mesh, pose, render

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TMP = os.path.join(ROOT, "tools", "blender", "_tmp")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APART = 4.0                     # 焼く間、付け外しする部品を離しておく間隔 (m)。互いの影を焼き込まないため


@dataclass
class Character:
    """model は次の名前を持つモジュール:
      build_parts() -> (rig, parts)  parts は部品の並び (メッシュ 1 つ) か、{メッシュ名: 並び} (先頭が体。残りは付け外しできる部品)
      MATERIALS   使う素材の名前
      EXTRA       (任意) このキャラクターだけの素材 {名前: (関数, 引数)}
      COLORS      (任意) 色違い {"b": {素材名: (関数, 引数)}, ...}。元の色は "a"。色の画像だけが増える
      (clips のモジュールに HITBOX があれば、技の判定の形として <ID>_clips.json へ写す)
      GLOW        (任意) 光らせる所 {新しい素材の名前: [素材名, ...]}。画像は体と同じ物を使い、glb の中で別の面 (surface) になる
      VOID        (任意) {新しい素材の名前: [素材名, ...]}。光の計算をしない真っ黒な面にする所 (頭巾の奥)。すぐ横に灯を持つ相手だけ。面 (surface) が 1 つ増える
      FUSE        (任意) [部品の名前, ...]。影を焼く間だけ離し、焼いた後は体と 1 つのメッシュにする部品 (兜・武器など、いつも付ける物。描画の回数が減る)
      BAKE_POSE   (任意) 関数 rig -> 骨の置き方 (kov/posed.py の stand)。いつも座っている人のように、使う姿勢が基準姿勢と大きく違うとき、影をその姿勢で焼く
      LOOKS       (任意) 姿の例 {名前: (色, [付ける部品])}
    clips は Clip の並びを返す関数 (引数 only に名前の並びを受け、モジュールに全部の名前 NAMES があると、クリップごとに並行に計算して速くなる)。先頭のクリップの 0 秒が、確認画像の姿勢になる (stand=False なら基準姿勢のまま)。"""
    id: str
    model: object
    clips: object
    node: str = ""              # Blender と glb の中のメッシュの名前。既定は ID から作る
    bake: int = 1024
    shots: str = "a0"
    held: list = field(default_factory=list)      # 確認画像だけで手に持たせる [(glb の path (assets/characters から), 骨), ...]
    show: object = None         # 持ち物の出し入れなど、撮る直前に呼ぶ関数 (clip, 秒)
    extra_sheets: dict = field(default_factory=dict)   # --sheets で呼べる専用の画像 {名前: 関数(Job)}
    stand: bool = True
    views: list = field(default_factory=list)     # --look の全身の画像 [(横の角度, 見下ろし, 見る点, 距離, (幅, 高さ)), ...]。書かなければ身長 1.8 m 用の並び
    size: float = 1.0           # コマ並びの画像の縮尺。身長 ÷ 1.8 (長い武器を入れるなら、もっと大きく)
    closeups: list = field(default_factory=lambda: [(20, 4, (0, -.02, 1.45), 1.9), (-50, 12, (0, 0, 1.45), 1.9), (30, 10, (.38, -.05, .95), 1.2), (25, 12, (0, 0, .3), 1.9)])


def opt(name, default):
    return type(default)(ARGS[ARGS.index(name) + 1]) if name in ARGS else default


class Job:
    def __init__(self, ch):
        self.ch = ch
        self.node = ch.node or "".join(w.capitalize() for w in ch.id.split("_"))
        self.shots = os.path.join(ROOT, "docs", "screenshots", opt("--shots", ch.shots))
        self.out = os.path.abspath(opt("--out", os.path.join(ROOT, "assets", "characters", ch.id)))
        self.work = os.path.join(self.out, "work") if "--out" in ARGS else TMP
        self.cache = os.path.join(self.work, ch.id + ".blend")
        self.colors = ["a"] + list(getattr(ch.model, "COLORS", {}))
        self.looks = getattr(ch.model, "LOOKS", {})
        self.held_done = False
        self.solved = {}
        if not ch.held:                         # 剣と盾が床に刺さるかの点検は、持つ人だけ。武器が体の glb に入る相手は、model に HELD を書く
            anim.HELD[:] = getattr(ch.model, "HELD", [])

    # ---- 形 ----
    def model(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        m = self.ch.model
        self.rig, parts = m.build_parts()
        groups = parts if isinstance(parts, dict) else {self.node: parts}
        for g, ps in groups.items():
            tris = {}
            for p in ps:
                tris[p.name or p.mat[0]] = tris.get(p.name or p.mat[0], 0) + p.tris()
            print("TRIS", g, sum(tris.values()), tris)
        for n, (c, on) in self.looks.items():
            print("TRIS 姿", n, sum(p.tris() for g in [next(iter(groups)), *getattr(m, "FUSE", []), *on] for p in groups[g]))
        mats = materials.make(m.MATERIALS, getattr(m, "EXTRA", None))
        self.arm = self.rig.to_armature(self.node + "Rig")
        joined = [mesh.join(ps, g) for g, ps in groups.items()]
        for i, p in enumerate(joined):
            p.V = p.V + [APART * i, 0, 0] if i else p.V
        ob = mesh.assemble(joined, next(iter(groups)), mats)
        mesh.pack_uv(ob, .003)
        self.sizes = [len(p.V) for p in joined]
        self.joined = joined
        self.names = list(groups)
        self.obs = [ob]
        print("bones", len(self.rig.bones), "dims", tuple(round(x, 3) for x in ob.dimensions))

    def bake(self):
        me = self.obs[0].data
        was = [me.materials[p.material_index].name for p in me.polygons]
        posed = getattr(self.ch.model, "BAKE_POSE", None)
        if posed:
            G = posed(self.rig)
            rest, V = np.concatenate([p.V for p in self.joined]), []
            for i, p in enumerate(self.joined):
                far = np.array([APART * i, 0, 0])
                V.append(far + sum(w[:, None] * (G[n][1] + (p.V - far - self.rig[n].head) @ G[n][0].T) for n, w in p.W.items()))
            me.vertices.foreach_set("co", np.concatenate(V).astype(np.float32).ravel())
            me.update()
            # ゲームは、基準姿勢の法線を骨の行列で回して使う。大きく曲がる布では向きが狂うので、回した後に正しくなる法線を逆算しておく
            corner = np.empty(len(me.loops) * 3, np.float32)
            me.corner_normals.foreach_get("vector", corner)
            M = np.concatenate([sum(w[:, None, None] * G[n][0] for n, w in p.W.items()) for p in self.joined])
            at = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", at)
            normals = np.linalg.solve(M[at], corner.reshape(-1, 3, 1).astype(float))[..., 0]
            normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        images = materials.bake(self.obs[0], opt("--bake", self.ch.bake), 12, os.path.join(self.work, "bake"), self.ch.id, getattr(self.ch.model, "COLORS", None), getattr(self.ch.model, "EXTRA", None))
        if posed:
            me.vertices.foreach_set("co", rest.astype(np.float32).ravel())
            me.update()
            me.normals_split_custom_set(normals.tolist())
        self.extra_mats = images.get("materials", {})
        for name, of in getattr(self.ch.model, "GLOW", {}).items():
            m = me.materials[0].copy()
            m.name = name
            me.materials.append(m)
            me.polygons.foreach_set("material_index", [len(me.materials) - 1 if w in of else p.material_index for p, w in zip(me.polygons, was)])
        for name, of in getattr(self.ch.model, "VOID", {}).items():
            me.materials.append(materials.void(name))
            me.polygons.foreach_set("material_index", [len(me.materials) - 1 if w in of else p.material_index for p, w in zip(me.polygons, was)])

    def split(self):
        """1 つに詰めて焼いたメッシュを、部品ごとに分けて元の位置へ戻し、骨につなぐ。"""
        if len(self.names) > 1:
            self.obs = mesh.split(self.obs[0], self.sizes, self.names, [(-APART * i, 0, 0) for i in range(len(self.names))])
        inside = [ob for ob in self.obs if ob.name in getattr(self.ch.model, "FUSE", [])]
        if inside:
            mesh.fuse(self.obs[0], inside)
            self.obs = [ob for ob in self.obs if ob not in inside]
            self.names = self._loose(self.names)
        for ob in self.obs:
            ob.parent = self.arm
            ob.modifiers.new("Armature", "ARMATURE").object = self.arm
        if len(self.colors) > 1 and getattr(self, "extra_mats", None):
            self.obs.append(mesh.palette("Colors", [self.obs[0].data.materials[0], *self.extra_mats.values()], self.arm, self.rig["Hips"].head))

    def _loose(self, names):
        return [n for n in names if n not in getattr(self.ch.model, "FUSE", [])]

    def load(self):
        bpy.ops.wm.open_mainfile(filepath=self.cache)
        self.rig, parts = self.ch.model.build_parts()
        self.names = self._loose(parts) if isinstance(parts, dict) else [self.node]
        self.arm = bpy.data.objects[self.node + "Rig"]
        self.obs = [bpy.data.objects[n] for n in self.names + ["Colors"] if n in bpy.data.objects]

    # ---- 動き ----
    def solve(self, names):
        """クリップを Blender の外で並行に計算する (solve_clips.py)。同時に最大 6 本。返り値は Clip の並びで、姿勢は self.solved に入る。"""
        out = os.path.join(self.work, "solve_" + self.ch.id)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        py = os.path.join(sys.prefix, "bin", "python.exe" if os.name == "nt" else "python3")
        script = os.path.join(ROOT, "tools", "blender", "solve_clips.py")

        def one(n):
            return subprocess.run([py, script, self.ch.id, out, n], capture_output=True, text=True, encoding="utf-8", timeout=120)
        with ThreadPoolExecutor(6) as pool:
            for n, r in zip(names, pool.map(one, names)):
                if r.returncode:
                    raise RuntimeError(f"{n}: {r.stderr}")
        clips = []
        for n in names:
            with open(os.path.join(out, n + ".pkl"), "rb") as f:
                clip, Gs, rep = pickle.load(f)
            clips.append(clip)
            self.solved[n] = (Gs, rep)
        return clips

    def animate(self, clips):
        bpy.context.scene.render.fps = anim.FPS
        solver, sway = pose.Solver(self.rig), anim.Sway(self.rig)
        info = {}
        for clip in clips:
            Gs, rep = self.solved.get(clip.name) or anim.build(self.rig, clip, solver, sway)
            anim.write_action(self.arm, self.rig, clip, Gs)
            print("CLIP", anim.summary(self.rig, clip, Gs, rep))
            info[clip.name] = dict(length=clip.length, loop=clip.loop, **({"speed": clip.speed} if clip.speed else {}), **({"heading": clip.heading} if clip.heading else {}), **clip.events)
        self.clips = clips
        self.pose(clips[0].name)
        return info

    def pose(self, name, t=0.0):
        clip = next(c for c in self.clips if c.name == name)
        self.arm.animation_data.action = bpy.data.actions[name]
        if self.ch.show:
            self.ch.show(clip, t)
        bpy.context.scene.frame_set(int(round(t * clip.fps)))

    def write(self, info):
        path = os.path.join(self.out, self.ch.id + ".glb")
        self.wear()
        export.glb(path, [self.arm, *self.obs], animations=True)
        export.retime(path, {c.name: c.length for c in self.clips})
        doc = dict(character=self.ch.id, clips=info, sway=[dict(root=c["bones"][0], end=c["bones"][-1], limit=c.get("limit", 70)) for c in self.rig.chains.values()])
        if len(self.names) > 1:
            doc["body"], doc["parts"] = self.names[0], self.names[1:]
        if len(self.colors) > 1:
            doc["colors"] = self.colors
        if getattr(self.ch.model, "GLOW", None):
            doc["glow"] = list(self.ch.model.GLOW)
        shapes = getattr(sys.modules[self.ch.clips.__module__], "HITBOX", None)
        if shapes:                                  # 技の判定の形 {hitbox の名前: [骨, 骨の +Y に沿った始め, 終わり, 半径]}
            doc["hitbox"] = {k: list(v) for k, v in shapes.items()}
        if self.looks:
            doc["looks"] = {n: dict(color=c, parts=on) for n, (c, on) in self.looks.items()}
        with open(os.path.join(self.out, self.ch.id + "_clips.json"), "w", encoding="utf8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)

    # ---- 確認画像 ----
    def wear(self, look=None):
        """姿を切り替える。look が None なら全部の部品を見せる。"""
        color, on = self.looks[look] if look else ("a", self.names)
        swatch = bpy.data.objects.get("Colors")
        for ob in self.obs:
            if ob == swatch:
                ob.hide_render = look is not None
                continue
            ob.hide_render = ob.name not in on and ob.name != self.names[0]
            if swatch:
                ob.data.materials[0] = swatch.data.materials[self.colors.index(color)]

    def _save(self, shots, cols, name):
        render.contact(shots, cols, os.path.join(self.shots, name + ".png"))

    def look_fast(self, tag):
        """全部の姿を 6 方向から、1 回の描画に並べる (形を直すときの下見)。"""
        cells = []
        for n in [n for n in self.looks if "--wear" not in ARGS or n == opt("--wear", "")] or [None]:
            if self.looks:
                self.wear(n)
            snap = self.snap(self.clips[0].name, 0) if self.ch.stand else []
            cells += [(az, snap) for az in map(float, opt("--az", "0,40,90,140,180,270").split(","))]
            cells += [(float(az), self.snap(c, float(t))) for c, t, az in (x.split("@") for x in opt("--at", "").split(",") if x)]
        px = opt("--px", 440)
        render.grid(cells, 6, os.path.join(self.shots, f"look_{self.ch.id}_{tag}.png"), px=(px, int(px * 1.08)), clay="--clay" in ARGS, **self._cell())

    def look(self, tag):
        if "--fast" in ARGS and self.ch.stand:
            return self.look_fast(tag)
        st, prefix = render.stage(), "look" if not self.ch.stand else "look_" + self.ch.id
        for n in [n for n in self.looks if "--wear" not in ARGS or n == opt("--wear", "")] or [None]:
            if self.looks:
                self.wear(n)
            t = f"{prefix}_{tag}" + (f"_{n}" if n else "")
            self._save([render.shot(st, az, el, tgt, d, px) for az, el, tgt, d, px in self.ch.views] if self.ch.views else [render.shot(st, az) for az in (0, 40, 90, 180)] if not self.looks else [render.shot(st, az, target=(0, 0, .82), dist=4.2) for az in (0, 40, 90, 140, 180, 270)], 6 if self.looks or self.ch.views else 4, t)
            self._save([render.shot(st, az, el, tgt, d, (620, 620)) for az, el, tgt, d in self.ch.closeups], 4, t + "_close")

    def hold(self):
        """確認画像用に、書き出し済みの武器の glb を骨に付ける (glb には入れない)。"""
        if self.held_done:
            return
        self.held_done = True
        fix = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # 武器の座標 -> 骨の座標
        g = bpy.data.node_groups.get("glTF Material Output")
        if g:                                   # 読み込み側が同じ名前の別の形のグループを探して落ちるため、名前をずらす
            g.name = "occlusion_out"
        for rel, bone in self.ch.held:
            path = os.path.join(ROOT, "assets", "characters", *rel.split("/")) + ".glb"
            if not os.path.exists(path):
                print("武器がまだ無い:", path)
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=path)
            e = bpy.data.objects.new("at_" + bone, None)
            bpy.context.scene.collection.objects.link(e)
            c = e.constraints.new("COPY_TRANSFORMS")
            c.target, c.subtarget = self.arm, bone
            for o in set(bpy.data.objects) - before - {e}:
                if o.type == "MESH":
                    o.parent, o.matrix_parent_inverse, o.matrix_basis = e, Matrix(), fix
                    o["held"] = rel.split("/")[-1]

    def closeups(self, spec):
        """--close 名前@秒@横の角度@見下ろし@高さ@距離,... の拡大画像を並べる。"""
        st, shots = render.stage(), []
        for one in spec.split(","):
            name, t, az, el, z, d = one.split("@")
            self.pose(name, float(t))
            shots.append(render.shot(st, float(az), float(el), (0, -.15, float(z)), float(d), (640, 560), lens=60))
        self._save(shots, 3, opt("--close-name", "close"))

    def snap(self, name, t):
        """その瞬間の形を、骨から切り離したメッシュにする。返り値 [(メッシュ, 置き方), ...]。"""
        self.pose(name, t)
        dg = bpy.context.evaluated_depsgraph_get()
        out = []
        for ob in bpy.context.scene.objects:
            if ob.type == "MESH" and not ob.hide_render and not ob.name.startswith("floor"):
                ev = ob.evaluated_get(dg)
                out.append((bpy.data.meshes.new_from_object(ev, depsgraph=dg), ev.matrix_world.copy()))
        return out

    def _cell(self):
        k = opt("--size", float(self.ch.size))
        return {} if k == 1 else dict(cell=(1.9 * k, 2.05 * k), up=.86 * k)

    def fast(self, only):
        for clip in self.clips:
            if not only or clip.name in only:
                at = [clip.length * i / (12 if clip.loop else 11) for i in range(12)]
                snaps = [self.snap(clip.name, t) for t in at]
                render.grid([(az, s) for az in map(float, opt("--az", "35,90").split(",")) for s in snaps], 6, os.path.join(self.shots, f"clip_{clip.name}.png"), **self._cell())

    def moments(self, spec):
        cells = [(float(az), self.snap(n, float(t))) for n, t, az in (x.split("@") for x in spec.split(","))]
        render.grid(cells, min(6, len(cells)), os.path.join(self.shots, opt("--close-name", "at") + ".png"), **self._cell())

    def sheets(self, only):
        """各クリップを 12 コマずつ、斜め前と横から並べる。"""
        st, n = render.stage(), 12
        for clip in self.clips:
            if only and clip.name not in only:
                continue
            shots = []
            for az in (35, 90):
                for i in range(n):
                    fr = int(round((clip.frames - 1) * i / (n if clip.loop else n - 1)))
                    self.pose(clip.name, fr / clip.fps)
                    shots.append(render.shot(st, az, 7, (0, 0, .92 * self.ch.size), 4.4 * self.ch.size, (300, 330), lens=62))
            self._save(shots, 6, f"clip_{clip.name}")


def some(make, want):
    """クリップの並びを作り、要るものだけ選ぶ。"""
    clips = make()
    return [c for c in clips if c.name in want] or clips if want else clips


def run(ch):
    t0 = time.time()

    def lap(s):
        print("LAP", s, round(time.time() - t0, 1), "s")
    job = Job(ch)
    want = None
    if "--no-glb" in ARGS and "--reuse" in ARGS:        # 下見は、画像を出すクリップだけ計算する
        want = [x.split("@")[0] for f in ("--sheets", "--close", "--at") if f in ARGS for x in ARGS[ARGS.index(f) + 1:][:1] for x in x.split(",")]
    elif "--look" in ARGS:
        want = ["idle"] + [x.split("@")[0] for x in opt("--at", "").split(",") if x]
    if "only" in inspect.signature(ch.clips).parameters:    # only を取り、NAMES を持つ動きは、並行に計算する
        names = sys.modules[ch.clips.__module__].NAMES
        clips = job.solve([n for n in names if not want or n in want] or names)
        lap("動きの計算")
    else:
        clips = some(ch.clips, want)
    if "--reuse" in ARGS and os.path.exists(job.cache):
        job.load()
    else:
        job.model()
        lap("形")
        if "--look" in ARGS:
            job.split()
            if ch.stand:
                job.animate(clips if "--at" in ARGS else clips[:1])
            job.look(opt("--tag", "geo"))
            lap("確認画像")
            return
        job.bake()
        job.split()
        bpy.ops.wm.save_as_mainfile(filepath=job.cache)
        lap("焼き込み")
    info = job.animate(clips)
    lap("動き")
    if "--no-glb" not in ARGS:
        job.write(info)
        lap("書き出し")
    if "--looks" in ARGS:
        job.look(opt("--tag", "baked"))
        lap("姿")
    if job.looks:
        job.wear(opt("--wear", next(iter(job.looks))))
    if "--sheets" in ARGS:
        k = ARGS.index("--sheets")
        only = ARGS[k + 1].split(",") if k + 1 < len(ARGS) and not ARGS[k + 1].startswith("--") else None
        job.hold()
        if only is None or set(only) - set(ch.extra_sheets):
            (job.fast if "--fast" in ARGS else job.sheets)(only)
        for n, fn in ch.extra_sheets.items():
            if only is None or n in only:
                fn(job)
        lap("コマ並び")
    if "--at" in ARGS:
        job.hold()
        job.moments(opt("--at", ""))
        lap("瞬間")
    if "--close" in ARGS:
        job.hold()
        job.closeups(opt("--close", ""))
        lap("拡大")
