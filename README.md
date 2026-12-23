# 沈鐘のヴェルム ― KNELL OF VELM

死者を眠らせる鐘が沈黙した水没の王国で、顔のない「鳴らし手」が三つの鐘を打ち直す、三人称視点のソウルライク・アクション RPG。Godot 4.8 製、Windows 向け、コントローラー対応。初見 60〜90 分。モデル・動き・音・物語はすべて自作。

## 現在の状態（2026-12-24）

**設計の段階。まだ遊べない。** 仕様書・全体設計・戦闘設計がそろい、キャラクター制作の工程（A0）を検証中。公開 URL はない。テストの結果はまだない（[docs/test-report.md](docs/test-report.md)）。

## 動かし方

ゲームの起動シーンは CORE-1 で作る。できた後は次で起動する。

```powershell
& 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64.exe' --path D:/Document/repo/knell-of-velm
```

操作は [docs/design/vision.md](docs/design/vision.md) 5 章の表。取り込み・起動の確認・Blender のコマンドは [AGENTS.md](AGENTS.md) 3 章。書き出し（exe）の手順は REL-1 で足す。

## 構成

| 場所 | 内容 |
|---|---|
| `src/` | ゲームのコードとシーン（部品ごとのフォルダ） |
| `data/` | 数値と文言（JSON） |
| `assets/` | 自作のモデル・音・図形 |
| `tools/` | 制作の道具（Blender・音の合成・確認用） |
| `docs/` | 文書 |

`src/`・`data/` はこれから作る。詳しい割り当ては [全体設計](docs/design/architecture.md) 2 章。

## 文書

| 文書 | 内容 |
|---|---|
| [docs/spec.md](docs/spec.md) | 仕様書の入口。受け入れ基準、計画、作業ボード |
| [docs/design/vision.md](docs/design/vision.md) | ディレクターの方針（正本） |
| [docs/design/architecture.md](docs/design/architecture.md) | 全体設計。部品どうしの約束、データ、セーブ、骨とクリップ |
| [docs/design/combat.md](docs/design/combat.md) | 戦闘の規則と数値、敵とボス、収支 |
| [docs/test-report.md](docs/test-report.md) | テスト観点と結果、欠陥、教訓 |
| [docs/pm/README.md](docs/pm/README.md) | 体制と、判断を上げる基準 |
| [docs/pm/decisions.md](docs/pm/decisions.md) | 決定ログ |
| [AGENTS.md](AGENTS.md) | 作業者向けの手引き |
