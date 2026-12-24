# 背景の部品の作り方

形と色の決まりは [art.md](../../../docs/design/art.md) 1・5・7・8 章、寸法と個数は [world.md](../../../docs/design/world.md) 12 章。ここは「どう作るか」と「どう組むか」。

## 1. ファイル

| ファイル | 役割 |
|---|---|
| `noise.py`、`layers.py`、`marks.py` | 端がつながる模様の部品、12 の面、印 16 個・むら・水面 |
| `build_textures.py` | 画像 5 枚を `assets/world/shared/` へ（変わった層だけ計算。約 2〜20 秒） |
| `kit.py` | 形の道具。`Mesh.stone`（面取りした石）、`block`（落ちた石・梁）、`rings`（柱）、`bell`（口の輪郭） |
| `parts_stone.py`、`parts_build.py` | 部品の形（床・壁・口／柱・天井・階段・胸壁・扉・碑文） |
| `shapes.py` | 仕掛け・自然の道具。`tube`（曲がった棒）、`hoop`（輪）、`lathe`（回した形）、`clip`（石を平面で割る）、`ribbon`（鐘の胴に貼る線） |
| `parts_bells.py`、`parts_lift.py`、`parts_nature.py`、`parts_light.py`、`parts_far.py` | 灯鐘と三つの鐘／昇降機と鎖／瓦礫と岩／霧の壁と青白い光／遠景 |
| `parts.py`、`parts_more.py` | 部品の一覧: 作る関数、形違いの数、三角形の上限、当たりの形。動く部品の軸・状態・光・立つ位置は `parts_more.py` の `NOTES` |
| `check_kit.py` | 上限・寸法・境の一致・裏返りの検査（Blender なしで 1 秒） |
| `build_kit.py` | Blender で `.glb` と `parts.json` を書き出す（約 3 秒） |
| `tools/preview/kit_preview.tscn` | Godot で組んで撮る・明るさを測る（約 20 秒）。仕掛け・自然・遠景は `--shots=props --views=rest,toll,…`（`kit_props.gd`） |

## 2. コマンド

```powershell
$env:GODOT_BIN = 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe'
$skill = 'C:/Users/kento/.claude/skills/godot-game-dev'; $proj = 'D:/Document/repo/knell-of-velm'
.venv/Scripts/python tools/blender/world/build_textures.py                 # 画像。--only slab で 1 層だけ下見 (tools/blender/_tmp/world/)
.venv/Scripts/python tools/blender/world/check_kit.py                      # 形の検査。終了コード 0
& 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --python tools/blender/world/build_kit.py    # -- --only wall_4 で 1 個だけ
& "$skill/scripts/godot.ps1" --path $proj --import *> "$proj/_tmp_import.log"
python "$skill/scripts/godot_lock.py" 600 $env:GODOT_BIN --path $proj --position '-4000,-4000' --resolution 1920x1080 res://tools/preview/kit_preview.tscn '--' --shots=corner,floor,parts,measure *> "$proj/_tmp_kit.log"
```

撮影の引数は `kit_preview.gd` の先頭。直した所だけ見るときは `--shots=corner --views=arch` や `--shots=parts --only=wall_4`。

## 3. 部品を 1 つ足す手順

1. `parts_*.py`（組が違えば新しいファイル）に、`Mesh` を返す関数を書く。座標は Godot と同じ（X 横、Y 上、+Z が表）、原点は床の中心。石は `m.stone(面, 角の並び, 表の高さ, 目地の底の高さ)`。
2. `parts.py` の `PARTS` に、関数・形違いの数・三角形の上限（art.md 8 章）・当たりの形・塩の段を 1 行足す。動く物はメッシュを分け、原点を回る軸に置く（`meshes()` の `door_2` が手本）。
3. `check_kit.py <名前>` を通す。上限を超えたら、石の数（目地）を減らす。面取りはやめない。
4. `build_kit.py -- --only <名前>` → `--import` → `kit_preview.tscn -- --shots=parts --only=<名前>` で撮り、自分で見る。見本の一角へ置くなら `kit_corner.gd` の `build()`。
5. `.glb`・`.glb.import`・`parts.json`・スクリプトを名指しでコミットする。

別の組（`a_shore` など）を作るときは、`build_kit.py` の `GROUP` と `parts.py` の一覧を組ごとに分ける（今は `common` だけ）。`.glb.import` は最初の 1 回だけ `build_kit.py` が書く。材質の種類を増やしたときは、`.import` を消してから書き出す（消さないと、新しい材質が差し替わらない）。

## 4. 継ぎ目を消す決まり（床と壁を足すときは必ず守る）

