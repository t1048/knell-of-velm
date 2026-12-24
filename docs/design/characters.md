# キャラクター制作の工程

主人公・敵・ボス・NPC の `.glb` を、Blender 5.3 の Python スクリプトだけで作る手順。骨の名前・クリップ名・長さの約束は [architecture.md](architecture.md) 12 章、技の時刻は [combat.md](combat.md) が正で、この文書は「どう作るか」のうち形・骨格・確認・敵を足す手順を書く。動きは [animation.md](animation.md)。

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
| `eda_model.py`・`tolk_model.py`・`pilgrim_model.py`、`<ID>_clips.py`、`build_<ID>.py` | 話せる 3 人の形・確認用の待機・実行 | **戦わない人・座る人・子どもの手本**（7.4） |
| `kov/posed.py` | 座るなど、いつも同じ姿勢の人の布を、その姿勢のまま形にする（`stand`・`Rings`・`near`・`unpose`）。菱形の網 `lattice` | そのまま（7.4） |
| `kov/polearm.py` | 長い武器の太刀筋を世界の方位と仰角で書く `strike`。手首の逃がし・面の向き・止まる間 | そのまま（animation.md 12 章） |
| `player_attacks.py` | 主人公の直剣の 2 段目以降・強・走り・回避後と、盾の動き | 技を書くときの手本 |
| `player_reactions.py` | 主人公の被弾 4・致命 2・回復 | 倒れ・死亡・致命を書くときの手本 |
| `player_rites.py` | 主人公の道具と演出 9（鐘を打つ・休息・立つ・押す・拾う・持ち替え・鐘技 2・大鐘） | 手を物に合わせる動きの手本（animation.md 8 章） |
| `weapons_model.py`、`build_weapons.py` | 武器と盾、回復で手に持つ小瓶（`clear_vial`。主人公のフォルダへ出る） | 関数を足す |
| `set_import.py` | Godot が glb から取り出した画像を VRAM 圧縮の設定にする | フォルダを渡す |
| `check_clips.py` | 動きの数値確認（Blender を起動しない。約 4 秒） | `--character=<ID>` |
| `check_glb.py` | 書き出した glb の確認（長さ・ループ・速さ・足の滑り） | `<ID>` を渡す |
| `compare_glb.py` | 2 つの glb の三角形・頂点・骨・クリップの差 | 共通部品（`kov/`）を直した後、前からあるキャラクターで使う |
| `check_moves.py` | 攻撃の届く距離・刃の高さ・連撃のつなぎ目の確認（Blender を起動しない。数秒） | 名前の接頭辞と武器の長さを変える |
| `check_floor.py` | 倒れる動きが床へめり込む深さを、実際のメッシュで測る | `--character=<ID>` |
| `check_props.py` | 主人公の手・柄頭・盾と、実物の鐘・扉・梃子・綱とのへだたり（mm） | 主人公だけ。組は中の `CASES` に足す |
| `check_actor.py` | 敵の攻撃が届く距離（`reach`）と、致命で主人公の刃が体のどこを通るか（`crit`） | `--character=<ID>`。`reach` は素手の技だけ |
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
| `--mode=layer` | 歩き・横歩き・後ろ歩き・走りに、盾の構え `guard_idle` を上半身だけ重ねて撮る（ゲームと同じ `AnimDriver`）。`--clips=strafe_l` で選ぶ |
| `--mode=moves` | 敵とボスの技を（撮る距離は背の高さで変わる）、`data/moves` の時刻と前進のとおりに撮る: 構えの見分け（`tells`。主人公の目線と白黒の輪郭）、技ごとの 8 つの瞬間（判定の形を赤い線で重ねる）、移動・崩れ・登場・撃破。`--clips=tells,oar_sweep` で選ぶ |
| `--mode=cast` | 主人公・兵・民・ガルムを 1 列に並べて、種類の見分けを撮る（前と後ろ、暗い所、12 m と 20 m、白黒の輪郭） |
| `--mode=npc` | 話せる 3 人を 1 回の起動で全部撮る: 巡礼の荷 4 段階、手もとと顔の拡大、待機のコマ並び、主人公と民との並び（明るい所・暗い所・灯鐘のそば・遠目の輪郭）。`--character=eda`、`--clips=pack,close,idle,cast,living` で選ぶ |
| `--mode=duel` | 致命を主人公の実物と 2 体並べて撮る（animation.md 10 章）。`--distance=正面,背後` |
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

