"""今のゲームを Windows の exe に書き出す。

    python tools/release/export.py

遊び方（遊び方.html） → 取り込み → 書き出し → 許諾の文（THIRD_PARTY_LICENSES.txt） → 中身の点検（list_pck.py と、フォルダにそろっているか）。
できる物は build/KnellOfVelm/（Git に入らない）。
終了コード 0 = 全部通った。ログは build/logs/、どの版かの記録は build/KnellOfVelm_build.txt。
シェーダーを先に作る（shader baker）には描画が要るので、書き出しの間だけエディターの窓が出る。
--headless を付けると窓は出ないが、シェーダーは先に作られない。
"""
import argparse
import datetime
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8")

import list_pck
from common import GODOT, NAME, OUT, ROOT, lock, run, scan

IMPORT_LIMIT = 400
EXPORT_LIMIT = 900
GUIDE = "遊び方.html"
LICENSES = "THIRD_PARTY_LICENSES.txt"
NEEDED = [f"{NAME}.exe", f"{NAME}.pck", LICENSES, GUIDE]  # 配るフォルダに、そろっていなければいけない物
# シェーダーを先に作るとき、粒子の場面を調べるエンジンが、使っていない 2〜4 枚目の形を読もうとして出す。書き出した物には影響しない。
KNOWN = re.compile(r"ERROR: Index p_pass = [123] is out of bounds \(draw_passes\.size\(\) = 1\)")


def step(title, command, log, limit, cwd=None):
    began = time.monotonic()
    code = run(command, log, limit, cwd=cwd)
    found, warnings = scan(log)
    errors = [line for line in found if not KNOWN.search(line)]
    known = f"（ほかに、粒子の場面を調べるときの無害な物 {len(found) - len(errors)}）" if found != errors else ""
    print(f"{title}: 終了 {code} / ERROR {len(errors)}{known} / WARNING {len(warnings)} / {time.monotonic() - began:.0f} 秒 / {log}")
    for line in (errors + warnings)[:12]:
        print("   ", line.strip()[:220])
    return code == 0 and not errors


def git(*words):
    return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def make_guide(target):
    """変換の部品は .venv にあるので、そちらの Python で動かす。"""
    python = ROOT / ".venv/Scripts/python.exe"
    done = subprocess.run([python if python.exists() else sys.executable, ROOT / "tools/release/guide.py", target],
                          capture_output=True, text=True, encoding="utf-8")
    print(done.stdout.strip() or done.stderr.strip()[-600:])
    return done.returncode == 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preset", default="Windows")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--skip-import", action="store_true")
    args = parser.parse_args()
    out = OUT.parent / OUT.name if args.out == str(OUT) else (ROOT / args.out).resolve()
    if ROOT / "build" not in out.parents:
        sys.exit(f"書き出す先は build/ の下だけ: {out}")
    logs = ROOT / "build" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    exe = out / f"{NAME}.exe"
    licenses = out / LICENSES
    if not make_guide(out / GUIDE):  # すぐ終わるので、長い書き出しより先に作る
        sys.exit("遊び方を作れなかった")
    ok = True
    with lock("release export"):
        if not args.skip_import:
            ok = step("取り込み", [GODOT, "--headless", "--path", ROOT, "--import"], logs / "import.log", IMPORT_LIMIT)
        if ok:
            shutil.rmtree(ROOT / ".godot/exported", ignore_errors=True)  # 前の書き出しの変換済みの場面。設定を変えても使い回される
            view = ["--headless"] if args.headless else []
            ok = step("書き出し", [GODOT, *view, "--path", ROOT, "--export-release", args.preset, exe], logs / "export.log", EXPORT_LIMIT)
        if ok:
            ok = step("許諾の文", [GODOT, "--headless", "--quit-after", "30",
                                   "--script", ROOT / "tools/release/write_licenses.gd", "--", f"--out={licenses}"],
                      logs / "licenses.log", 60, cwd=tempfile.gettempdir())
    if not ok or not exe.exists() or not licenses.exists():
        sys.exit("書き出せなかった")
    print("できた物:")
    for file in sorted(out.rglob("*")):
        if file.is_file():
            print(f"  {file.stat().st_size / 1e6:8.1f} MB  {file.relative_to(out)}")
    absent = [name for name in NEEDED if not (out / name).exists() or not (out / name).stat().st_size]
    print(f"フォルダに無いか、空の物: {len(absent)}", *absent)
    ok = ok and not absent
    made = [path.name for path in ROOT.iterdir() if path.suffix in (".sln", ".csproj")]
    if made:
        print("C# のファイルができている（要らない）:", made)
        ok = False
    changes = [line for line in git("status", "--short").splitlines() if not line.endswith(".md")]
    note = [f"日時 {datetime.datetime.now():%Y-%m-%d %H:%M}", f"コミット {git('rev-parse', 'HEAD')}",
            f"プリセット {args.preset}", f"エディター {GODOT}", "コミットしていない変更:", *(changes or ["なし"])]
    (out.parent / f"{out.name}_build.txt").write_text("\n".join(note) + "\n", encoding="utf-8")
    ok = list_pck.check(out / f"{NAME}.pck", logs / "pck.txt") and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
