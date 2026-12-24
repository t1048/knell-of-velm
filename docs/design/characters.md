# キャラクター制作の工程

主人公・敵・ボス・NPC の `.glb` を、Blender 5.3 の Python スクリプトだけで作る手順。骨の名前・クリップ名・長さの約束は [architecture.md](architecture.md) 12 章、技の時刻は [combat.md](combat.md) が正で、この文書は「どう作るか」のうち形・骨格・確認・敵を足す手順を書く。動きは [animation.md](animation.md)、できたキャラクターごとの記録は [characters-notes.md](characters-notes.md)。

最初に読む所: 初めての人は 1〜3 章と 7 章（敵を足す手順）。動きだけの人は [animation.md](animation.md)。困ったら 9 章。

## 1. 全体の流れ

```
実行 (build_<ID>.py → kov/build.py)   下の全部を順に行う。キャラクターごとに書くのは 10 行ほど
形 (<ID>_model.py)            寸法と部品の並び
  └ 部品 (kov/mesh.py, body.py)  格子の点 → 面・UV・重み・汚れの値
素材 (kov/materials.py)       手続きの素材 → 色 / 遮蔽・粗さ・金属 / 法線 の 3 枚へ焼く
動き (<ID>_clips.py)          腰・背骨・手先・足先の指示（キー）
  └ 姿勢 (kov/pose.py)          IK で全部の骨を解く
  └ 布   (kov/anim.py Sway)     揺れ骨を物理で計算して焼く
書き出し (kov/export.py)      assets/characters/<ID>/<ID>.glb と <ID>_clips.json
確認 (tools/preview/)         Godot で再生して撮る
```

手で触る `.blend` は無い。スクリプトを 1 回動かせば、いつでも同じ物ができる。

| ファイル | 役割 | 敵で使い回すか |
|---|---|---|
| `kov/mathx.py` | 補間（行き過ぎの出ない `pchip`）、回転、雑音 | そのまま |
| `kov/rig.py` | 共通の骨格。`Build` に体格（骨の長さ）を渡す。`add_chain` で揺れ骨、`add_rider` で背負った物の骨 | そのまま。値だけ変える |
| `kov/mesh.py` | `Loft`（断面をつないだ曲面）、`thick`（厚み・縁・穴）、`tube`、`revolve`、`dome`、`box`、`mirror`、重み、組み立て | そのまま |
| `kov/body.py` | 袖・手・籠手・肩当て・肘膝の当て金・脚・靴・すね当て・外套・腰布 | そのまま。引数で大きさと素材を変える |
| `kov/materials.py` | 金属・布・革の素材と、焼き込み | `LIBRARY` に色違いを足す |
| `kov/pose.py` | 指示 → 全部の骨の向き（IK、手首の制限、床への接地） | そのまま |
| `kov/anim.py` | `Clip`、布の物理 `Sway`、Action への書き込み、数値の要約 | そのまま |
| `kov/clips.py` | `idle`・`locomotion`・`roll` の生成関数、`keyed`、時刻の読み込み `times` | そのまま。構え（stance）と速さを渡す |
| `kov/shared.py` | **敵の共通の動きの土台**: 癖 `Manner`、組み立て `act`、待機 `idle`、歩き・走り `gait` | そのまま。`Manner` の値だけ書く（animation.md 9 章） |
| `kov/shared_hits.py` | 共通の動き: `hit_light`・`stagger`・`crit_victim`・`death` | そのまま |
| `kov/render.py`、`kov/export.py` | 確認画像、`.glb` の書き出し | そのまま |
| `kov/build.py` | 組み立ての流れ全部（形 → 焼き込み → 部品分け → 動き → 書き出し → 確認画像）と、共通の引数 | そのまま。`Character` を 1 つ書いて `run()` を呼ぶ |
| `player_model.py`、`player_clips.py`、`build_player.py` | 主人公だけの形・動き・実行 | 鎧を着る相手を作るときの手本 |
| `risen_folk_model.py`、`risen_folk_clips.py`、`build_risen_folk.py` | 潮起きの民の形・動き 13・実行 | **敵を足すときの手本**（色違い、付け外しする部品、癖、素手の攻撃 3、伏せと起き上がり） |
| `garum_model.py`、`garum_clips.py`、`build_garum.py` | 渡し守ガルムの形・待機と癖・実行 | **大きい相手と両手武器の手本**（animation.md 11 章・7.2） |
| `garum_attacks.py`、`garum_rites.py` | ガルムの技 7 つ／登場と撃破 | **長い武器の技と、物語の身ぶりの手本**（animation.md 12 章） |
| `risen_soldier_model.py`、`risen_soldier_clips.py`、`risen_soldier_attacks.py`、`build_risen_soldier.py` | 潮起きの兵の形・動き 14・技 3 つ・実行 | **剣と盾を持つ敵の手本**（7.3、animation.md 9.1。武器を glb に入れて体と 1 つにする、縦のままの盾、軽い小物 `chip`、起き上がり `rise`） |
| `eda_model.py`・`tolk_model.py`・`pilgrim_model.py`、`<ID>_clips.py`、`build_<ID>.py` | 話せる 3 人の形・動き・実行 | **戦わない人・座る人・子どもの手本**（7.4） |
| `lantern_bearer_model.py`、`lantern_bearer_clips.py`、`lantern_bearer_attacks.py`、`lantern_bearer_lamp.py`、`build_lantern_bearer.py`、`build_fire_shell.py` | 灯持ちの形・動き 10・技 3 つ・提灯の振り子・実行と、投げて飛ぶ玉だけの glb | **光る持ち物・一続きの長い衣・手に提げて揺れる物の手本**（7.5、animation.md 16 章） |
| `bell_breaker_model.py`、`bell_breaker_clips.py`、`build_bell_breaker.py` | 鐘割りの形・待機・実行 | **背負う大きな物・割れ目・粉をかぶった素材・床に立てた武器の手本**（7.6） |
| `salt_lancer_model.py`、`salt_lancer_clips.py`、`salt_lancer_attacks.py`、`salt_lancer_hits.py`、`build_salt_lancer.py` | 塩の槍兵の形・移動・技・槍にすがる動き・実行 | **関節だけが光る体・両手で斜めに構える長い槍・育った結晶の手本**（7.7） |
| `izel_model.py`、`izel_clips.py`、`build_izel.py` | 塩の聖女イゼルの形・待機・実行。`--trial` で、下見の動き 5 つ（歩き・走り・突進・斬り・ひざまずき）も入れる | **床を引く長い布・両手の武器・骨の拡大率で伸びる刃の手本**（7.8） |
| `kov/posed.py` | 座るなど、いつも同じ姿勢の人の布を、その姿勢のまま形にする（`stand`・`Rings`・`near`・`unpose`）。菱形の網 `lattice` | そのまま（7.4） |
| `kov/polearm.py` | 長い武器の太刀筋を世界の方位と仰角で書く `strike`。手首の逃がし・面の向き・止まる間 | そのまま（animation.md 12 章） |
| `player_attacks.py` | 主人公の直剣の 2 段目以降・強・走り・回避後と、盾の動き | 技を書くときの手本 |
| `player_cleaver.py` | 主人公の大鉈の技 5 つと、刃の向きを世界で書いて刃筋を通す `swing` | **片手の重い武器の手本**（animation.md 18 章） |
| `player_spear.py`・`player_royal.py` | 主人公の長槍の技 5 つ／王の剣の強攻撃 | **片手の突きの手本**（animation.md 19 章） |
| `player_reactions.py` | 主人公の被弾 4・致命 2・回復 | 倒れ・死亡・致命を書くときの手本 |
| `player_rites.py` | 主人公の道具と演出 9（鐘を打つ・休息・立つ・押す・拾う・持ち替え・鐘技 2・大鐘） | 手を物に合わせる動きの手本（animation.md 8 章） |
| `weapons_model.py`、`build_weapons.py` | 武器と盾、回復で手に持つ小瓶（`clear_vial`。主人公のフォルダへ出る） | 関数を足す |
| `set_import.py` | Godot が glb から取り出した画像を VRAM 圧縮の設定にする | フォルダを渡す |
| `check_clips.py` | 動きの数値確認（Blender を起動しない。約 4 秒） | `--character=<ID>` |
| `check_glb.py` | 書き出した glb の確認（長さ・ループ・速さ・足の滑り） | `<ID>` を渡す |
| `compare_glb.py` | 2 つの glb の三角形・頂点・骨・クリップの差 | 共通部品（`kov/`）を直した後、前からあるキャラクターで使う |
| `check_moves.py` | 攻撃の届く距離・刃の高さ・連撃のつなぎ目の確認（Blender を起動しない。数秒） | 名前の頭で技を選ぶ（`check_moves.py cleaver`）。武器の長さは `TIP` に足す。`crit --arm=cleaver` で、致命をその武器で行ったときの刃の道 |
| `check_floor.py` | 倒れる動きが床へめり込む深さを、実際のメッシュで測る | `--character=<ID>` |
| `check_lance.py` | 槍兵の穂先・石突きの床からの高さと、柄の軸から体の面までの近さ（部品ごと）、待機の背の高さ | 槍兵だけ。クリップ名を渡す |
| `check_hem.py` | 長い裾の揺れ骨の、先の高さ・傾き・速さと、引き裾が刃・すねにどこまで近づくか。`--set=SkirtF:damp=9,grav=16` で、形を書き換えずに揺れ骨の値を試せる（1 クリップ約 2 秒。別々に起動して並行に走らせてよい） | `--character=<ID>`（既定 `izel`）。下見の動きの名前も渡せる |
| `check_props.py` | 主人公の手・柄頭・盾と、実物の鐘・扉・梃子・綱とのへだたり（mm） | 主人公だけ。組は中の `CASES` に足す |
| `check_actor.py` | 敵の攻撃が届く距離（`reach`）と、致命で主人公の刃が体のどこを通るか（`crit`） | `--character=<ID>`。`reach` は素手の手か、`<ID>_clips` の `HITBOX` の形（揺れ骨に付いた判定も測る） |
| `check_npc.py` | 話せる 3 人の手と物の距離、槌が当たる時刻、眠る時刻、切り替えの途中の姿勢 | `<ID>` を渡す |
| `check_lamp.py` | 灯持ちの炎の高さ・傾き・床と衣からの離れ、玉と油の出る位置。`--every=0.1` で道筋 | 灯持ちだけ |
| `solve_clips.py` | クリップの計算を並行に行う（`kov/build.py` が呼ぶ） | `<ID>_clips.py` に `NAMES` と `build(only=None)` を書くと使われる |
| `try_manner.py` | 敵の形ができる前に、癖の値を主人公の体で試す | 中の `M` を書き換える |
| `moves_fallback.json` | `data/moves/<ID>.json` ができるまでの時刻の控え | できたら使われない |