**振り下ろしの確認**: 前掛けの重みは、腰から下を左右 2 列の揺れ骨（`lap=1`）にし、胸は背骨の骨。`tolk_clips.py` の `swing`（下見だけで、glb に入らない）で、槌が金床に着く瞬間を見る。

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

## 10. 主人公の記録（A0）

- 形: 鐘形の兜（上の輪・いぼ・帯・閉じた面頬）、胸の割れた小鐘、真鍮の胸当て・肩当て・籠手・すね当て、黒い鉄の腰板、藍の袖と腰布、青緑の外套と肩の重ね布（背に割れた鐘と波の紋、裾に潮の白い線）。
- 盾は鐘の輪郭、直剣は鍔と柄頭が鐘。物語の中心を、遠目でも分かる形で繰り返す。
- 動き: 移動 9（`idle`・`walk_f`・`run_f`・`run_b`・`run_l`・`run_r`・`sprint`・`fall`・`land`）、回避 5（`dodge_f`・`dodge_b`・`dodge_l`・`dodge_r`・`backstep`）、直剣 6（`sword_light_1`〜`3`・`sword_heavy`・`sword_run`・`sword_dodge`）、防御 4（`guard_idle`・`guard_hit`・`guard_break`・`parry`）、被弾 4（`hit_light`・`hit_heavy`・`knockdown`・`death`）、致命 2（`crit_front`・`crit_back`）、回復 1（`drink`）、道具と演出 9（CHR-6: `strike_bell`・`kneel_loop`・`kneel_up`・`push`・`pickup`・`weapon_swap`・`art_shockwave`・`art_clear`・`ring_great_bell`）。計 40。残りは大鉈・長槍・王の剣の 11。

## 11. 潮起きの民の記録（CHR-4・CHR-5）

- 物語: 潮に沈んでいた町の人。弔い布で顔を包まれ、息を吸ったまま布が口に張り付いている。恐ろしさは長い腕と爪、哀れさは猫背・かしげた首・片方だけの靴で見せる。
- 体 `Body`（全員）: 弔い布の頭と前へ垂れる布の端、破れた上着と裾、胴着、腰の縄、左は肘まで・右は手首までの袖、骨ばった手と爪、左は長靴・右は巻き布、左肩の塩の殻と貝、海藻。
- 部品: `Hood` 頭巾と短い掛け布、`Creel` 魚籠と紐、`Salt` 左肩から背・こめかみの大きな結晶、`Shawl` 頭からかぶる肩掛け、`Skirt` 長い裾。どの組み合わせも付けられる。`Hood` と `Shawl` は同時に付けない。
- 姿の例: `fisher`（Hood + Creel）、`salted`（Salt）、`towns`（Shawl + Skirt）。色は `a` 藍鼠（暗い）、`b` 海藻の緑（中間）、`c` 灰白（明るい）。色と部品は自由に混ぜられるので、3 色 × 3 姿で 9 通り。
- 揺れ骨 12: `Veil_`（顎の布）、`SkirtFL_`・`SkirtFR_`・`SkirtBL_`・`SkirtBR_`（裾。長い裾も同じ骨）、`RagR_`（右の袖口の切れ端）。各 2 本。骨は全部で 53 本。
- 動き 13（CHR-5）: 共通 8（`idle`・`walk_f`・`run_f`・`hit_light`・`stagger`・`crit_victim_front`・`crit_victim_back`・`death`）、専用 5（`dormant`・`wake`・`atk_claw`・`atk_lunge`・`atk_flail`）。
  - 見せ方: 右足を引きずって歩き、走ると右手だけが前へ伸びる。死ぬときは一瞬吊られたように伸びてから真下へ落ち、1.3 秒より後は体が動かない（塩になる効果を重ねられる）。`wake` は頭を垂れたまま腰から先に持ち上がり、最後に頭が起きる。
  - `atk_flail` の 2 撃目は、0.93〜1.02 秒に両腕が頭の上で止まる。ここが受け流しの合図。
  - `dormant` の最初と `wake` の最初は同じ姿勢。`crit_victim_*` の最後も近いので、短いつなぎで `wake` へ移れる。
  - `Skirt` の前は膝の少し下まであるので、かがむ動きを直したら `--wear towns` でも見る。

