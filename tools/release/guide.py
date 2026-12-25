"""遊び方（docs/play-guide.md）を、1 枚の HTML に直す。外の物は何も読まない。

    .venv/Scripts/python tools/release/guide.py <保存先.html>

export.py が書き出しのたびに呼ぶ。変換の部品は .venv の markdown（uv pip install --python .venv/Scripts/python.exe markdown）。
見出し・表・表の行・箇条書きの数を元の文書と比べ、1 つでも違うか、外の物を読む所があれば、終了コード 1。
"""
import re
import sys
from pathlib import Path

import markdown

sys.stdout.reconfigure(encoding="utf-8")

SOURCE = Path(__file__).resolve().parents[2] / "docs/play-guide.md"
PAGE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body {{ margin: 0; background: #0a151c; color: #e6eae4; font: 16px/1.8 "Yu Gothic UI", "Meiryo", sans-serif; }}
main {{ max-width: 960px; margin: 0 auto; padding: 32px 24px 80px; }}
h1, h2 {{ color: #d9bc82; font-family: "Yu Mincho", "MS Mincho", serif; font-weight: 600; line-height: 1.4; }}
h1 {{ font-size: 30px; }}
h2 {{ font-size: 23px; margin-top: 40px; }}
h3 {{ font-size: 18px; margin-top: 28px; }}
table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
th, td {{ border: 1px solid #5e6f73; padding: 6px 12px; text-align: left; vertical-align: top; }}
th {{ background: #16262f; }}
code {{ background: #16262f; padding: 1px 6px; font-family: Consolas, "MS Gothic", monospace; }}
pre {{ background: #16262f; padding: 12px 16px; overflow-x: auto; }}
pre code {{ padding: 0; }}
blockquote {{ margin: 16px 0; padding: 4px 16px; border-left: 3px solid #5e6f73; color: #a9b5b4; }}
hr {{ border: 0; border-top: 1px solid #2b3d45; margin: 32px 0; }}
@media print {{ body {{ background: #fff; color: #000; }} h1, h2 {{ color: #000; }} th, code, pre {{ background: #eee; }} blockquote {{ color: #333; }} }}
</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def count_source(text):
    """元の文書の数。囲みの中（```）は数えない。"""
    lines = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S).splitlines()
    rules = sum(bool(re.match(r"\s*\|[\s:|-]+\|\s*$", line)) for line in lines)
    return {
        "見出し": sum(bool(re.match(r"#{1,6} ", line)) for line in lines),
        "表": rules,
        "表の行": sum(line.lstrip().startswith("|") for line in lines) - rules,
        "箇条書き": sum(bool(re.match(r"\s*(?:[-*]|\d+\.) ", line)) for line in lines),
    }


def count_page(page):
    return {
        "見出し": len(re.findall(r"<h[1-6][ >]", page)),
        "表": page.count("<table>"),
        "表の行": page.count("<tr>"),
        "箇条書き": page.count("<li>"),
    }


def make(target):
    text = SOURCE.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", text, re.M).group(1).strip()
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"], tab_length=2)
    page = PAGE.format(title=title, body=body)
    target.write_text(page, encoding="utf-8")
    wanted, made = count_source(text), count_page(page)
    outside = re.findall(r"<(?:link|script|img|iframe)\b[^>]*>|@import[^;]*|url\([^)]*\)", page)
    print(f"{target.name}: {title}")
    print("  " + "、".join(f"{name} {made[name]}/{count}" for name, count in wanted.items()) + f"、外の物を読む所 {len(outside)}")
    return wanted == made and not outside


if __name__ == "__main__":
    sys.exit(0 if make(Path(sys.argv[1])) else 1)