## 2. コマンド

```powershell
$b = 'D:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $b --background --python tools/blender/build_weapons.py                      # 武器と盾（約 15 秒）
& $b --background --python tools/blender/build_player.py                       # 主人公を全部（2048 の焼き込みで約 1 分 40 秒）
& $b --background --python tools/blender/build_player.py -- --look             # 形だけ見る（約 30 秒）
& $b --background --python tools/blender/build_player.py -- --bake 1024        # 下見の焼き込み（約 35 秒）
& $b --background --python tools/blender/build_player.py -- --reuse            # 形はそのまま、動きと glb だけ（約 10 秒）
& $b --background --python tools/blender/build_player.py -- --reuse --no-glb --sheets sword_light_1   # コマ並びの画像
& 'D:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe' tools/blender/check_clips.py --wrist   # 数値だけ
& $b --background --python tools/blender/build_risen_folk.py -- --look --tag v1   # 民の形だけ（約 25 秒）
& $b --background --python tools/blender/build_risen_folk.py -- --looks           # 民を全部 + 焼いた後の姿 3 通りの画像（約 45 秒）
```

- 引数はどのキャラクターでも同じ。一覧は `kov/build.py` の先頭。
- **`kov/` を直したら、主人公が変わっていないことを確かめる**（約 45 秒。`assets` も、`--reuse` が使う前回の形も書き換えない）:

```powershell
$t = 'D:/Document/repo/knell-of-velm/tools/blender/_tmp/new_player'
& $b --background --python tools/blender/build_player.py -- --bake 256 --out $t
& 'D:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe' tools/blender/compare_glb.py assets/characters/player/player.glb $t/player.glb   # 「違い 0 件」
```

- 物に触れる動きを直したら `check_props.py`（同じ Python。約 10 秒。形を作り直した後は、先に `check_floor.py` を Blender で動かす）。
- 攻撃と致命を直したら `check_moves.py`（同じ Python）も動かす。
- 倒れる動きを直したら `check_floor.py <クリップ名>`（同じ Python。約 5 秒）。形を作り直した後だけ、先に `& $b --background --python tools/blender/check_floor.py` で重みを書き出す。
- **動きの下見は `--sheets <名> --fast`**（24 コマを 1 枚の描画にまとめる。1 クリップ約 1.5 秒）。長い武器は `--size 3.2 --az 0,90` で、縮尺と見る角度を変える。好きな瞬間は `--at 名前@秒@横の角度,...`（12 枚で約 1 秒）。床の板より下に見えるものは、床へ入っている。
- **形の下見は `--look --fast --clay`**（全部の姿 × 6 方向を 1 枚にまとめ、素材を省く。約 7 秒）。素材も見るときは `--clay` を外す（約 20 秒）。`--at guard_idle@0@40,…` を足すと、構えの姿も同じ画像に並ぶ。`--wear <姿>` で 1 つに絞る。
- 決まった瞬間の拡大画像は `--reuse --no-glb --close 名前@秒@横の角度@見下ろし@高さ@距離,...`（約 10 秒）。下見（`--no-glb`）は、指定したクリップだけを計算する。
- Python の確認はクリップごとに分けて同時に走らせてよい。Blender と Godot は 1 本ずつ。
- 書き出した後は `check_glb.py [<ID>]`（数秒）で、`data/moves` との長さ・ループ・速さの一致、足の滑り（mm）、混ぜたときの滑り、布の高さを測る。不一致があれば終了コード 1。
- 確認画像の置き場所は `--shots <名>` で変える（`docs/screenshots/<名>/`）。画像は 1 クリップ約 7 秒。直したクリップだけを出す。
- 動きを直すときの速い回し方: `player_clips.py` を直す → `check_clips.py`（4 秒）→ `--reuse --no-glb --sheets <名>`（約 20 秒）→ 画像を見る。
- `--reuse` は、骨の名前か重みを変えたら使えない（前回の形を開くため）。その時は `--bake 1024` で作り直す。
- 中間生成物は `tools/blender/_tmp/`（Git に入らず、`.gdignore` があるので Godot も読まない）。リポジトリのほかの場所へ `.blend` や焼いた画像を置かない。Godot が取り込んで、ルートに `textures/` などを勝手に作る。
- 確認画像は `docs/screenshots/a0/`（Git に入らない）。