## 12. 渡し守ガルムの記録（CHR-9）

- 物語: 死者を岸へ運んだ渡し守。舟がないので、折れた舳先を背負って立っている。重さで背が丸い。左手は、今も舟賃を求めて前へ出かかる。
- 頭 `Cowl`: 小さな笠、水袋のような革の頭巾と、顔の前へ垂れる濡れた布（目も口も無い）。
- 体 `Body`: 藁と海藻の蓑（左が短い）、青緑の外套と革の前掛け、胸で交わる縄、膝までの長靴。左の前腕は素肌（差し出す腕）、右は帆布と縄を巻いてある（櫂を支える腕）。腰に、穴の開いた銭の紐、口の開いた空の財布、綱の束。
- 舳先（骨 `Prow`）: 船底を後ろへ向け、先が左肩の上から頭の前へ反る。右の腰の後ろへ、竜骨と折れた板の計 3 枚が突き出す。貝・塩・乾いた網・切れたもやい綱。
- 大櫂 `Oar`: 全長 4.5 m。右の握りから先まで 3.2 m、石突きまで 1.3 m。舟べりに当たってすり減った所、櫂受けの革、割れを止める鉄の帯とかすがい、角がすり減った水かき。**面（平らな側）が `WeaponR` の +Z** を向く。水を押す道具なので、横薙ぎは面で打つ。水かきの木の面だけが素材 `oar_glow`。
- 輪郭: 左上へ舳先、右上へ大櫂の X 字。霧の中の 25 m でも、この 2 本で分かる。
- 揺れ骨 23: 外套の裾 6 列（`SkirtFL_`・`SkirtL_`・`SkirtBL_`・`SkirtBR_`・`SkirtR_`・`SkirtFR_`）、`Veil_`、`Fare_`（銭）、`Tail_`（櫂の綱）、`Rag_`（左の袖口）が各 2 本、`Moor_`（舳先の綱）3 本。骨は全部で 65 本。
- 量: 三角形 28,834（体 22,108、頭 2,922、大櫂 3,804）、面 4、画像 2048 が 3 枚。
- 動き 16（CHR-10）。時刻と前進は `data/moves/garum.json`、技の表は combat.md 14 章。
  - 共通 7: `idle` 5.6 秒（重い息 2 回と、手を出しかけてやめる仕草。`offer` 2.45〜3.05 秒）、`walk_f`・`strafe_l`・`strafe_r`（櫂は斜めに構えたまま）、`run_f`（櫂を右後ろへ引きずる）、`stagger`、`crit_victim_front`。
  - 登場 `intro` 5.0: 背を向けて櫂を帆柱のように立てる → 1.40 水かきが水を打つ → 2.55 振り向く → 3.36〜4.00 左の手のひらを出す → 4.62 両手で持ち直す。
  - 撃破 `death` 3.4: 0.40 石突きを突いて止まる → 1.0〜1.90 櫂を寝かせ、2.16 まで前へ押す（舟を着ける手つき）→ 2.62 座り込む。右手は櫂に、左の手のひらは膝の上で空を向く → 3.2 頭が垂れて止まる。体は消さない（水に崩れる見た目は効果の担当）。
  - 技 7: 構えの輪郭は combat.md 14 章の表。突進だけは体（舳先）で当たる。