- **境で石を切らない。** 2 m の格子の線の上では、石が隣の部品へまたがる。またぐ辺（`open_`）の高さは床 0・壁 `FACE`、面取りは `RIM` に固定。床の目地は、線を奇数 m の所で直角に横切る。だから、どの向き・どの床とも合う。
- **壁の段の高さ** `COURSE` と、またがる段 `OPEN`（1・3 段目）は、全部の壁で同じ。またがる段には、途中に目地を 1 つ以上入れる（無いと、石の色が境で切れる）。
- **模様はワールドの位置から貼る。** `UV2.y`（1・2・3 = X・Y・Z の向きへ投影）、`UV` = 石の種の位置。種から石ごとの明るさ・模様の場所・向きが決まり、またがる石は両側で同じ値になる。曲がった面と動く扉だけ `UV2.y` = 0 で、`UV` をそのまま使う。
- 種の位置は 0.25 m 刻み。**部品は 0.25 m の倍数の位置・90 度単位の向きに置く。**

## 5. 組み方（区域を作る人へ）

- `parts.json` に、メッシュの名前・三角形・当たり・`surface`・扉の軸・破片の位置がある。メッシュは `.glb` を開いて `MeshInstance3D.mesh` を取り、形ごとに `MultiMesh` へ入れる（`kit_preview.gd` の `put`・`flush` が手本）。`custom_data` = 塩・濡れと苔・明るさ（0.5 が基準）・ずらし。
- **壁の角**: 壁の中心線を格子の線に置き、角では片方の壁を外へ 0.25 m ずらす。または角に `pillar_6` を立てる。
- **続く壁・床の当たりは、部屋ごとに大きな箱 1 つにまとめる**（art.md 7 章）。
- `open_top_only` の形（`wall_4_d`・`wall_4h_c`）は、上の段の石が 1 個抜けている。上に天井や壁が載る所へ置かない。外の壁では 4 枚に 1 枚くらい混ぜると、輪郭が切れて遺跡らしく見える。
- `wall_broken_4` は −X 側が 3 m の壁へ、+X 側が高さ 1.35 m で終わる。`parapet_2` は +Z が外。`parapet_2_c` は落ちる縁の印で、当たりを付けない。
- `vault_4` は原点が曲面の付け根で、上へ 1 m。6 m の部屋では y = 5.0 に置く。その下の柱は `pillar_6` を高さ 0.835 倍にする。
- `arch_2` の口に `door_2`・`wall_crack_2` が、`arch_4` の口に `door_4` がぴったり合う（同じ原点に置く）。`door_2` は +Z が閂の側。閂は `door_2_bar`。
- 区域の値は `kit.tres` を複製して、`wet`・`salt`・`moss`・`tide_top`・`stone_tint` を変える（art.md 4 章）。潮の線を使わない区域は `tide_top` = −100。
- ひびと鐘の印を光らせるときは、`kit_marks.tres` を複製して `glow` を上げる。

## 6. つまずいた点

| 起きたこと | 原因 | 対策 |
|---|---|---|
| 4 m ごとに縦の細い線が見える | 壁の端をふさぐ面が、目地の溝の中に板のように見えた | 端の面を `INSET` だけ奥へ下げた |
| 口の上に細い隙間 | 目地の底の面が、上の段まで届いていなかった | 上の段と 6 cm 以上重ねる |
| 塩が迷彩柄に見える | 縁が急で、壁全体に同じ量が付いた | 縁を広くぼかし、壁では縦に垂れる模様にし、段の上だけ多くした |
| 裾の段で模様が引き伸ばされる | 正面からの投影を、急な面へ使った | 急な面取りは `stone()` が投影の向きを変える |
| 板の模様が横に流れてぼける | `stone()` の `uv` に渡る点は、面の (a, b) でなく部品の (x, y, z) | 水平の面では `p[0]` と `p[2]` を使う |
| 皿の内側が見えない | `lathe` は胴の外側を自分で見分ける。外から内へたどる皿では逆になる | `face=1` を渡す |
| 鐘の胴に貼った帯が欠ける | 帯の分割が胴と違い、面の中へ沈んだ | 分割の数と `phase` を胴に合わせる |
| 口の頂が尖って見える | 頂に角の点が来た | `bell()` の `dome` を奇数にし、頂に石を 1 個置く |

## 7. 仕掛け・自然・遠景の使い方（KIT-1b）

値は全部 `parts.json` にある: `axes`（回る軸。角度は目安）、`slides`、`states`（見せる・隠すメッシュ）、`light`、`markers`（立つ位置。人は −Z を向く）、`choose_one`、`glow_nodes`。`.glb` の場面をそのまま置き、メッシュの `visible` と材質だけを切り替える。手本は `tools/preview/kit_props.gd`。

**動かす部品と軸**（原点 = 軸。部品の原点からの位置 m）