Godot での確認は 6 章。

## 3. 座標と骨格

| 場所 | 上 | 体の前 | 体の左 |
|---|---|---|---|
| Blender（スクリプトの中） | +Z | **−Y** | **+X** |
| `.glb`・Godot に入れたモデル | +Y | **+Z** | **+X** |
| ゲームの体（`ActorBase`） | +Y | **−Z** | −X |

- モデルの前（+Z）と体の前（−Z）の差は、`Visual` ノードの Y 180 度回転 1 か所で吸収する（architecture.md 1 章）。確認用シーンも同じ形で合わせている。
- 単位は m。足の裏が 0、主人公の兜の頂が 1.80（上の輪まで 1.83）。
- 基準姿勢は、腕を約 45 度下げた A の形で、**手は柄を握った形**。指の骨の角度 0 が握りで、開くときだけ指を回す。
- **武器を持たない敵の手**は、`rig.open_hands()` を呼んでから `body.claw_hand` で作る。指を伸ばした鉤爪の形が、角度 0 になる（骨の名前と数は同じ）。
- 骨は 69 本（主人公。敵は揺れ骨の数だけ違う）: `Root`、`SkeletonProfileHumanoid` の名前の体 22 本、指 16 本（各手: 人差し 3・中指 3・親指 2。中指の骨が中・薬・小の 3 本を動かす）、`WeaponR`・`WeaponL`、揺れ骨 28 本。`Root` は動かさない。
- 揺れ骨: 外套 `CloakA_1..3`〜`CloakE_1..3`（右から左へ 5 列）、腰布 `SkirtFL_`・`SkirtFR_`・`SkirtL_`・`SkirtR_`・`SkirtBL_`・`SkirtBR_` の各 1..2、胸の小鐘 `ChestBell1`。
- **体格を変えても、骨の向きは変えず長さだけを変える**（`Build`）。だから同じ指示から、どの体格の動きも作れる。Godot の BoneMap によるリターゲットは使わない。

### 武器の向き

原点 = 握りの中心。骨の +Y と `.glb` の +Y が刃先（盾は上）、+Z が切る側（盾は表）。`BoneAttachment3D` に子として置くだけで合い、回転は要らない。Blender で形を書くときは、刃先 +Z・切る側と盾の表 −Y。

幅のある武器（大鉈）は、切る側と背で幅を変えてよい（握りの軸から切る側へ 0.18 m、背へ 0.06 m）。長さは握りの中心から先までで、`data/weapons.json` の `blade_length` に合わせる。

柄の半径は 0.015 m 前後、握りの長さは 0.13 m 以上。盾の裏は、握りから 0.08 m 以上離す（手の甲と前腕が入る）。

## 4. 形の作り方

### 4.1 決まった流れ

1. `Loft` で胴・手足の下地になる曲面を決める。鎧はその曲面から `off` だけ浮かせて作る（体に沿い、隙間が出ない）。
2. `grid_at` で点の格子を取り、`thick` で板にする。縁は `rim` で少し盛り上げる。重ね板は `lames`。
3. `.weight(...)` で骨を決める。板金は 1〜2 本の骨へ一定の割合、布と革は `by_joints`（関節でなめらかに切り替え）、垂れ布は `cloth_weights`。
4. 左側だけ作り、`mirror` で右を作る。左右で少し変える（主人公は肩当ての枚数が違う）。
5. `materials.make` → `mesh.assemble` → `mesh.pack_uv` → `materials.bake`。

### 4.2 安っぽく見せないための決まり

- 1 か所につき 2 層以上を重ねる（下地の布 → 板 → 帯や布）。縁は必ず厚みを見せる。
- 円柱や箱をそのまま出さない。断面の半径は 5 点以上で変え、角ばり（`Loft` の最後の値）も使う。
- 布は、襞の数を減らして太さをそろえない（`warp`）。裾は `ragged` でほつれさせる。
- 後ろ姿を最優先で作る。プレイ中に見えるのは、ほとんど背中。
- 顔は見せない。兜の穴の奥は `void`（ほぼ黒）。

### 4.3 素材

- 頂点の値 `edge`（縁からの距離）が全部品に自動で付く。素材の関数はこれを使い、縁の擦れ、縁に沿う彫り線、布の縁取りを描く。`wet`・`wear` は `.tint()` で付ける。
- 敵の色替えは `LIBRARY` に 1 行足すだけでよい。関数は `metal`・`cloth`・`leather`・`plain`。
- 濡れた布は `cloth` の `rough` を 1.0 にする。既定（0.86）のままだと、濡れた所が金属のように照る。
- 色違いは、model に `COLORS = {"b": {素材名: (関数, 引数)}, ...}` を書くと、色の画像だけが 1 枚ずつ増える（法線と粗さは共有）。暗い所では色相より**明るさの差**で見分けがつくので、暗い・中間・明るいの 3 段にする。
- 焼く画像: 主人公は 2048、武器は 1024。通常敵は 1024、ボスは 2048 を目安にする。よく見える部品は `.density(1.4)`、見えない裏は `.density(0.5)`。
- 色は暗めに作る。Blender の確認画像より、Godot のほうが影が暗く青い。最後は必ず Godot で色を見る。

### 4.4 量の目安

| 対象 | 三角形 | 揺れ骨 |
|---|---|---|
| 主人公 | 15,000〜30,000（今は約 30,000） | 28 |
| 通常敵 | 8,000〜15,000（民は 8,600〜9,600） | 12 まで |
| ボス | 20,000〜35,000 | 30 まで |

減らすときは、`Loft` の列・行の数と `cloak(nu, nv)` を下げる。`thick(inner="strip")` は裏を省く既定。升の大きい布では `strip=.3` も付ける（9 章）。

## 5. 動きの作り方

[animation.md](animation.md) へ分けた。古い番号で書かれた所は、次のとおり読み替える。

| 前の番号 | animation.md の章 |
|---|---|
| 5.1 | 1 指示の書き方 |
| 5.2 | 2 走りと歩き |
| 5.2b | 3 転がり・跳び・落下 |
| 5.2c | 4 攻撃と防御 |
| 5.2d | 5 被弾・倒れ・死亡 |
| 5.2e | 6 致命の一撃と、相手側（`crit_victim_*`）が合わせる値 |
| 5.2f | 7 回復（`drink`） |
| 5.2i | 8 物に手を合わせる（`player_rites.py`） |
| 5.2g | 9 敵の共通の動き（`kov/shared.py`・`shared_hits.py`） |
| 5.2h | 10 致命を 2 体で合わせる手順 |
| 5.2j | 11 両手武器と、開く手 |
| 5.2k | 12 長い武器の技（`kov/polearm.py` の `strike`） |
| 5.3 | 13 布と揺れ骨 |
| 5.4 | 14 数値の合格の目安（`check_clips.py`） |

## 6. Godot での確認

