# キャラクター制作の工程

主人公・敵・ボス・NPC の `.glb` を、Blender 5.3 の Python スクリプトだけで作る手順。骨の名前・クリップ名・長さの約束は [architecture.md](architecture.md) 12 章、技の時刻は [combat.md](combat.md) が正で、この文書は「どう作るか」を書く。

最初に読む所: 初めての人は 1〜3 章と 7 章（敵を足す手順）。動きだけの人は 5 章。困ったら 9 章。

## 1. 全体の流れ

```
形 (player_model.py)          寸法と部品の並び
  └ 部品 (kov/mesh.py, body.py)  格子の点 → 面・UV・重み・汚れの値
素材 (kov/materials.py)       手続きの素材 → 色 / 遮蔽・粗さ・金属 / 法線 の 3 枚へ焼く
動き (player_clips.py)        腰・背骨・手先・足先の指示（キー）
  └ 姿勢 (kov/pose.py)          IK で全部の骨を解く
  └ 布   (kov/anim.py Sway)     揺れ骨を物理で計算して焼く
書き出し (kov/export.py)      assets/characters/<ID>/<ID>.glb と <ID>_clips.json
確認 (tools/preview/)         Godot で再生して撮る
```

手で触る `.blend` は無い。スクリプトを 1 回動かせば、いつでも同じ物ができる。

