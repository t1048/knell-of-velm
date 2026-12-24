"""glb から取り出された画像の取り込み設定を、3D 用 (VRAM 圧縮) に直す。
  python tools/blender/set_import.py assets/characters/player [フォルダ ...]
最初の --import の後に 1 回実行し、もう一度 --import する。.import を消さない限り、作り直しても設定は残る。
既定のままだと 2048 の画像 3 枚で約 64 MB の映像メモリを使う (圧縮すると約 11〜16 MB)。
"""
import glob
import os
import re
import sys

for folder in sys.argv[1:]:
    for path in sorted(glob.glob(os.path.join(folder, "*.jpg.import")) + glob.glob(os.path.join(folder, "*.png.import"))):
        text = open(path, encoding="utf-8").read()
        new = re.sub(r"compress/mode=\d", "compress/mode=2", text)
        new = re.sub(r"compress/normal_map=\d", "compress/normal_map=" + ("1" if "_normal." in path else "2"), new)
        new = re.sub(r"detect_3d/compress_to=\d", "detect_3d/compress_to=0", new)
        if new != text:
            open(path, "w", encoding="utf-8", newline="\n").write(new)
        print("ok" if new == text else "直した", path)