`tools/preview/character_preview.tscn` が、`<ID>.glb` と武器を読み、4 方向・拡大・各クリップ 12 コマ × 2 方向を撮って自動で終わる。引数（`'--'` の後ろ）:

| 引数 | 意味 |
|---|---|
| `--character=<ID>` | 既定は `player` |
| `--mode=sheet`／`demo`／`lineup` | コマ並び（既定）／続けて再生（主人公のクリップ名を使う）／**敵の見分け**: 色 × 部品の一覧、6 体と主人公の並び（明るい所と暗い所）、12 m と 20 m の遠目と白黒の輪郭 |
| `--mode=props` | 主人公が物に触れるクリップを、実物の鐘・扉・梃子・仮の綱と並べて撮る。`--clips=rest,kneel,toll,door_2,door_4,lever,pickup,arts,rope,swap` で選ぶ |
| `--mode=boss` | 大きい相手を区域 A の光で撮る: 6 方向、両手の握り・頭・武器の先（光らせた画像も）、待機のコマ並び、主人公と民と並べた大きさ、浅瀬の霧で 10 m と 25 m。`--clips=views,close,idle,scale,mist` で選ぶ。`REPORT 左手と柄` に、左手と柄のへだたりが出る |
| `--mode=giant` | 通路に立つ大型の敵を撮る: 6 方向、握り・頭・背の拡大、光らせる前と後、待機のコマ並び、主人公・兵・ガルムとの並び、幅 4 m の通路の奥 12 m と 20 m（街の光・墓所の暗さ・白黒の輪郭・同じ所のガルム）。`--clips=views,close,glow,idle,cast,hall` で選ぶ。`REPORT 槌の先` は、立てた武器が待機の間に床の上を動いた幅（右手から先までの長さは鐘割りの値） |
| `--mode=layer` | 歩き・横歩き・後ろ歩き・走りに、盾の構え `guard_idle` を上半身だけ重ねて撮る（ゲームと同じ `AnimDriver`）。`--clips=strafe_l` で選ぶ |
| `--mode=moves` | 敵とボスの技を（撮る距離は背の高さで変わる）、`data/moves` の時刻と前進のとおりに撮る: 構えの見分け（`tells`。主人公の目線と白黒の輪郭）、技ごとの 8 つの瞬間（判定の形を赤い線で重ねる）、移動・崩れ・登場・撃破。`--clips=tells,oar_sweep` で選ぶ |
| `--mode=cast` | 主人公・兵・民・ガルムを 1 列に並べて、種類の見分けを撮る（前と後ろ、暗い所、12 m と 20 m、白黒の輪郭） |
| `--mode=lantern` | 光る持ち物の敵を、灯を入れて撮る: 強さ 3 段、頭巾の奥と握り、待機、真っ暗な所の 8・14・25・40 m（灯鐘も同じ距離で）、灯鐘との並び、主人公・兵・民との並びと輪郭。`far` は 14 m と 25 m で技の灯の動きを並べ、明るい所の重心と量を `REPORT 灯` に出す。`acts` は灯を入れた技と死亡。`--clips=lit,hood,wait,dark,cast,far,acts` で選ぶ。`--resolution 1920x1080` で動かす |
| `--mode=lancer` | 塩の槍兵を撮る: 2 通りの姿、目地を消した・点けた、握り・頭・穂・旗の拡大、待機、墓所の暗さの 8・14・25 m（番・近衛・塩の像の代わり・兵）、長槍を持つ主人公・兵・灯持ち・鐘割りとの並びと輪郭。`--clips=looks,lit,close,wait,dark,cast` で選ぶ。`--resolution 1920x1080` で動かす |
| `--mode=lancer_moves` | 槍兵の動きを、`data/moves` の時刻・前進・目地の強さのとおりに撮る: 構えの見分け（墓所の暗さの 8・14 m、明るい所、正面と斜め 40 度の輪郭）、技ごとの 8 つの瞬間（判定の形を赤い線で重ねる）、ほかのクリップ、暗い所の死亡。`--clips=tells,atk_thrust,dark` で選ぶ。`--resolution 1920x1080` で動かす |
| `--mode=izel` | 塩の聖女イゼルを撮る: 刃を出した・しまった姿、刃の 0・50・100% と両手の拡大、顔の布・冠・塩・引き裾の拡大、待機、民・兵・槍兵・主人公・ガルムとの並びと輪郭、聖堂の暗さの 8・14・25 m、ひざまずいた後ろ姿（登場の始まり）、歩きと走り。`--clips=looks,blades,close,wait,cast,dark,kneel,walk` で選ぶ。`kneel` と `walk` は `--trial` の glb（下の 7.8）を直接読む。`--resolution 1920x1080` で動かす |
| `--mode=npc` | 話せる 3 人を 1 回の起動で全部撮る: 巡礼の荷 4 段階、拡大、全クリップのコマ並び、眠る所、主人公と民との並び。`--character=eda`、`--clips=pack,close,cast,living,acts,hands,rest,loads` で選ぶ。`film` は続けて再生する（動画用。`--write-movie` と一緒に） |
| `--mode=duel` | 致命を主人公の実物と 2 体並べて撮る（animation.md 10 章）。`--distance=正面,背後` |
| `--mode=arms` | 主人公の武器を直剣と並べて撮る: 待機の並びと握り、溜めの見分け（後ろのカメラから。白黒の輪郭も）、致命と背後攻撃。`--character=risen_folk --arm=cleaver`（受ける相手と武器。`,` 区切りで続けて撮る）。`--clips=rack` で武器 4 つの並びと後ろ姿の輪郭、`pair`・`tells`・`crit` で場面を選ぶ |
| `--mode=herd` | 6 体を、始まりと速さ（±10%）をずらして並べる。歩き・待機・伏せ・起き上がり |
| `--clips=walk_f,death` | `sheet` で撮るクリップを選ぶ |
| `--weapons=none`、`--weapons=名前,名前` | 右手,左手に持たせる物（`assets/characters/weapons/`）。書かなければ、主人公は直剣と盾、ほかは素手 |
| `--look=salted` | `<ID>_clips.json` の `looks` にある姿。書かなければ最初の姿 |
| `--color=b --parts=Hood,Salt` | 色と部品を直接選ぶ。`--parts=none` で体だけ |
| `--out=<フォルダ>` | `docs/screenshots/<フォルダ>/` |

```powershell
$env:GODOT_BIN = 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe'
$skill = 'C:/Users/kento/.claude/skills/godot-game-dev'; $proj = 'D:/Document/repo/knell-of-velm'
& "$skill/scripts/godot.ps1" --path $proj --import *> "$proj/_tmp_import.log"
# そのキャラクターの最初の取り込みの後だけ: 画像を VRAM 圧縮にして、もう一度取り込む（しないと映像メモリを約 64 MB 使う）
python tools/blender/set_import.py assets/characters/player
& "$skill/scripts/godot.ps1" --path $proj --import *> "$proj/_tmp_import.log"
# 撮影は描画が要る。godot.ps1 は必ず --headless を付けるので、同じ排他ロックの godot_lock.py を使う
python "$skill/scripts/godot_lock.py" 600 $env:GODOT_BIN --path $proj --position -4000,-4000 --resolution 1280x720 res://tools/preview/character_preview.tscn '--' --character=player --mode=sheet --out=a0 *> "$proj/_tmp_sheet.log"
python "$skill/scripts/scan_godot_log.py" "$proj/_tmp_sheet.log"
```