- 足の滑り（`check_glb.py`。接地の中ほど／全体 mm、左右の大きいほう）: `walk_f` 0.2／2、`run_f` 3.7／14、`strafe_l` 0.4／3、`strafe_r` 0.3／2。
- 致命（`check_actor.py crit --distance=1.6`）: 刃は 0.55〜1.16 秒に背骨から 0.02〜0.03 m、高さ 1.12〜1.13 m を通り、刃先は背骨の 0.06〜0.13 m 先で止まる。左手は 0.85〜1.20 秒に刃から 0.09 m。
- 床へのめり込み（`check_floor.py`）: 体は 9 mm 以下。撃破の最後に、前の裾だけ 67 mm 沈む（水の中）。
- `events` の名前のうち、`sfx`・`foot` のほかはガルムのコード（BOS-2）が読む: `glow`（`on`・`off`。水かきの面 `oar_glow` を赤橙に）、`strike`（`blade` = 水かきが水を打つ、`dip` = 沈める。水しぶきと輪）、`brace`（石突きを突く）、`offer`（`open`・`close`。舟賃の手）、`turn`・`grip`・`lay`・`sit`（演出の合図）。BOS-2 が使うのは `strike`・`brace`・`foot`・`sit`（水しぶきと輪）と `grip`（体力が半分になった時の声）。光は `events` でなく `guardable` から決まる。体力が半分になった時は `intro` の 3.30 秒から先を使う。

次に大きい相手を作る人へ:

- 石突きが床に当たるのは、櫂を立てたときだけ。右手の高さを石突きまでの長さ × 0.985 にする。
- 柄を立てて片手で持つときは、手を体から前へ 0.5〜0.6 m 離し、肘を後ろへ下げる。近いと前腕が柄と平行になり、柄が 24 度傾いた（登場の最初の版）。
- 腰の横にある手は、振り向く動きで裾を引っかける。手を外へ離す。
- 前進の距離は、足の計算だけでなく「当たる間合い」に効く。先に `reach` を見てから決める。

## 13. 潮起きの兵の記録（CHR-7）