| ファイル | 役割 | 敵で使い回すか |
|---|---|---|
| `kov/mathx.py` | 補間（行き過ぎの出ない `pchip`）、回転、雑音 | そのまま |
| `kov/rig.py` | 共通の骨格。`Build` に体格（骨の長さ）を渡す。`add_chain` で揺れ骨 | そのまま。値だけ変える |
| `kov/mesh.py` | `Loft`（断面をつないだ曲面）、`thick`（厚み・縁・穴）、`tube`、`revolve`、`dome`、`box`、`mirror`、重み、組み立て | そのまま |
| `kov/body.py` | 袖・手・籠手・肩当て・肘膝の当て金・脚・靴・すね当て・外套・腰布 | そのまま。引数で大きさと素材を変える |
| `kov/materials.py` | 金属・布・革の素材と、焼き込み | `LIBRARY` に色違いを足す |
| `kov/pose.py` | 指示 → 全部の骨の向き（IK、手首の制限、床への接地） | そのまま |
| `kov/anim.py` | `Clip`、布の物理 `Sway`、Action への書き込み、数値の要約 | そのまま |
| `kov/clips.py` | `idle`・`locomotion`・`roll` の生成関数、`keyed`、時刻の読み込み `times` | そのまま。構え（stance）と速さを渡す |
| `kov/render.py`、`kov/export.py` | 確認画像、`.glb` の書き出し | そのまま |
| `player_model.py`、`player_clips.py`、`build_player.py` | 主人公だけの形・動き・実行 | 写して敵用に書き換える |
| `weapons_model.py`、`build_weapons.py` | 武器と盾 | 関数を足す |
| `set_import.py` | Godot が glb から取り出した画像を VRAM 圧縮の設定にする | フォルダを渡す |
| `check_clips.py` | 動きの数値確認（Blender を起動しない。約 4 秒） | クリップと形の import を差し替える |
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
```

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
- 骨は 69 本: `Root`、`SkeletonProfileHumanoid` の名前の体 22 本、指 16 本（各手: 人差し 3・中指 3・親指 2。中指の骨が中・薬・小の 3 本を動かす）、`WeaponR`・`WeaponL`、揺れ骨 28 本。`Root` は動かさない。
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
- 焼く画像: 主人公は 2048、武器は 1024。通常敵は 1024、ボスは 2048 を目安にする。よく見える部品は `.density(1.4)`、見えない裏は `.density(0.5)`。
- 色は暗めに作る。Blender の確認画像より、Godot のほうが影が暗く青い。最後は必ず Godot で色を見る。

### 4.4 量の目安

| 対象 | 三角形 | 揺れ骨 |
|---|---|---|
| 主人公 | 15,000〜30,000（今は約 30,000） | 28 |
| 通常敵 | 8,000〜15,000 | 12 まで |
| ボス | 20,000〜35,000 | 30 まで |

減らすときは、`Loft` の列・行の数と `cloak(nu, nv)` を下げる。`thick(inner="strip")` は裏を省く既定。

## 5. 動きの作り方

### 5.1 指示の書き方

クリップは「名前 → [(秒, 値), ...]」の辞書。使える名前と意味は `kov/pose.py` の `DEFAULTS` に全部ある。よく使うもの:

| 名前 | 意味 |
|---|---|
| `hips`、`hips_rot`、`spine`、`head` | 腰のずれ、回転（前傾 +・左向き +・左傾き +）。`head` だけは世界で見た向き |
| `footL`、`footL_rot` | 足の指の付け根の位置（世界。床で 0）、かかと上げ +・左向き・左傾き |
| `handR`、`blade`、`edge`、`elbowR` | 握りの位置、剣の向き、刃の向き、肘の向き（どれも胸から見て） |
| `handL`、`shield`、`elbowL` | 盾の握りの位置、盾の面の向き、肘の向き |
| `root` | 体が進む量。足を床に固定する計算にだけ使い、書き出すときに取り除く |
| `ground`、`foot_local`、`tuckL/R` | 転がり・倒れ: 体のいちばん低い所を床に合わせる、足を腰に付ける |

- **構え（`STANCE`）から始め、構えで終える。** `keyed` が先頭と末尾を自動で足す。
- **時刻を直接書かない。** `times("<ID>")` で `data/moves/<ID>.json` の `length`・`active`・`lunge` を読み、「判定の開始 − 0.065 秒」のように相対で書く。
- 攻撃は、腰 → 胸 → 腕 → 剣先の順に 0.02〜0.03 秒ずつずらす。予備動作の終わりに 0.05 秒ほど止め、`active` の間に大きく動かし、余韻で 0.1 秒以上止める。
- 足は世界の位置で書く。`root` を `lunge` と同じに動かすと、ゲームで体が進んだときに足が床に止まって見える。

### 5.2 走りと歩き

`locomotion(stance, length, speed, ...)` は、接地中の足を `speed` で真っすぐ後ろへ流すので、滑らない。

| クリップ | 長さ | 移動速度 | 1 歩の幅 | 片足の接地 |
|---|---|---|---|---|
| `run_f` | 0.70 秒 | 4.6 m/s | 1.61 m | 1 周の 25%（0.175 秒、0.805 m） |

- 向きは `heading`（0 = 前、90 = 左、−90 = 右、180 = 後ろ）。**どの向きも左足は周の 0%、右足は 50% で着く。** 足音の時刻もこれで決まる（0 と 長さ ÷ 2）。`run_*` は接地の割合も 25% でそろえた。
- 横走りは `hip_yaw` で腰だけを進む向きへ約 57 度ひねり、`chest_yaw` で胸を相手へ戻す。足が交差せず、前へ走るのと同じ脚の動きになる。
- 後ろ走りは、つま先から着いて、かかとを下ろす（`pitch` で差し替え）。`twist` と腕の振りの向きは自動で逆になる。
- 歩きは `bob` を負にする（両足が着くときに沈み、片足のときに伸びる）。走りは正。
- 速さと滑り（2026-12-24、`check_glb.py`。接地の中ほど／着地と離地を含む全体、左右の大きいほう）:

| クリップ | 速さ | 中ほど | 全体 |
|---|---|---|---|
| `walk_f` | 1.8 m/s | 0.3 mm | 3 mm |
| `run_f` | 4.6 m/s | 2.1 mm | 19 mm |
| `run_b` | 3.4 m/s | 1.2 mm | 23 mm |
| `run_l` | 4.0 m/s | 2.0 mm | 8 mm |
| `run_r` | 4.0 m/s | 1.8 mm | 8 mm |
| `sprint` | 6.4 m/s | 3.1 mm | 13 mm |

- **斜めに混ぜるとき**: `run_f` と `run_l`／`run_r` は、同じ位相で半分ずつ混ぜると 44 度の向きへ約 4.0 m/s で進み、ずれは 2 mm 以下。**`run_b` と `run_l`／`run_r` は混ぜない**（腰の向きが逆で脚の動きが打ち消し合い、約 1 m/s ぶんしか進まない）。後ろ斜めは `run_b` を使い、`Visual` を最大 45 度まで進む向きの反対へ回す。
- 脚が届くか: `reach`（着地）と、`speed × 接地の時間 − reach`（離地）が、どちらも 0.45 m 以下なら伸び切らない。速い走りほど `stance_ratio` を下げる。
- 歩きは `stance_ratio` 0.60 前後、`kick`・`bob`・`lean` を小さくする。
- ゲームの速さが違うときは、再生の速さを `実際の速さ ÷ speed` にする。

### 5.2b 転がり・跳び・落下

- `roll(heading=…)` は、体を進む向きへ回してから前転し、起き上がりながら構えの向きへ戻る。後ろだけは `roll_back`（前を向いたまま尻 → 背中 → 肩）。
- 距離と時間配分は `tuning("player")` が `data/player.json` から読む。Blender 側に値を書かない。
- 剣を持つ手は、転がる間、剣を外へ向けて少し頭側へ倒す（`blade=(-1, -.30, .06)`、肘は下）。真横や手前へ倒すと、手首のひねりが 100 度を超える。
- 体が 1 コマに 40 度以上回るクリップは `rate=60`（1 秒 60 キー）にする。30 では、コマとコマの間で外套が大きく跳ねる。`.glb.import` の `animation/fps` も 60 にする（主人公は設定済み）。
- 深くかがむクリップは、剣先が床に刺さりやすい。`check_clips.py` の「床より下」を見る。剣の向きは胸から見た値なので、前へ倒れるほど上向きに書く。

### 5.3 布と揺れ骨

- `Sway` が、重さ・空気の抵抗・体との衝突を計算してクリップへ焼く。**直立で止まっていれば、作った形のまま**になる。
- 跳ね上がりを防ぐ上限を共通部品が持つ。全クリップに自動で効く:
  - `limit`: 付け根の節が基準から振れてよい角度（外套 68 度、腰布 72 度、前の腰布 2 列だけ 95 度、小鐘 50 度）
  - `fold`: 節どうしの折れてよい角度（外套 36 度、腰布 40 度）
  - `behind`: 背中側と、尻より後ろに保つ（外套）。前かがみでは半分だけ水平に寄せ、垂れられるようにする
  - 前の腰布（名前が `SkirtFL`・`SkirtFR` で始まる列）は、同じ側の太ももより前に保つ。膝当てが突き抜けない。転がりの間は切れる
  - 裾は付け根より上へ行かない（体が逆さのときを除く）
  - `inertia`: 体の前進を布がどれだけ受けるか（0.15〜0.22）
  - 1 回きりのクリップは、最後の 1/4 で垂れた形へ戻る
- クリップごとの調整は `Clip` の `wind`（風。落下は下から）、`gust`（はためき）、`drag`（移動の引きずり。短い跳びは 0.2）。
- 転がりの間は、外套が体の上を越えて反対側へ回るので、数コマだけ体より上に出る。直立のクリップでは出ない。
- 値は `rig.add_chain(名前, 親, 点の並び, stiff=…, damp=…, grav=…, r=…, limit=…, …)` で渡す。
- 列の一覧は `<ID>_clips.json` の `sway` に出る。`data/moves/<ID>.json` の `sway` を書くときに写す。
- ゲーム側で `SpringBoneSimulator3D` を重ねるときは、焼いた動きの上に乗る。まず弱い効き（全体の 3 割ほど）から試す。この組み合わせは未確認。

### 5.4 数値の合格の目安（`check_clips.py`）

| 値 | 目安 |
|---|---|
| 滑り | 0.10 m/s 以下 |
| 手首の曲げ | 75 度以下（剣は 58 度で自動の補正が働く。補正が 10 度を超えたら、手の位置か剣の向きを直す） |
| 手首のひねり | 100 度以下。隣のコマで 40 度以上飛んだら、手が裏返っている |
| 脚・腕の伸び切り | 脚 10 mm、腕 40 mm 以下 |
| 腰の前後 | ±0.25 m 以内（architecture.md 12.2） |

## 6. Godot での確認

`tools/preview/character_preview.tscn` が、`<ID>.glb` と武器を読み、4 方向・拡大・各クリップ 12 コマ × 2 方向を撮って自動で終わる。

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

例は「潮起きの民 `risen_folk`」。所要の目安は、形 1 回・動き 1 回の別の依頼に分ける。

1. **読む**: vision.md 6 章、combat.md の該当の行（身長・武器・技）、architecture.md 12.4 のクリップの一覧。
2. **体格**: `Build` の長さを、身長 ÷ 1.80 倍から始めて直す。猫背や長い腕は、長さと構えで出す（骨の向きは変えない）。
   ```python
   rig = Rig(Build(thigh=.40, shin=.39, arm=.31, forearm=.29, shoulder_w=.175))
   ```
3. **形**: `player_model.py` を写して `<ID>_model.py` を作り、`build_parts()` が `(rig, parts)` を返すようにする。
   - 胴は `TORSO` の表を書き換える（高さは `Build` の関節に合わせる）。
   - 手・脚・靴は `body.hand`・`trousers`・`boot`・`sleeve` をそのまま呼び、素材の名前だけ変える。
   - 輪郭で種類が分かる部品を 1 つ以上、専用に作る（頭と背中が効く）。顔は布・面・塩で隠す。
4. **素材**: `LIBRARY` に色違いを足し、`MATERIALS` に使う名前を並べる。
5. **実行ファイル**: `build_player.py` を写して `build_<ID>.py` にし、`player_model`・`player_clips`・出力先・`Player`・`CACHE`・画像の名前の接頭辞・`character` を変える。2 体目を作るときに、共通の部分を `kov/build.py` へ移すと、以後は各 20 行で済む。
6. **形を見る**: `--look` を 3 回以上。前・斜め・横・後ろの画像を開き、直した点を書く。敵は暗い所に出るので、小さく縮めても種類が分かるかを見る。
7. **動き**: `<ID>_clips.py` に構えを 1 つ決め、`idle`・`locomotion` に渡す。技は `sword_light_1` を手本に `keyed` で書く。時刻は `times("<ID>")` から読む（`data/moves/<ID>.json` が無ければ `moves_fallback.json` に足す）。
   - 武器を持たない手は、`handR`・`blade` をそのまま「手首の向き」として使う。両手武器は `handL` を、`handR` から柄に沿ってずらした位置にする（関数はまだ無い。最初に要る人が `clips.py` へ足す）。
   - よろけ・倒れは、`ground=1` と `hips_rot` で作る（`roll` が手本）。
8. **数値**: `check_clips.py` の import を差し替えて、5.4 の目安に入れる。
9. **コマ並び**: `--reuse --no-glb --sheets` の画像を開いて直す。
10. **書き出しと Godot**: `<ID>.glb` を作り、6 章の手順（初回は `set_import.py` も）で `--character=<ID>`。ERROR 0 と、画像が Blender と同じ姿勢であることを確かめる。
11. **コミット**: スクリプト、`.glb`、取り込みが作った画像と `.import`、`<ID>_clips.json`。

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
| 外套が頭の上へ跳ね、前へ回る | 体の速い前進を布がそのまま受けた | 5.3 の上限を共通部品へ入れた |
| 走りの足が滑る | 着地・離地の瞬間だけ、補間で速さが変わった | 接地の前後 0.012 秒にも同じ速さのキーを置いた |
| ルートに `textures/` ができる | Godot が `_tmp*.blend` を取り込んだ | 中間生成物は `tools/blender/_tmp/` だけ |
| 武器の画像の名前が `keeper_sword_keeper_sword_color` になる | glb の中の画像名は、焼いた画像のファイル名になる | `color`・`orm`・`normal` の名前で保存する |
| glb を作り直した後、Godot が古い画像を探して ERROR | 画像の名前が変わったのに、古い取り込み結果が残った | そのフォルダの取り込み済み画像と `.import` を消して `--import`（その後 `set_import.py`） |
| Blender が glb の読み込みで落ちる（`Iridescence Factor`） | 遮蔽用の自作グループが、読み込み側の決まった名前と重なる | 読み込みの前にグループの名前を変える（`hold_weapons`） |
| クリップの長さが 1/30 秒で割り切れない（0.95・1.05・0.72 秒など） | Blender は整数のコマにしか書き出せない | 解決済み。キーを等間隔に刻み、`export.retime` が `.glb` の時刻を JSON の長さに合わせる |
| 剣や盾の帯の縁が、遠目でギザギザに見える | 幅 1 px 未満の明るい縁を、縮小した内部解像度（0.77 倍）で描いている。UV の詰め方や影ではなかった | 素材では、縁を細かくしすぎない。ゲーム側は MSAA 2x か時間方向のアンチエイリアスを検討する |
| 横向きの細かい傷がちらつく | 刀身を横切る細かい凹凸 | 傷は長い方向へ流す（`metal` の `scratch`）|
| 布を押し戻すと、裾が水平まで跳ね上がる | 押した量が、次の計算で速度になる | 押した分だけ前の位置（`prev`）も動かす |

## 10. 主人公の記録（A0）

- 形: 鐘形の兜（上の輪・いぼ・帯・閉じた面頬）、胸の割れた小鐘、真鍮の胸当て・肩当て・籠手・すね当て、黒い鉄の腰板、藍の袖と腰布、青緑の外套と肩の重ね布（背に割れた鐘と波の紋、裾に潮の白い線）。
- 盾は鐘の輪郭、直剣は鍔と柄頭が鐘。物語の中心を、遠目でも分かる形で繰り返す。
- 動き: 移動 9（`idle`・`walk_f`・`run_f`・`run_b`・`run_l`・`run_r`・`sprint`・`fall`・`land`）、回避 5（`dodge_f`・`dodge_b`・`dodge_l`・`dodge_r`・`backstep`）、`sword_light_1`。残りは spec.md の CHR-2 から。