動画は、`res://` の前に `--write-movie <出力>.avi --fixed-fps 30` を足し、`--mode=demo` にする。待機 → 走り → 斬り → 回避を、ゲームと同じ速さで体を進めながら続けて再生する（後ろからと横からの 2 回）。床の線は 0.5 m おきなので、足の滑りが分かる。

ログの `REPORT` 行に、骨の数、体の向き、クリップの長さ、三角形の数、走りの足の滑り（mm）が出る。主人公の `run_f` は、接地の中ほどで 3 mm 以下、着地の 1 コマを含めて 25 mm 以下（2026-12-24）。

細い縁がちらつくときは、`--clean`（描画の縮小なし + MSAA 4x）と `--no-shadow` を付けて撮り比べ、素材・描画の設定・影のどれが原因かを先に分ける。

## 7. 敵 1 体を足す手順

手本は潮起きの民（`risen_folk`）。形（1〜7）と動き（8〜10）は別の依頼に分ける。

1. **読む**: vision.md 6 章、combat.md の該当の行（身長・武器・技）、architecture.md 12.4 のクリップの一覧、この文書の 4・8・9 章。
2. **実行ファイル** `build_<ID>.py`: `build_risen_folk.py` を写し、名前を変える。これで焼き込み・書き出し・確認画像・引数が全部そろう。
   ```python
   build.run(build.Character("<ID>", <ID>_model, <ID>_clips.build, shots="<行 ID>",
       held=[("weapons/<武器>", "WeaponR")],          # 確認画像だけで持たせる。glb には入らない。素手なら書かない
       closeups=[(横の角度, 見下ろし, (x, y, z), 距離), ...]))
   ```
3. **構え** `<ID>_clips.py`: 形より先に、待機の構え `STANCE` を 1 つ決めて `idle` を返す。`--look` は、この待機の姿勢で形を撮る（基準姿勢では、猫背や長い腕の見え方が分からない）。猫背のときは `clips.lean(腰, 背骨, 値)` を通すと、手・肘・剣の向きを世界の値で書ける。長さは `times("<ID>")` から読む。
4. **形** `<ID>_model.py`: `build_parts()` が `(rig, parts)` を返す。
   - **体格**は `Rig(Build(...))`。身長 ÷ 1.80 倍から始める。`Build` は体を起こした長さなので、猫背の敵は高めに作る（民は起こして 1.74 m、構えで約 1.5 m）。
   - 胴は `TORSO` の表を書き換える（高さは `Build` の関節に合わせる）。手足は `body.sleeve`・`trousers`・`boot`・`hand` か、破れた服なら `body.ragged_tube`、素手なら `claw_hand` を呼ぶ。
   - 輪郭で種類が分かる部品を 1 つ以上、専用に作る（頭と背中が効く）。顔は布・面・塩で隠す。
   - **付け外しする部品**は、`parts` を辞書にする: `{"Body": [...], "Hood": [...], ...}`。先頭が体で、残りは glb の中で別のメッシュになる（骨と画像は共通）。揺れ骨は体と共用し、部品のために増やさない。
5. **素材と色**: `EXTRA`（このキャラクターだけの素材）、`MATERIALS`（使う名前）、`COLORS`（色違い）、`LOOKS`（姿の例 = 色と部品の組）。何人も使う素材だけ `kov/materials.py` の `LIBRARY` に足す。
6. **形を見る**: `--look --tag v1` を 3 回以上。直した点を書く。焼いた後（`--looks`）にしか見えない欠陥（裏の帯の影、照り）があるので、最後の 1 回は焼いて見る。
7. **Godot で見る**: 取り込み → `set_import.py` → 取り込み（6 章）→ `--mode=lineup` と `--mode=sheet`。暗い所で小さくしても、輪郭で主人公と前の敵から見分けられること。
8. **動き**: 先に癖 `MANNER` を決め、共通の動きを `shared`・`shared_hits` から作る（animation.md 9 章）。形が無いうちは `try_manner.py` で試せる。技は、素手なら民の `atk_claw`、武器なら `sword_light_1` を手本に書く。時刻は `times("<ID>")` から（`data/moves/<ID>.json` が無ければ `moves_fallback.json` に足す）。
   - 武器を持たない手は、`handR`・`blade`（親指の向き）と、`handL`・`shield`（手の甲の向き）を、手首の向きとして使う。
   - 両手武器は animation.md 11 章。
9. **数値とコマ並び**: `check_clips.py --character=<ID>` を animation.md 14 章の目安に入れ、`--reuse --no-glb --sheets <名> --fast` の画像を開いて直す。倒れる動きは `check_floor.py`、攻撃と致命は `check_actor.py`（animation.md 10 章）。検査どうしは同時に走らせてよい。`--wear <姿>` で、撮る姿を選ぶ（長い裾や大きな塩は、動きで突き抜けやすい。全部の姿で見る）。
10. **書き出し**: glb を作り、`check_glb.py <ID>` と 7 の撮影。ERROR 0 と、画像が Blender と同じ姿勢であることを確かめる。
11. **コミット**: スクリプト、`.glb`、取り込みが作った画像と `.import`、`<ID>_clips.json`。`kov/` を直したら、2 章の比べ方で主人公が変わっていないことも確かめる。

### 7.1 ゲームでの姿の選び方（色違いと部品）

`<ID>_clips.json` に `body`（体のメッシュ名）、`parts`（付け外しする部品）、`colors`（色の名前）、`looks`（例）が出る。色の素材は、体の中に隠した小さなメッシュ `Colors` の面が、`colors` と同じ順に 1 色ずつ持つ。選び終えたら `Colors` は消してよい。

```gdscript
func dress(model: Node, color_index: int, wear: PackedStringArray) -> void:
	var swatch := model.find_child("Colors", true, false) as MeshInstance3D
	var material: Material = swatch.mesh.surface_get_material(color_index)
	for part: String in ["Body", "Hood", "Creel", "Salt", "Shawl", "Skirt"]:
		var mesh := model.find_child(part, true, false) as MeshInstance3D
		if part != "Body" and not wear.has(part):
			mesh.queue_free()          # 使わない部品は、隠すより消すほうが軽い
			continue
		mesh.set_surface_override_material(0, material)
	swatch.queue_free()
```

`tools/preview/character_preview.gd` の `dress` が、動く実例（消さずに隠す版）。

### 7.2 大きい相手（鐘割り・ボス）を足すときに変わること