| 部品 | メッシュ | 軸の位置 | 動き |
|---|---|---|---|
| `rest_bell` | `rest_bell_bell`（鐘・横木・綱の腕） | (0, 2.30, 0) | X 軸で ±14 度 |
| | `rest_bell_rope`（綱。鐘の子） | 鐘から (0, 0.085, 0.675) | 鐘と逆に回して、いつも真下へ垂らす |
| | `rest_bell_clapper`・`_glow`（舌・灯。鐘の子） | 鐘と同じ | `_clapper` だけ少し遅らせて ±10 度 |
| `toll_bell` | `toll_bell_bell`（鐘。印と割れ目は子） | (0, 3.22, 0) | X 軸で ±5 度まで（計算で、脚との隙間は 5 度で 6 cm、7 度で 0） |
| | `toll_bell_striker`（丸太と鎖） | (0, 3.56, 1.86) | X 軸。引く −6 度 → 当たる +15 度（点の計算で、先が胴に届く角度） |
| `lift_6` | `lift_6_gate`（門） | 閉じた時の床 | 真下へ 1.14 m 沈めて開ける。人に当たらない |
| | `lift_6_lever`（梃子） | 台から (0, 0.30, 0) | X 軸で ±28 度 |

- **灯鐘の 2 つの姿**: 眠り = `rest_bell_crust`（窓と口を塞ぐ塩）を見せ、`_glow`・`_halo` を隠し、光を消す。灯 = その逆。初めて打つ瞬間に塩を消し、`salt_burst` と灯を同時に出す。2 回目からは塩を出さない。`_halo` は遠いほど大きく明るく見え、110 m で消える。
- **三つの鐘**: `toll_bell_mark_a`（舟と波 = 岸）・`_b`（屋根と波 = 街）・`_c`（塩の結晶 = 墓所）から 1 つだけ見せる。鳴らした後は、`glow_nodes` に `kit_marks.tres` の複製（`glow` 1.6）を付け、青白い光を足す。
- **昇降機の組み方**: `lift_6_deck` の縁（中心から 2.93 m = `rail_line`）に、`rail_2`（2 m）と `rail_1`（1 m）を並べ、乗り口の 2 m に `jamb` と `gate` を置く。どれも +Z が外。乗り口が真ん中（D-g）なら 2 m が 2 枚、1 m ずれる所（B-p）なら 1 m と 2 m + 1 m。床のない階の乗り口にも `jamb` と `gate` を置く。`chain_at` の 4 か所に `chain_4` を立てる。`.glb` には組む前の部品が原点に重なって入っているので、使うメッシュだけを見せる。
- **鎖** `chain_4` は 4 m ごとに、そのまま上へつながる。昇降機の太い鎖は 2 倍に拡大する。
- **岩**: `rock_4_a` 台、`_b` 立った板、`_c` 低い 2 つ。0.7〜2.2 倍で使える（模様はワールドの位置から貼るので伸びない）。底は床下 0.28 m まで。斜面では沈めて置く。当たりは形ごとに `only_for`。
- **霧の壁**: `fog_gate_a` は `arch_4` の口に合う。広い口（D-i の幅 8 m）は `fog_gate_b` を 2 枚並べる。重なりは幕 2 枚まで。`sealed` を 1 にすると濃くなる（戦いの間）。通り抜ける間は `part` を 1、`part_at` を人のワールドの位置にすると、体のまわりだけ晴れる。値は材質を複製してから変える。色 `color`・`shade` は区域に合わせる。
- **青白い光**: `echo_pool_a` = 響き溜まり（広い波紋と、縦に長い筋）、`echo_pool_b` = 拾い物（小さな輪と、浮く 1 粒）。光源は要らない。
- **遠景**: 材質 `kit_far.tres` は区域ごとに複製し、`haze` を**区域の霧の色と同じ**にする（裾が海の霧へ溶ける）。区域 B の値は `haze #22344A`・`lit #3F5570`・`shade #111A28`。置き場所の始めの値（区域のワールド座標）:

| 物 | 位置 | 向き | 使う区域 |
|---|---|---|---|
| `far_tower_a` 大鐘楼 | (0, −4, −190) | 0 | A・B。実際の塔（z −50）に置くと頂が画面に入らないので、遠くへ離す |
| `far_tower_b` 鎖の塔 | (25, 0, −13) | 0 | A |
| `far_town_a` 街 | (150, 0, −20) | −90 | A |
| `far_town_b` 岸（灯鐘の灯 `far_town_b_light` つき） | (6, 0, 30) | 90 | B・D。灯は、灯鐘 A1 を灯した後だけ見せる |

遠景は影を落とさない設定（`cast_shadow` = 切）で置く。
