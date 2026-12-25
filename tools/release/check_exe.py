"""書き出した exe を、リポジトリの外の、日本語と空白の入ったフォルダへ写して動かす。

    python tools/release/check_exe.py            … 題まで → 4 区域・店・設定 → 起動し直して続きから・結末
    python tools/release/check_exe.py plain      … 操作役なし。ふつうに起動して、窓の絵を撮るだけ
    python tools/release/check_exe.py timing     … 描画の控えが空のときと、2 回目の、題まで・最初の旅の秒
    python tools/release/check_exe.py forge      … トルクの仕事場まで（場面の値が落ちると、炉が橙 1 色になる）。--driver d3d12 も試せる

遊ぶ人の保存（%APPDATA%/KnellOfVelm）には触れない。APPDATA と LOCALAPPDATA を空のフォルダに向け、前後で日時と大きさを比べる。
窓が出る。場所は %TEMP%/knell_rel1/。画像とログは docs/screenshots/rel1/<名前>/。
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from common import NAME, OUT, ROOT, lock, run, scan  # noqa: E402

WORK = Path(tempfile.gettempdir()) / "knell_rel1"  # 名前は pilot.gd の MARK
SHOTS = ROOT / "docs/screenshots/rel1"
LIMIT = 85
OVERRIDE = """[display]
window/size/no_focus=true

[autoload]
Pilot="*{pilot}"
"""


def snapshot():
    """本物の保存と設定。ログと控えは、ほかの担当の起動でも変わるので見ない。"""
    real = Path(os.environ["APPDATA"]) / NAME
    return {str(path.relative_to(real)): (path.stat().st_size, path.stat().st_mtime_ns)
            for path in real.rglob("*") if path.is_file() and path.relative_to(real).parts[0] not in ("logs", "shader_cache", "vulkan")}


def driver_caches():
    """AMD のドライバの控え。exe の名前ごとに 1 組で、環境変数では動かせない（いつも本物の LOCALAPPDATA）。"""
    folder = Path(os.environ["LOCALAPPDATA"]) / "AMD/VkCache"
    return {path.name for path in folder.glob("*.parc")}


def launch(name, place, pilot, fresh, extra=(), exe=NAME):
    data = WORK / f"data_{name}"
    if fresh and data.exists():
        shutil.rmtree(data)
    env = dict(os.environ, APPDATA=str(data / "Roaming"), LOCALAPPDATA=str(data / "Local"))
    for key in ("APPDATA", "LOCALAPPDATA"):
        Path(env[key]).mkdir(parents=True, exist_ok=True)
    override = place / "override.cfg"
    override.unlink(missing_ok=True)
    if pilot:
        override.write_text(OVERRIDE.format(pilot=(ROOT / "tools/release/pilot.gd").as_posix()), encoding="utf-8")
    folder = SHOTS / name
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / f"{pilot or 'plain'}{'' if fresh else '_again'}.log"
    with lock(f"release check {name}"):
        command = [place / f"{exe}.exe", *extra, "--", f"--pilot={pilot}", f"--began={time.time():.3f}"]
        if pilot:
            code = run(command, log, LIMIT, env, place)
        else:
            code = plain(command, log, env, folder)
    override.unlink(missing_ok=True)
    errors, warnings = scan(log)
    print(f"== {name} {pilot or 'plain'}: 終了 {code} / ERROR {len(errors)} / WARNING {len(warnings)} / {log}")
    text = log.read_text(encoding="utf-8", errors="replace").splitlines()
    print("\n".join(line for line in text if line.startswith("P|")))
    for line in (errors + warnings)[:10]:
        print("   ", line[:240])
    shots = data / "Roaming" / NAME / "shots"
    if shots.exists():
        shutil.copytree(shots, folder, dirs_exist_ok=True)
    return code == 0 and not errors


def plain(command, log, env, folder):
    """ふつうの起動。窓を撮り、窓の × と同じ知らせで閉じる。"""
    with open(log, "wb") as out:
        process = subprocess.Popen([str(command[0])], stdout=out, stderr=subprocess.STDOUT, env=env, cwd=command[0].parent)
        script = ROOT / "tools/release/window_shot.ps1"
        shot = subprocess.run(["pwsh", "-NoProfile", "-File", str(script), str(process.pid), str(folder / "plain_window.png")],
                              capture_output=True, timeout=90)
        print(shot.stdout.decode("utf-8", "replace").strip(), shot.stderr.decode("utf-8", "replace").strip())
        try:
            return process.wait(20)
        except subprocess.TimeoutExpired:
            process.kill()
            return "閉じない"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", default="scenes", choices=["scenes", "plain", "timing", "forge"])
    parser.add_argument("--build", default=str(OUT))
    parser.add_argument("--name", default="")
    parser.add_argument("--driver", default="", choices=["", "vulkan", "d3d12"], help="forge だけ。描画の方式を決めて起動する")
    args = parser.parse_args()
    before = snapshot()
    name = args.name or args.mode
    place = WORK / f"移した先 沈鐘の ヴェルム {name}"
    if place.exists():
        shutil.rmtree(place)
    shutil.copytree(args.build, place)
    if args.mode == "plain":
        ok = launch(name, place, "", True)
    elif args.mode == "forge":
        ok = launch(name, place, "forge", True, ["--rendering-driver", args.driver] if args.driver else [])
    elif args.mode == "timing":
        # 初めて遊ぶ PC と同じにする: 使ったことのない名前の exe にして、ドライバの控えも空から始める
        exe = f"KnellCold{time.time():.0f}"
        for end in ("exe", "pck"):
            (place / f"{NAME}.{end}").rename(place / f"{exe}.{end}")
        old = driver_caches()
        ok = launch(name, place, "timing", True, exe=exe)
        print("新しくできたドライバの控え（空なら、初めての条件になっていない）:", sorted(driver_caches() - old))
        ok = launch(name, place, "timing", False, exe=exe) and ok
    else:
        ok = launch(name, place, "first", True) and launch(name, place, "second", False)
    shutil.rmtree(place, ignore_errors=True)
    after = snapshot()
    print(f"本物の保存 {len(before)} 個: {'変わっていない' if before == after else '変わった！ ' + str(before) + ' → ' + str(after)}")
    sys.exit(0 if ok and before == after else 1)


if __name__ == "__main__":
    main()