- **体格**: `Build` は、背を丸めた構えで身長の表の値になるよう、起こした高さを 5% ほど高く作る（ガルムは起こして 2.65 m、構えで笠の頂が 2.5 m）。
- **大きく見せるのは比率**: 頭とかぶり物は小さく、手と肩は大きく。蓑や外套で腕と脚を全部隠すと、大きくしても小人に見える（ガルムの 2 回目の見直しで起きた）。胸・前腕・膝から下は見せる。
- **靴**は寸法が決まっている部品なので、小さい体格で作って倍率を掛ける（`garum_model.py` の `limbs` の `mini`）。手は `Build.hand` に合わせて大きくなる。
- **布の当たり**: `rig.girth` に、体の太さの倍率を入れる（ガルムは 1.55）。入れないと、裾が太い脚と腹に入る。
- **背負う重い物**は `rig.add_rider(名前, 親, 根元, 先, lag=秒, most=度)`。どのクリップでも、体の向きに自動で少し遅れて付いてくる。揺れ骨のように垂れない。
- **長い武器は体の glb に入れてよい**: `parts` を `{"Body": …, "Oar": …}` にし、骨 `WeaponR` の重みを付ける（先に `rig["WeaponR"].deform = True`）。画像が 1 組で済む。形は武器の決まり（原点 = 握り、+Z = 刃先）で書き、`held_oar` のように骨へ移す。
- **光らせる所**: model に `GLOW = {"新しい素材の名前": [素材名, …]}` を書くと、glb の中で別の面になる（画像は共用）。名前は `<ID>_clips.json` の `glow`。ゲームでは、その面の素材を写して `emission` を動かす。`albedo_color` も 0.25 まで落とすと、赤橙が白っぽくならない（`boss_stage.gd` の `_glow`）。
- 鐘のような背負い物と、床に立てる武器は 7.6。
- **確認画像**: `Character` に `views`（全身の並び）と `size`（コマ並びの縮尺）を書く。
- 焼き込みは 2048 で約 70 秒。形は `--look`（約 45 秒）で決め、焼くのは最後にする。

### 7.3 武器と盾を持つ敵

- **武器は体の glb に入れる。** 形は武器の決まり（原点 = 握り、+Z = 刃先・盾の上、−Y = 切る側・盾の表）で書き、`risen_soldier_model.py` の `held(rig, "WeaponR", 部品)` で手の骨へ移す。
- model に `FUSE = ["Helm", "Sword", "Shield"]` と書くと、影を焼く間だけ離れ、焼いた後は体と 1 つのメッシュになる（描画の回数が増えない）。`LOOKS` には書かない。
- **背の高い盾**は `Manner(upright=(0, .12, 1))`。前腕が傾いても腕が垂れても、盾が縦のまま立つ。書かないと前腕に合わせて傾く。値は胸の座標なので、前傾した分だけ 2 つ目を足す（前傾 17 度なら `.38`）。
- `upright` を使うとき、盾の表の向きは `shield` でなく**前腕の向き**で決まる。正面へ向けるには、肘を外へ張り、手を体の真ん中まで回す（`handL` の x を −.07〜.03）。盾の形は、握りより外側へずらしておく（`SHIELD["shift"]`）。
- 動きは animation.md 9.1。model に `HELD`（剣先と盾の四隅）と `BOARD`（盾の板の広がり）を書くと、`check_clips.py` が床への刺さりと、板を貫く物を見る。
- 小さな板は `chip`（12 三角形）、角の見える物だけ `box`（64 三角形）。手は `body.hand(…, detail=0)`（約 440 三角形）。

### 7.4 戦わない人（座る人・子ども・荷を背負う人）

**暮らしている人に見せる決まり**

- 敵は「失った物」で見せ、暮らす人は「**手入れした跡**」で見せる: 継ぎ当て、縫い上げ、直した鐘の白い継ぎ目、糸を足せる籠。壊れた物をそのまま持たせない。
- 顔は見せないので、人だと分かる物を 1 つだけ出す: エダは白い三つ編みと手、トルクは面の下のひげ、巡礼は頭巾からこぼれる黒い髪。
- 生きている 2 人は、布が乾いて（`rough` .95 以上、`salt` なし）わずかに黄みの灰、肌が見える。死者と同じ「濡れ・塩・青緑」の素材を混ぜない。
- 頭の布に細い切れ込みを開けると兜に見え、そこへ前髪の房を並べると歯に見えた（巡礼の 1・2 回目）。目の所は、深い頭巾の影だけにする。

**座る人**（手本 `eda_model.py`）

1. 構え `STANCE` と、世界の値で書いた手 `HANDS` を **model に書く**（形が姿勢から決まるため。clips はそれを読む）。
2. `G = stand(rig, STANCE, HANDS)` で骨の置き方を出し、裾・肩掛け・膝に載る物を **座った形のまま** 書く（`Rings`。前・横・後ろの高さを別に決められる）。
3. `unpose(rig, G, 部品, near(rig, G, {骨: 太さ}))` で、重みを付けて基準姿勢へ戻す。待機の姿勢では、作った形が誤差なしで出る。
4. model に `BAKE_POSE = lambda rig: stand(rig, STANCE, HANDS)` を書く。書かないと、重なり合った基準姿勢で影が焼かれて裾に三角のむらが出るうえ、Godot で法線の向きが狂い、布の一部が違う色に見える（Blender の画像には出ない）。
5. この裾は、大きく姿勢を変える（立ち上がる）と破綻する。立つ動きが要るときは、別に裾を作る。
- 腰掛け・籠・金床など床に置く物は、骨 `Root` に付ける（先に `rig["Root"].deform = True`）。
- 両手のあいだに張る物は、片手に付ける。両手に分けると、手首の回転で先が跳ね上がる（網の 1 回目）。渡る糸は点 2 つの管にし、端の 1 つずつを `WeaponR` と `LeftHand` に付けると、手が離れてもまっすぐ伸びる（途中に点を置くと、手首の回転でふくらむ）。

**子どもの体格**

- 縮めるだけでは小さい大人になる。頭は大人の約 .83 倍（身長は .78 倍）、肩幅は .67 倍、手足は .70 倍にし、服を大きくする。
- 形ができた後、待機の姿勢での高さを測り、`rig.scale(倍率, 部品の並び)` で決まりの身長に合わせる。clips の側の `Rig(BUILD)` にも同じ倍率を掛ける。
- 体の線が出ない厚い外套を、縄 1 本で締める。腕・脚・手の肌は出さない。

**外せる荷**: 段階ごとに `parts` の 1 つにし、`LOOKS` に組を書く。背負う骨は `add_rider("Pack", …)` 1 本。最後に残る荷に、背負子と肩の紐を入れる（体に入れると、荷がないのに紐だけ残る）。

**振り下ろしの確認**: 前掛けの重みは、腰から下を左右 2 列の揺れ骨（`lap=1`）にし、胸は背骨の骨。`tolk_clips.py` の `work` で、槌が金床に着く瞬間を見る。

### 7.5 光る持ち物を持つ敵（手本 `lantern_bearer_model.py`）

- **光る所は `GLOW` で別の面にする。** glb の中では消えた姿で、ゲームが面の素材を写して `emission` を入れる（動く実例は `lantern_stage.gd` の `light_up`）。`emission_texture` に色の画像、`emission_operator` を MULTIPLY にすると、骨の際の煤と革のしみが光にも残る。色の画像は、炎に近い所を明るく、縁を暗く描いておく（`lamp_skin`）。
- **強くしすぎると、赤い灯が白桃色に飛ぶ**（AgX の性質）。赤みは強さでなく色で出す。強さの差は、面・光源・暈の 3 つを一緒に動かして見せる。
- **遠くで灯だけを見せるには、光る面と暈の素材を `disable_fog = true` にする。** そのままだと、25 m で灯が霧に沈み、床の照り返しのほうが目立った。
- **灯のすぐ横の「真っ暗な顔」は `VOID` で作る。** 黒い布は 4% の反射で茶色く浮き、黒い金属は斜めから青く光り、なめらかにすると革のように照った。`VOID = {"hood_void": [素材名]}` で、光の計算をしない黒の面（glb の unlit）になる。ゲームのコードは要らない。
- **手に提げて揺れる物**は、骨 1 本の揺れ骨にする。基準姿勢では真下に吊るした形で作り（手の向きに合わせない）、`stiff = grav ÷ (2.2 × 長さ)` にすると、手がどう傾いても真下に垂れる。鎖と本体で 2 本に分けたら、いつも斜めに吊られた。
- **上げた腕に肩掛けがかかる敵**: 上腕の重みを急に増やすと、肩の後ろで布が折れ込む。広い幅（中心から 9〜36 cm）で増やし、間に鎖骨の骨を入れる（`drape`）。袖の肩側は細くする。
- **粗い布の上の帯や塩**は、`Loft` の式でなく実際のメッシュから位置と重みを取る（`on_cowl`）。式から取ると、襞の粗い所や腕を上げた所で布に沈む。
- **肩掛けの下**: 腕を頭の上へ上げると肩掛けがめくれ、衣の上の口が黒い穴に見える。首の付け根まで、布のふた（`gown` の `yoke`）でふさぐ。
- 裏地が見える布は、`thick(inner="full")` でなく `lining` で 2 cm 離す。7 mm だと、斜めの升で裏が表へ出て黒い菱形になる。