- 物語: 持ち場で溺れた水門の番兵。盾を下ろさずに立ち続けたので、盾の側（左半身）にだけ塩と貝が重く育った。盾の陰だった胸の前だけは、錆も貝もない。腰の後ろの鍵は、もう回す門がない。
- 形の決まりは**四角と横線**: 平たく広い鍔、胴を巻く横板 4 枚、四角い肩板、四角く先を落とした片刃の剣、角の立った塩の升目（民の塩は尖った結晶）。
- 顔は、鍔の下から垂れる濡れた布と、それを押さえる横の帯 1 本。
- 盾: 潮門の板 5 枚。幅 0.59 m・高さ 1.04 m。外側（体の左）の上の角が折れ、内側の板に水位の目盛り、下の外側に貝の群れ。構えると、正面から見えるのは鍔・盾・脚だけになる。崩れると左へ戸のように開き、明るい色の垂れ布と胸が見える。
- 部品: `Body`（全員。兜・剣・盾を含む）、`Salt` 左肩に積もった塩の山、`Guard` 門の板を並べた冠・立ち襟・白い外套・腰の横板。`Salt` と `Guard` は同時に付けない。
- 姿: `gate` 番兵（色 `a` 緑青の鉄と灰の布 + `Salt`）、`guard` 近衛（色 `b` 黒鉄と白い布 + `Guard`。区域 D 用）。**色を乱数で選ぶと近衛の格が崩れるので、姿と色は組で選ぶ**（ENM-2）。
- 大きさ: 鍔の兜の頂 1.76 m、冠の先 1.89 m（基準姿勢）。剣は握りから先まで 0.84 m（`SWORD_TIP`）。
- 揺れ骨 12: `SkirtFL_`・`SkirtFR_`・`SkirtBL_`・`SkirtBR_`（外套の下半分も後ろの 2 列で動く）、`Veil_`（顔の布の端）、`Key_`（鍵）。各 2 本。骨は全部で 53 本。
- 量: 番兵 13,470、近衛 13,994 三角形。画像 1024 が 4 枚（色 2・法線・粗さ）。
- 動き 17（CHR-8）。時刻・前進・攻撃力は `data/moves/risen_soldier.json`、間合いと滑りの実測は animation.md 9.1。
  - 移動: `walk_f`（剣を立てた行進。左足だけ塩の重さで少し引きずる）、`run_f`（盾を前に、剣を腰だめにして突っ込む）、`walk_b`・`strafe_l`・`strafe_r`（盾の構え `GUARD` のまま。`guard_idle` を重ねなくても構えて見える）。
  - 盾: `guard_idle` は上半身に重ねる。`guard_hit` は全身のクリップで、盾の上の縁が手前へ倒れて胸まで押し込まれる。始めと終わりは `guard_idle` の姿勢。
  - 技は盾の動きで見分ける: `atk_slash` は盾を戸のように開き、剣を右上に上げて止まる。`atk_double` は剣先が盾の陰へ消え、盾の右の縁から突きが出る。0.95〜1.06 秒に剣が兜の上で立って止まる所が、受け流しの合図。`atk_bash` は盾を抱え込んで横向きになり、剣は体の後ろへ。
  - **攻めどき**（正面 1.8 m から、胸の中心が盾に隠れない間。計算値）: 斬りは初めから 1.35 秒まで、二段は 0.60〜0.75 秒と 1.15〜1.90 秒、盾打ちは 0.65〜1.05 秒。
  - `stagger` 0.75〜2.05 秒は、盾の下の角が左の床に突き、胸が空く。`crit_victim_*` の後は、盾を屋根のようにかぶってうずくまる。`rise` は盾を起こして床に突き、その陰で左足・右足の順に立つ（0.45 秒から盾が正面を向く）。
  - `death` は 1.3 秒から動かない。盾は体の左半分にかぶさる。
- 致命（`check_actor.py crit`）: 刃と背骨のへだたりは、正面 0.04〜0.06 m、背後 0.03〜0.04 m（0.52〜1.20 秒）。
- 床へのめり込み（`check_floor.py`）: 体と兜 25 mm 以下、盾の貝 28 mm 以下。倒れたときの後ろの裾だけ、死亡で 233 mm・致命で 119 mm 沈む（床に隠れる）。

ENM-2 の人へ:

- 判定は `sword`（骨 `WeaponR` の +Y に沿って 0〜0.84 m、半径 0.07）と `shield`（骨 `WeaponL` の −0.40〜+0.35 m、半径 0.17）。同じ値が `risen_soldier_clips.json` の `hitbox` にある。
- `weight_ai`・`cooldown`・`angle`・`lunge` は CHR-8 が置いた初めの値。行動を見て直してよい。`lunge` を変えたら Blender で作り直す（足が床に合わなくなる）。
- `strafe_*` は 1.4 m/s、`walk_b` は 1.35 m/s のクリップ。再生の速さの上限（`EnemyLook` の 1.35 倍）があるので、それぞれ 1.89・1.82 m/s より速く動かすと足が滑る（今の最大は 1.76 m/s）。
- 音 `soldier_*` と `swing_shield` は AUD-4c が作る。それまで鳴らない。

## 14. 話せる 3 人の記録（CHR-11）

どれも画像 1024 が 3 枚、確認用の `idle` 4.0 秒（ループ）1 つ。色違いは無いので、glb に `Colors` は無い（7.1 の手順は、部品を消す所だけ使う）。大きさは待機の姿勢の値。

