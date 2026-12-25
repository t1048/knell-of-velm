"""書き出しと確認の共通: Godot の排他ロック、時間制限つきの起動、ログの走査。"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path.home() / ".claude/skills/godot-game-dev/scripts"
GODOT = os.environ.get("GODOT_BIN") or r"D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe"
NAME = "KnellOfVelm"
OUT = ROOT / "build" / NAME

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, str(SKILL))
from godot_lock import acquire_lock  # noqa: E402


def run(command, log, limit, env=None, cwd=None):
    """command を limit 秒まで動かし、出力を log に書く。終了コード。時間切れは、起動した物だけを止めて "timeout"。"""
    with open(log, "wb") as out:
        process = subprocess.Popen([str(part) for part in command], stdout=out, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, env=env, cwd=cwd)
        try:
            return process.wait(limit)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
            process.wait(20)
            return "timeout"


def scan(log):
    """ログの中の (エラーの行, 警告の行)。"""
    text = Path(log).read_bytes().decode("utf-8", errors="replace")
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    errors = [line for line in text.splitlines() if re.search(r"\bERROR\b|Parse Error", line)]
    warnings = [line for line in text.splitlines() if re.search(r"\bWARNING\b", line)]
    return errors, warnings


def lock(what, wait=3600):
    return acquire_lock([what], wait)