### 7.6 背負う物と、床に立てた武器（手本 `bell_breaker_model.py`）

- **背負う物は、正面から見える高さまで上げる。** 背に付けただけの鐘は、正面の 12 m では「とがった帽子」に見えた。口の直径 1.13 m・高さ 1.09 m まで大きくし、肩より上に鐘の肩から頭までが出る高さにして、鐘と読めた。前傾 31 度の分、基準姿勢では後ろへ 4 度傾けておく。
- **光る合図は、相手の正面から見えるか**を先に見る。背の割れ目だけでは、向かい合った主人公に見えない。割れ目の 1 本を頭の上から前へ回した。
- **割れ目**: 面の格子を、割れ目の左右の縁（高さごとの角度と幅）に合わせて切り、4 cm 奥に別の面（`bb_core`）と両側の壁を置く。枝の細い割れ目は、面から 9 mm 浮かせた帯でよい（4 mm だと、面の凹凸に沈んで消えた）。頂の近くでは帯を細くする（広いままだと黒い板に見える）。
- **中が見える筒**（鐘の口・割れ目）は、奥を暗い面でふさぐ。背中の布が中に見えた。
- **石の粉**: `dusty`（モデルの中の関数）が、どの素材にも、上を向いた所とまだらな所へ粉を足す。全部に同じ量をかけると全身が 1 色になった。肩 .70・前掛け .34・裾 .15 のように、上ほど濃くする。
- **肩当ての重み**: 腕を前へ上げる構えでは、後ろ半分が羽のように跳ねる。後ろ側だけ、上腕の重みを半分に下げる（`drape`）。
- **槌の頭を下にして立てる武器**: 親指が刃先を向く握りなので、柄を体の近くに立てると手首が 170 度ひねれる。体の中心から前へ 0.8 m 以上離し、両腕を前へ出して体を預ける形にすると、曲げ 53 度・ひねり 81 度に収まった。`turnR`（柄のまわりに手を回す角度）も使う。片方の手は石突きの上に手のひらを置く（`poleL` の割合 0、`shield` を上へ、`openL` .36）。
- **立てた武器を動かさない**: 右手は `act` の `reach` で世界の位置に留め、`blade` は胸のねじれを引いて書く（`idle` の `fixed`）。glb の中では 0.01 mm。Godot の取り込みが動きを間引くので、ゲームでは槌の先が最大 18 mm 揺れる。

### 7.7 関節だけが光る体と、長い槍（手本 `salt_lancer_model.py`）

- **殻と芯を、同じ式から 2 重に作る。** 手足は `limb_grid` に、付け根から先までの割合 `t` を渡して輪切りにする。`shell`（塩の殻。端を頂点ごとにずらして割る）を関節の手前で切り、関節の前後だけ `seam`（5〜7 mm 内側の芯。素材 `lnc_seam`）を置く。芯は関節の重みで曲がるので、肘と膝を深く曲げても切れない。
- 断面を 7 角にすると、隣の面との角が 48 度を超えて稜が立ち、面を足さずに結晶に見える。
- **目地の幅**は、遠くで 1 画素になる 4 cm 前後（25 m で 1 画素 = 約 3 cm）。1 周ぐるりと見せ、板金で正面をふさがない。
- **芯の色の画像は暗く描く。** 光はこの色に掛けるので、縁と筋が残る。初めは明るい青で描き、消した姿でも光って見えた。
- 殻だけだと、腹と腿の白が素肌に見える。胴の鉄を腰の際まで下ろし、腿の前と外に板を足して直した。
- **育った結晶**は、長さと太さをそろえると羽根に見える。長い 1 本・中くらい 2〜3 本・短く太い塊を混ぜ、向きを 0.12〜0.18 ほど散らす。
- **両手の槍の構え**: 右手が石突きの側、左手が穂の側なので、`Manner(pole=.60)` は正の値。正面・横・後ろのどこから見ても線に見えるよう、右の腰から左の頭上・前へ、3 方向とも傾ける（`blade=(.52, -.40, .76)`）。
- **武器から垂れる布は揺れ骨 1 本**で、`stiff = grav ÷ (2.2 × 長さ)`。2 本に分けると、途中の節が行き過ぎて柄に沿って流れた（7.5 の提灯と同じ）。

### 7.8 床を引く長い布と、手から伸びる刃（手本 `izel_model.py`）

**引き裾**

- 1 枚の布を 3 列 × 4 本の骨で動かす。節は「肩・腰の下・膝の下・床に着く所・先」。床に寝る節は、基準姿勢で床から 2.2 cm に置き、布の点は骨より下へ出さない。
- `add_chain` に付ける値: `floor=1` 床に寝ている節は、上体が傾いても床を目指す（付けないと、息をするたびに先が 8 cm 浮いた）。書き出しでも床の下へ行かない。`behind=1` と一緒なら、体が沈んだ分の余りが後ろの床へ伸びる（ひざまずくと円く広がる）。`pair="名前"` 同じ名前の隣どうしの列は、離れすぎず近づきすぎない。`fold` は、床で折れる分だけ大きく（84）。
- **長い祭服の前の 2 列に `drape` を付けない。** 膝の先で折る計算が脚の当たりと取り合い、裾が腰の高さまで跳ねた（傾き 84 度、35 m/s）。外すと、歩き 39 度・走り 55 度で左右がそろう。前の列は脚の真ん前（24 度）に置く。外へ離すと、踏み出した脚が裾の間から出る。
- 裾と床の高さは、骨でなく実際の点で見る。骨の先が床の上でも、列の間の布が 4 cm 沈んでいた。裾を床から 5 cm 上げ、先の節を低く置いて直した。
- 上に重なる布（頭の後ろの布と肩掛け）は、下の布と**同じ重み**にする。違うと、腕を動かしたとき下の布が抜けて出る。

**手から伸びる刃**