| | エダ `eda` | トルク `tolk` | 巡礼 `pilgrim` |
|---|---|---|---|
| 高さ | 座って 1.22 m（座面 0.405 m） | 1.52 m（立って約 1.62 m） | 1.40 m（帆布の先まで 1.92 m、杖 1.74 m） |
| 三角形 | 13,632 | 11,303（金床とやっとこを含む） | 全部 12,150、2 つ 11,606、1 つ 10,836、なし 8,542 |
| 骨 | 47（揺れ 6） | 52（揺れ 11） | 59（揺れ 17 と、荷 `Pack`） |
| 外せる部品 | `Net` 膝の網、`Seat` 腰掛けと杖、`Basket` 籠 | `Tongs` やっとこ、`Anvil` 金床 | `Pot` 鍋、`Blanket` 毛布、`Sail` 帆布と背負子 |
| 姿 | `home` | `forge`（働く）、`talk`（金床とやっとこなし） | `full` → `two` → `one` → `none` |
| 右手／左手 | 網針／目板 | 槌／やっとこ（または空） | 杖／なし（袖の中） |

- **エダ**: 網目の肩掛け、深い頭巾と編み紐の飾り、継ぎ当て 3 つの裾、舟の腰板の三本脚。籠には糸玉と、布に包んだパン。肌と白い三つ編みが見える。頭巾の中の顔は、影の中の起伏だけ。
- **トルク**: 鍋の底を叩いた面（のぞき窓 1 本、左の頬に継いだ板）、火の粉で焦げた前掛け、まくった袖、左の前腕に火傷よけの布。右の腰の小鐘 5 つは、大きさも割れ方も違い、白い継ぎ目で直してある。`Bell1_`〜`Bell5_` が別々に揺れる。
- **巡礼**: 大人の外套を縫い上げて着ている。裾の上と両袖の折り山がそれで、一度も下ろされていない。頭巾の折り返しに波の紋 3 筋、口もとに布。左が長い、結っていない黒い髪。帆布は帆桁と縮帆の綱で帆と分かる。
- **生きている 2 人と巡礼の違い**（作品の中では説明しない）: 巡礼だけ裾と靴が乾いておらず、裾に薄い塩の線がある。布が青みの灰。**待機で息をしない**（肩の上下は巡礼 0.5 mm、エダ 5 mm、トルク 25 mm）。

CHR-12 の人へ:

- エダの手は世界の値で書く（`eda_clips.seated`）。座った裾と網は、腰・腿・すねを動かさないこと。網は `LeftHand` に、針の糸は `WeaponR` に付いている。`Seat` と `Basket` は動かない。
- トルクの `work` は `tolk_clips.swing` から始める。槌の打つ面は握りから 0.235 m 先・0.096 m 下。金床の上面は床から 0.70 m、中心は体の前 0.64 m（`ANVIL`）。
- 巡礼は、どのクリップでも `shrug` と `spine` を息の周期で動かさない。杖は骨 `WeaponR` に付いているので、`rest` で手から離すときは `Clip(after=…)` でこの骨だけを床へ倒す。手の形は無い（袖の奥は布でふさいである）。
- 3 人とも、`idle` は形の確認用に作った最初の版。直してよい。

NPC-1・NPC-2 の人へ: 巡礼の姿は場所の順に `full`（A-j）→ `two`（B-o。鍋なし）→ `one`（C-f）→ `none`（D-h）。使わない部品は消す。トルクは工房に `forge_set` があれば `Anvil` を消してよい。

KIT-3 の人へ: `forge_set` の金床は、上面 0.70 m、打つ面の中心がトルクの前 0.64 m に来るように作ると、`work` の槌がそのまま当たる。形は `tolk_model.anvil()`（錨の爪が角、切り口に鎖の輪）に合わせる。
