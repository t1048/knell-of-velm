# 沈鐘のヴェルム ― KNELL OF VELM

死者を眠らせる鐘が沈黙した水没の王国で、顔のない「鳴らし手」が三つの鐘を打ち直す、三人称視点のソウルライク・アクション RPG。版 **1.0.1** ／ 企画・監督: **t1048**。Godot 4.8 製、Windows 向け、コントローラー対応。モデル・動き・音・物語はすべて自作。

遊ぶ人向けの説明は [docs/play-guide.md](docs/play-guide.md) をご覧ください。

## 現在の状態（2026-12-26）

2026-12-25 に 1.0.0 を納品し、ディレクターのプレイの感想を受けて直した **1.0.1** を配ります（`build/KnellOfVelm/`、`build/KnellOfVelm-1.0.1.zip`。コードの版は `build/KnellOfVelm_build.txt`）。1.0.1 の直し: 大鉈と鐘割りの動き、武器の握りと手首、雑魚が連打から決まった動きで抜けて返す（D-052。体力と攻撃力は 1.0.0 のまま）、雑魚が崩れても致命に入らない（D-051）、音量の既定を 60% に（D-053）。検証用の区域（`test_room`・`sample_*`）は残っていますが、通常のプレイでは出ません（D-048）。

- **1.0.1 で確認済み**: exe と zip の単体起動、4 区域・店・設定・続きから・結末の始まりで ERROR 0（REL-3）。墓所の後半（1 回目）と大鐘楼（2 回目）を、値を弱めない本番のまま操作役が突破（CLR-3・CLR-3b）。
- **1.0.0 で確認済み**: 取り込み・全 `.gd`（370 本）読み込み・タイトルと全 4 区域起動、exe の書き出し（自作アイコン・版 1.0.0.0・`THIRD_PARTY_LICENSES.txt`・`遊び方.html` 同梱）、外部フォルダ（日本語・空白あり）での起動・4 区域・店・設定・続きから・結末の始まり・初回暗転（7.57 秒、見本写り込み 0）、終了 0・ERROR 0（REL-2a／FIX-5）。`docs/play-guide.md` の 71 項目と実装の食い違い 0 件（REV-5）。
- **確かめていないこと**: Windows 10 での動作、ほかの PC での動作、ダウンロード時の Windows の警告、実機のコントローラーでの通し、人の目と耳での最後までの確認、敵を弱めない休みなしの通し、exe での結末の終わりまで。

## 動かし方（開発）

環境は [AGENTS.md](AGENTS.md) 2 章を参照。Godot を使う前はスキル `godot-game-dev` の `SKILL.md` を読み、コマンドは `godot.ps1`（排他ロック付き）を通します。

```powershell
$env:GODOT_BIN = 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe'
$skill = 'C:/Users/kento/.claude/skills/godot-game-dev'
$proj  = 'D:/Document/repo/knell-of-velm'

# 取り込み（初回・素材の追加変更・class_name 追加のたび）
& "$skill/scripts/godot.ps1" --path $proj --import *> "$proj/_tmp_import.log"; $LASTEXITCODE
python "$skill/scripts/scan_godot_log.py" "$proj/_tmp_import.log"; $LASTEXITCODE

# 起動の確認（自動終了）
& "$skill/scripts/godot.ps1" --path $proj --quit-after 600 *> "$proj/_tmp_boot.log"; $LASTEXITCODE
python "$skill/scripts/scan_godot_log.py" "$proj/_tmp_boot.log"; $LASTEXITCODE

# 遊ぶ（窓が出る）
& 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64.exe' --path $proj
```

## 書き出しと exe 確認

```powershell
# exe の書き出し（build/KnellOfVelm/）
python tools/release/export.py; $LASTEXITCODE

# 外部フォルダ（日本語・空白を含む）での起動確認
python tools/release/check_exe.py plain; $LASTEXITCODE   # タイトルまで。約 25 秒
python tools/release/check_exe.py; $LASTEXITCODE         # 各区域・店・設定・続きから。約 2 分
```

Blender（同時 1 本）:

```powershell
& 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --python <script.py>
```

## フォルダ構成

| 場所 | 内容 |
|---|---|
| `src/` | ゲームのコードとシーン（`audio/`・`autoload/`・`bosses/`・`camera/`・`core/`・`enemies/`・`fx/`・`main/`・`npc/`・`player/`・`save/`・`ui/`・`world/`） |
| `data/` | 数値と文言（JSON。`moves/`・`text/` ほか） |
| `assets/` | 自作のモデル・音・UI 画像（`audio/`・`characters/`・`fx/`・`ui/`・`world/`） |
| `tools/` | 制作・検証・書き出しの道具（`audio/`・`blender/`・`preview/`・`release/`・`ui/`・`world/`） |
| `build/KnellOfVelm/` | 書き出し先（`KnellOfVelm.exe`・`KnellOfVelm.pck`・`THIRD_PARTY_LICENSES.txt`・`遊び方.html`） |
| `docs/` | 遊び方・仕様書・設計書・テスト報告・進行管理 |

## 文書

| 文書 | 内容 |
|---|---|
| [docs/play-guide.md](docs/play-guide.md) | 遊び方（操作・保存・設定・困ったとき） |
| [docs/spec.md](docs/spec.md) | 仕様書の入口。受け入れ基準・計画・作業ボード |
| [docs/test-report.md](docs/test-report.md) | 確認結果・欠陥・引き継ぎ事項 |
| [docs/test-history/](docs/test-history/) | 過去の区切りの記録・直し終えた欠陥と申し送り |
| [AGENTS.md](AGENTS.md) | 作業者向けの手引き（環境・排他・Git・落とし穴） |
| [docs/pm/README.md](docs/pm/README.md) | 体制・判断を上げる基準 |
| [docs/pm/decisions.md](docs/pm/decisions.md) | 決定ログ |
| [docs/pm/handoff.md](docs/pm/handoff.md) | 引き継ぎ書 |
| [docs/design/vision.md](docs/design/vision.md) | 方針（マスター） |
| [docs/design/architecture.md](docs/design/architecture.md) | 全体設計・部品の署名・データ・セーブ・書き出し手順 |
| [docs/design/combat.md](docs/design/combat.md) | 戦闘の規則・数値・敵とボス |
| [docs/design/world.md](docs/design/world.md) | 区域とつながり |
| [docs/design/characters.md](docs/design/characters.md) | 形・骨格・取り込み・敵を足す手順 |
| [docs/design/animation.md](docs/design/animation.md) | 動きの作り方 |
| [docs/design/art.md](docs/design/art.md) | 美術・色・材質・光 |
| [docs/design/audio.md](docs/design/audio.md) | 音楽・効果音・環境音 |
| [docs/design/ui.md](docs/design/ui.md) | 全画面の配置・操作・HUD・ボタン絵 |
| [docs/design/save.md](docs/design/save.md) | セーブと進行の仕組み |
| [docs/design/story.md](docs/design/story.md) | 物語と文言 |