- 刃は別の部品 `Blades`。専用の骨 `BladeR`・`BladeL`（`WeaponR`・`WeaponL` の子。`kov/pose.py` が武器と同じ向きで動かす）だけに付ける。出ている割合は**骨の拡大率**で、ゲームのコードが決める。クリップには入らない（glb の拡大率のトラックは、Godot の取り込みで消える）。
- 手順は `tools/preview/izel_stage.gd` の `grow(body, 割合)`。太さが先に出て、長さが後から伸びる。0 では部品ごと隠す。
- **判定は `WeaponR`・`WeaponL` に付ける。** `Blade*` に付けると、刃と一緒に縮む。
- 左手も武器を握る相手は `make_rig()` で `WeaponL` の +Y を柄の向きへ直し、clips の `Manner` も同じ `make_rig()` を使う。左の刃の向きは `upright`（構え。胸の座標）と、`act` の `gripL` で書く。

**白い衣を安く見せない**

- 白は、襞の影・縁の線・布と塩の質の差で見せる。縁取りの線を太く濃くすると、運動着に見えた。
- 結晶をだんだん細くすると羽根飾りに見える。角柱のまま伸ばし、先だけを斜めに切る。
- 環境光しか無い部屋（区域 C）では、焼いた遮蔽がそのまま明るさに掛かる。襞の多いこの人物は遮蔽の平均が 0.52 で、平らな塩の像より暗く写った。素材の関数の中で `g.lift = .55` と書くと、ゲームへ渡す遮蔽に下限が付く（平均 0.77）。色の画像の影は残るので、形は消えない。

**下見の動きを Godot で見る**: 本番の glb に入れたくない動きは、`--trial --reuse --out tools/blender/_tmp/<ID>_trial` で別の glb にする（先に `_tmp/<ID>.blend` と `_tmp/bake/<ID>` を、そのフォルダの `work/` へ写す）。撮影の場面は `GLTFDocument` で直接読むので、取り込みは要らない。

## 8. 見た目の合格基準

すべて Godot の画像（6 章）で見る。

1. 三人称の距離（約 4 m）の後ろ姿で、誰か・何の敵かが輪郭だけで分かる。
2. 部品のめり込みが、4 m の距離で目に付かない。待機・走りでは拡大でも見えない。
3. 板金の縁に厚みと光の筋があり、布に襞がある。平らな一色の面が、手のひらより大きく残らない。
4. 顔・体の中身が見えない。
5. 武器を握った手で、指が柄を巻き、手首が裏返っていない。
6. 走りで足が床の線に対して滑らない。待機と走りのつなぎ目が飛ばない。
7. 攻撃の画像 12 コマから、予備動作・打撃・余韻を指させる。
8. 外套・腰布の裾が、直立のとき付け根より上へ行かず、体の前へ回らず、クリップの終わりに垂れている。
9. 色が vision.md 6 章の範囲（藍・青緑・くすんだ真鍮・塩の白）にある。

## 9. つまずいた点

| 起きたこと | 原因 | 対策 |
|---|---|---|
| 手が裏返る（ひねり 160 度） | 剣の向きが前腕の向きをまたぐと、手の甲の向きが反転する | 剣先を前腕の線より親指側（待機なら上）に保つ。`--wrist` で見る |
| 外套が頭の上へ跳ね、前へ回る | 体の速い前進を布がそのまま受けた | animation.md 13 章の上限を共通部品へ入れた |
| 走りの足が滑る | 着地・離地の瞬間だけ、補間で速さが変わった | 接地の前後 0.012 秒にも同じ速さのキーを置いた |
| ルートに `textures/` ができる | Godot が `_tmp*.blend` を取り込んだ | 中間生成物は `tools/blender/_tmp/` だけ |
| 武器の画像の名前が `keeper_sword_keeper_sword_color` になる | glb の中の画像名は、焼いた画像のファイル名になる | `color`・`orm`・`normal` の名前で保存する |
| glb を作り直した後、Godot が古い画像を探して ERROR | 画像の名前が変わったのに、古い取り込み結果が残った | そのフォルダの取り込み済み画像と `.import` を消して `--import`（その後 `set_import.py`） |
| Blender が glb の読み込みで落ちる（`Iridescence Factor`） | 遮蔽用の自作グループが、読み込み側の決まった名前と重なる | 読み込みの前にグループの名前を変える（`hold_weapons`） |
| クリップの長さが 1/30 秒で割り切れない（0.95・1.05・0.72 秒など） | Blender は整数のコマにしか書き出せない | 解決済み。キーを等間隔に刻み、`export.retime` が `.glb` の時刻を JSON の長さに合わせる |
| 剣や盾の帯の縁が、遠目でギザギザに見える | 幅 1 px 未満の明るい縁を、縮小した内部解像度（0.77 倍）で描いている。UV の詰め方や影ではなかった | 素材では、縁を細かくしすぎない。ゲーム側は MSAA 2x か時間方向のアンチエイリアスを検討する |
| 横向きの細かい傷がちらつく | 刀身を横切る細かい凹凸 | 傷は長い方向へ流す（`metal` の `scratch`）|
| 待機の背中で、外套の紋の横に黒い点が出る | 腰の重ね帯のいちばん下の板が、背中側でも外へ開いていて、角が外套を突き抜けた | 背中側（95〜130 度から後ろ）で開きを抑えた。外套の下の部品は、背中側を体に寄せる |
| 焼いた後、布の表に四角い影が出る | 縁の裏の帯（`thick` の strip）が、曲がった布の表へ突き抜けた。升が大きいと帯も広い | 升の大きい布は `strip=.3` |
| 腰の後ろに、色の違う四角が出る | 上着の筒の下端が、上に重ねた裾を突き抜けた | 隠れる端は内側へ絞る（民の `torso`） |
| 部品を外すと、体に濃い影が残る | 部品を付けたまま遮蔽を焼いた | `kov/build.py` が、部品を 4 m ずつ離して焼き、後で戻す |
| 胸元に真っ黒な三角が出る | 基準姿勢では、顔の布が胸の前に垂れていて、その影を焼いた | 頭まわりを別のメッシュ（`parts` の辞書）にする。焼く間だけ離れる |
| 撮影した画像で、体が画面の端へずれる | カメラの位置の補間の途中が写った | `look` が `reset_physics_interpolation()` を呼ぶ |
| 確認画像が明るすぎる | 1 回の実行で `render.stage()` を 2 度呼び、灯りが重なった | `stage` が前の灯りを片付ける |
| 腕が胸に付いて回り、前へ折れると手が後ろへ跳ぶ | 手の位置を胸の座標で書いた | 敵の腕は `act` の「水平の胸の座標」で書く |
| 膝をついた脚が床へ 5〜9 cm 入る | 腰の高さだけでは、膝の高さが決まらない | `act` が膝を外へ逃がす |
| 起き上がりで、裾が板のように横へ突き出す | 腿が腹まで上がると「腿の前」が後ろを向き、裾を後ろへ押した | 前の腰布に `lap=1` |
| 布を押し戻すと、裾が水平まで跳ね上がる | 押した量が、次の計算で速度になる | 押した分だけ前の位置（`prev`）も動かす |

| 焼いた後、布の表に小さな黒い四角が点々と出る | `thick(inner="full")` の裏地と表が近く、影を焼く光線が当たった | 見えない裏地は省く（`inner` を書かない） |
| 垂れ布の先の結び目（点 2 つの `tube`）が消える | 管が真上を向き、断面の向きが決まらない | `up=FRONT` を渡す |

## 10. キャラクターごとの記録

主人公・民・ガルム・兵・話せる 3 人・灯持ち・鐘割り・塩の槍兵・イゼルの、物語・大きさ・量・動きの要点と、次の担当への申し送りは [characters-notes.md](characters-notes.md)。
