"""右手首の曲げとひねりの検査。人の手首の範囲を超えたら終了コード 1。Blender を起動しない (全クリップで約 40 秒)。
  .venv/Scripts/python.exe tools/blender/check_grip.py [クリップ名 ...] [--character=player] [--frames] [--quiet]
小指の側・親指の側・手の平と甲の側への曲げは、手から見た前腕の向きで測る (ひねりは前腕がするものとみなす)。ひねりは前腕と手の合計。
上限 (度): いつもの動き (USUAL) は小指 35、ほかは小指 45 (0.05 秒までなら 55)。親指の側 25、手の平と甲 60、ひねり 100。--frames はコマごとの値も出す。
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module

for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(k, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose, regrip  # noqa: E402

USUAL = ("idle", "walk_f", "walk_b", "run_f", "run_b", "run_l", "run_r", "sprint", "strafe_l", "strafe_r", "guard_idle")
ULNAR, ULNAR_USUAL, ULNAR_PEAK, PEAK, RADIAL, FLEX, TWIST = 45, 35, 55, .05, 25, 60, 100
ID = next((a.split("=")[1] for a in sys.argv if a.startswith("--character=")), "player")
names = [a for a in sys.argv[1:] if not a.startswith("--")]


def judge(name, fps, a):
    """a: (コマ, [小指の側, 手の平の側, ひねり])。返り値 超えた所の並び。"""
    out, up = [], a[:, 0]
    lim = ULNAR_USUAL if name in USUAL else ULNAR
    long_ = run = 0
    for x in up > lim + .5:
        run = run + 1 if x else 0
        long_ = max(long_, run)
    if long_ and (name in USUAL or up.max() > ULNAR_PEAK or long_ / fps > PEAK + 1e-6):
        out.append(f"小指 {up.max():.0f} ({np.argmax(up) / fps:.2f} 秒、{long_ / fps:.2f} 秒間)")
    for v, lim, what in ((-up, RADIAL, "親指"), (abs(a[:, 1]), FLEX, "手の平と甲"), (abs(a[:, 2]), TWIST, "ひねり")):
        if v.max() > lim + .5:
            out.append(f"{what} {v.max():.0f} ({np.argmax(v) / fps:.2f} 秒、{np.sum(v > lim + .5) / fps:.2f} 秒間)")
    return out


def main():
    mod = import_module(ID + "_clips")
    rig, _ = import_module(ID + "_model").build_parts()
    sv, bad = pose.Solver(rig), 0
    sway = anim.Sway(rig) if ID != "player" else None              # 布の後の仕上げが、布の骨を使う相手がいる
    make = mod.build
    for clip in make(names) if make.__code__.co_argcount else make():
        if names and clip.name not in names:
            continue
        Gs = anim.build(rig, clip, sv, sway)[0]
        a = np.array([regrip.measure(rig, g) for g in Gs])
        over = judge(clip.name, clip.fps, a)
        bad += bool(over)
        r = lambda i: f"[{a[:, i].min():4.0f} {a[:, i].max():4.0f}]"
        print(f"{'×' if over else '○'} {clip.name:18} 小指の側 {r(0)} 手の平の側 {r(1)} ひねり {r(2)}  {' / '.join(over)}", flush=True)
        if "--frames" in sys.argv:
            for i, q in enumerate(a):
                print(f"    {i / clip.fps:.3f}  {q[0]:4.0f} {q[1]:4.0f} {q[2]:4.0f}")
    return bad


if __name__ == "__main__":
    make = import_module(ID + "_clips")
    if names or not hasattr(make, "NAMES"):
        sys.exit(1 if main() else 0)
    with ThreadPoolExecutor(8) as pool:             # クリップごとに分けて並行に測る
        rs = list(pool.map(lambda n: subprocess.run([sys.executable, os.path.abspath(__file__), n, "--character=" + ID], capture_output=True, text=True, encoding="utf-8", timeout=120), make.NAMES))
    for r in rs:
        print((r.stdout + r.stderr[-600:]).rstrip())
    print("上限を超えたクリップ", sum(r.returncode != 0 for r in rs), "/", len(rs))
    sys.exit(1 if any(r.returncode for r in rs) else 0)
