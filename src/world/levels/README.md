# 区域の作り方

区域の担当は、これと [world.md](../../../docs/design/world.md) の自分の区域の章を読めば始められる。約束（署名と場面の形）は [architecture.md](../../../docs/design/architecture.md) 5.9・11 章。手本は `_sample/`（**見本。後で消す**: フォルダと、`data/regions.json` の `sample_a`・`sample_b` の 2 行）。

## 1. 手順

1. `<区域>/<区域>_rooms.json` に部屋の表を書く（2 章）。
2. 組む。地形 `<区域>_geometry.scn` とナビ `<区域>_nav.res` ができる。**この 2 つは手で直さない。**
3. 初めてなら `_sample/sample_a.tscn` を写して `<区域>.tscn` を作り、`region_id`・`far`・印・敵・光・`Zones` の通路を書き替える（3 章）。
4. 取り込み → 撮影の道具で見る → 直したら 2 へ。部屋を 1 つ足すごとに見るのが、いちばん早い。

```powershell
$env:GODOT_BIN = 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64_console.exe'
$skill = 'C:/Users/kento/.claude/skills/godot-game-dev'; $proj = 'D:/Document/repo/knell-of-velm'
# 組む（1 区域 1 秒ほど。, で続けて書ける）。表の誤りは全部並び、1 つでもあれば何も書かずに終了コード 1
& "$skill/scripts/godot.ps1" --path $proj --script res://tools/world/build_level.gd --quit-after 20000 '--' --rooms=res://src/world/levels/_sample/sample_a_rooms.json *> "$proj/_tmp_build.log"; $LASTEXITCODE
& "$skill/scripts/godot.ps1" --path $proj --import *> "$proj/_tmp_import.log"; $LASTEXITCODE
# 撮る（場所ごとの 1 枚と、高さ 2.6 m で切った見取り図）。描画の回数が REPORT の行に出る
python "$skill/scripts/godot_lock.py" 600 $env:GODOT_BIN --path $proj --position '-4000,-4000' --resolution 1920x1080 --quit-after 4000 res://tools/world/level_shot.tscn '--' --level=sample_a '--views=yard:0,2.4,26>0,1.4,0;hall:0,2.4,-10>0,1.5,-22' --top=72,2.6,-1,2 --out=wld2 *> "$proj/_tmp_shot.log"
# 遊ぶ。--at は Markers の名前か灯鐘の ID（書かなければ区域の開始点か、最初の灯鐘）
& 'D:\Tool\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64.exe' --path $proj '--' --level=sample_a --at=bell_s1
```

## 2. 部屋の表

```json
{
  "format": 1,
  "kit": "res://src/world/levels/b_town/b_town_kit.tres",
  "draw": [80, 35],
  "rooms": {
    "hall": {
      "x": [-8, 8], "z": [-24, -8], "y": 0, "height": 6,
      "ceiling": "vault_4", "salt": 0.7,
      "walls": { "s": "none", "w": "broken" },
      "openings": [["n", 0, "arch_2"], ["e", -16, "gap", { "width": 4 }]],
      "parts": [["pillar_6", -4, 0, -20, 0, { "tall": 0.835, "repeat": [0, 8, 2] }]],
      "sees": ["yard"]
    }
  }
}
```

**全体**: `kit` = 区域の材質（`kit.tres` の複製。手本 `_sample/sample_b_kit.tres`。書かなければ `kit.tres`）。`draw` = 描く限度 m の [建物, 小物]（world.md 13 章）。`open` = 互いに全部見える部屋の並び（屋外の広い区域。1 つずつ `sees` に書かなくてよい）。`facades` = `open` の部屋から外側（壁と屋根）が見える屋内の部屋。書かないと、離れた屋外から建物が消える。`ground` = 屋外の地面（2.1）。`cuts` = 敵の道を切る箱 `[[x0, y0, z0, x1, y1, z1], …]`。**開く扉と壊れる壁の所には必ず書く**（厚さ 0.4 m、幅は口いっぱい）。開くと、扉の側が道をつなぐ。

**部屋**: x・z は world.md の表の数をそのまま書く。2 m の倍数。

| キー | 意味 | 書かないとき |
|---|---|---|
| `x`・`z` | [小さいほう, 大きいほう]。壁の中心線がこの線に乗る | 必須 |
| `y`・`height` | 床の高さと、壁の高さ（3 の倍数） | 0・6 |
| `floor`・`holes` | `"none"` で床なし、`"pier"` で板の床（区域 A の桟橋）。`holes` は床を抜く四角 `[[x0, z0, x1, z1]]` | 石床・なし |
| `surface` | 足音の材質 `stone`・`water`・`sand`・`wood`・`metal` | `stone` |
| `ceiling` | `vault_4`（丸天井。4 m の倍数の部屋だけ）・`flat`（平らな石）・`none`（空） | `none` |
| `ceiling_at` | 天井の高さ（床から）。丸天井は曲面の付け根 | 丸 `height` − 1、平 `height` |
| `ceiling_light` | 平らな天井の明るさ。0.5 が床と同じ、−0.35 で約半分。暗い区域では、天井が床と同じ明るさに見えて重さが出ない | 床と同じ |
| `walls` | 辺 `n`・`s`・`w`・`e` ごとに `wall`・`broken`（崩れた壁）・`parapet`（胸壁）・`none` | `wall` |
| `walls` の区間 | 1 つの辺で壁を混ぜるときは `[[種類, から, まで, {…}], …]`。書かない所は空く。種類 `edge` は床の上に何も立てない。`{…}`: `height` 壁の高さ、`up` 床から壁の下まで（胸壁を石垣の上に載せる）、`down` 床の下の石垣の深さ（崖の縁） | — |
| `openings` | `[辺, 中心の x か z, 部品, {…}]`。部品は `arch_2`・`arch_4`・`gap`（空けるだけ。`width`・`height`）。`up` = 床から口の下までの高さ | なし |
| `parts` | `[部品, x, 床からの高さ, z, 向き, {…}]`。向きは度で、上から見て左回り | なし |
| `lines` | 列。`[部品, [[x, z], …], {…}]`。点をつなぐ線に `step` m ごとに置く。岩の縁に使う。`wall` = すき間を抜けられないように、線に沿って立てる見えない当たりの高さ（カメラは通す） | なし |
| `scatter` | 散らし。`[部品, [x0, z0, x1, z1], 個数, {…}]`。`gap` 隣との間、`keep` 空ける四角、`mix` [別の部品, 割合]、`flip` 裏返す割合 | なし |
| `blocks` | 見えない当たりの箱 `[x0, x1, 床からの高さ 2 つ, z0, z1, レイヤー]`。続く床を 1 枚にまとめるときにも使う | なし |
| `rings` | 円い壁。`[部品, 中心 x, 床からの高さ, 中心 z, 壁の面までの半径, 始まり, 終わり, 枚数, {…}]`。角度は北が 0 で上から見て右回り。口の所は空けておく。枚数が足りずにすき間が空くと、道具が止める（手本 `c_crypt` の `k`）。`{…}` に、`wide` 横に伸ばす割合（月の光が当たる壁は 1.05。書かないと、継ぎ目から光の筋が漏れる）、`only`・`skip` 置く・置かない番号（0 から）、`span` 部品の幅 m（`arch_2` で窓を混ぜるときに書く。4）。窓の手本は `d_tower` の `j` | なし |
| `inlays` | 床に埋めた金属の輪（見た目だけ）。`[brass か iron, 中心 x, 床からの高さ, 中心 z, 半径, 幅]` | なし |
| `ceiling_holes` | 丸天井を抜く四角 `[[x0, z0, x1, z1]]`。4 m のます目に合わせる。穴の上は、壁と暗い床（`light` −1.6、`tilt` 180）で塞ぐ（手本 `d_tower` の `c`） | なし |
| `closed` | 口の上が別の壁で塞がっている辺 `["n", "s"]`。丸天井の先に空が見えるかの検査から外す | なし |
| `sees` | 隣り合わないのに見える部屋（口の先の先、吹き抜けの下、窓の外） | なし |
| `blind` | 箱は接しているが、床や壁に隔てられて見えない部屋。この部屋からだけ描かなくなる（上下に重なる塔で、三角形が半分になった） | なし |
| `nav` | `false` で敵が入れない部屋（灯鐘の部屋） | `true` |
| `salt`・`wet` | 部屋の全部の部品の塩・濡れ（0〜1） | 位置から決まる |
| `squash` | 壁と天井だけを縦に縮める割合。上を別の床が通る所 | 1 |
| `cells` | 部品の束を分けるます目 m。束は丸ごと描くか描かないかなので、灯の影が落ちる広い部屋では、届かない所の分まで三角形に数えられる。分けると描く回数が増えるので、三角形が上限を超える部屋だけに書く（手本 `c_crypt` の `c`） | 部屋で 1 つ |
| `side` | 境の通路だけ。`"a"` か `"b"`。書かない部屋が中央 | — |

`parts` の `{…}`: `variant`（形違い 0〜）、`tall`（縦だけ伸ばす）、`wide`（横だけ伸ばす）、`scale`、`tilt`（X 軸の傾き 度）、`salt`・`wet`・`light`、`repeat` `[dx, dz, 個数]`、`ground`（true で、高さを地面から測る）、`solid`（false で当たりなし、`"far"` で「カメラと体は止めるが、敵の歩く範囲には入れない」）。棺・書見台・塩の柱には、同じ所に重ねる物も書ける: `lid`（棺のふた `closed`・`shifted`・`open`。`open` は立てかけたふたの当たりも付く）・`lid_kind`（ふたの形 0・1。書かなければ身と同じ）・`fill`（中身 `salt`・`wrap`・`left`。形違い 1 の身は `salt` だけ）・`add`（同じ部品のメッシュの名前の並び。`["lectern_book"]`、天井 9 m への継ぎ `["salt_pillar_hang"]`）。`lines`・`scatter` でも使え、`scale`・`y`・`tilt` は `[最小, 最大]`、`turn` は向きのばらつき ±度。向きと大きさは位置から決まり、組み直しても変わらない。

### 2.1 屋外の地面

手本は `a_shore/`。`"ground": { "script", "x", "z", "fine", "solid", "sea", "sea_material", "shallow", "shallow_material" }`。高さは区域のスクリプト（`a_shore_ground.gd`）の式で決まり、地面は 1 枚につながる。ふつう 2 m、`fine` の四角の中は 1 m のます目。`solid` `[部屋, 足音の材質, x0, z0, x1, z1]` の所だけ当たりとナビが付く。

- 石の床の部屋では、地面を床の 0.35 m 下に隠す。丘の中の部屋と境の通路では、屋根の上を通す（`ROOFS`）。同じ点でも内と外で高さを変えられるので、壁の所で段になる。**丘の台地は、屋根のある四角の端まで必ず広げる**（足りないと、口の前に地面が立つ）。
- 海は、地面が海面より低い所だけに張る。通路や地下の部屋に水面が出ない。
- 橋や高い床の近く 8 m は、丘を床より低くする。カメラが丘の中へ入る。歩く所から 6 m 以内の飾りの岩は `"solid": "far"` にする（同じ理由）。
- 岩の列は、境の通路の上へ寄せない。屋根の無い側から天井を突き抜けて見える。

### 2.2 街（家並み・瓦屋根・二階の床・水路）

手本は `b_town/`。部屋に書く。作りは `tools/world/level_town.gd`。高さは全部、部屋の床から。

| キー | 書き方 |
|---|---|
| `houses` | `[形違い 0〜3, x, 高さ, z, 通りの向き, {…}]`。屋根も載る。原点は通りの床の端から 0.75 m 奥。`roof` = `full`・`front`（通りの側だけ。裏の家と重なる所）・`none`、`solid` |
| `roofs` | 歩ける瓦屋根 `[[x0, z0, x1, z1], 軒の高さ, 向き, {…}]`。4 m の倍数。向き 0 は南が軒。`rows` = `slope`・`wave`（棟と谷の繰り返し）・`gable`。`edge`・`edge_back` = 落ちる縁の白い軒、`left`・`right` = 横の縁の棟、`ends` = 妻の壁（`ashlar`・`plaster`・`plank`）、`skirt` = その壁を軒の下へ伸ばす m、`cap` = 頂の棟。歩けない屋根は `solid` を false |
| `slabs` | 部屋の中の別の高さの床 `[x0, z0, x1, z1, 高さ, {…}]`。縁と下の面も作る。下を歩けない所（水路の底・踊り場の下）は `"under": false` |
| `canals` | 水路の縁の段 `[[x0, z0], [x1, z1], 水の向き, 岸の高さ]`。2 m の倍数 |
| `water` | 水面の四角 `[[x0, z0, x1, z1], …]`。高さと材質は、表の全体の `sea` |

全体の `sea` = `{ "y", "rect", "keep", "material", "shallow_material", "roofed_material" }`。街の外と建物の間に深い水を張る。`roofed_material` は、天井のある部屋の水（月の道を消したもの。書かなければ `shallow_material`）。地面に建つ部屋と、`keep`（境の通路）の中には張らない。

- 瓦の坂の下の端は、つなぐ床より 0.2 m 低くすると、上の端が 3 列（12 m）でちょうど 3 m 上の床に合う（15 度）。
- 階段の部品は、中まで詰まった形。上の階段の真下に、別の階段を重ねられない（列をずらす）。
- 床の下を歩く所では、`floor_4` に下の面が無いので、`slabs` を使う。

**道具がやること**: 床・壁・天井を部品で埋める。続く床と壁の当たりを大きな箱にまとめる。部屋ごと・形ごとに 1 つの描画（`PartBatch`）にする。遮る形と、天井の影を作る。上の欠けた壁を、空の下だけに混ぜる。ナビを焼く。

**決まり**

- **隣り合う部屋の境の壁は、片方だけに書く。** もう片方のその辺は `none`。両方に書くと、同じ面が重なってちらつく。
- 高さの違う部屋の境は、高いほうが壁を持ち、`["n", 12, "gap", { "width": 4, "height": 6 }]` のように下だけ空ける。
- **丸天井の先に、壁なしで平らな天井や高い部屋をつなげない**（上に隙間ができる。道具が止める）。口のある壁を挟むか、両方 `flat` にする。
- 境の通路の口（`arch_4`・`arch_2`）は**通路の側が持つ**。区域の壁は `["e", 8, "gap", { "width": 4 }]` で空ける。
- 階段は、階段だけの部屋（床 `none`、`height` 9）にする。`stair_4` は +Z が低く −Z が高い。向き 90 で西へ、180 で南へ、−90 で東へ上がる。
- 新しく書き出した部品は、**組む前に `--import`** が要る（`build_level` が `Failed loading resource` で止まり、前の地形が残る）。
- 床に薄く乗る部品（`parts.json` の `flat`。砂と割れた石畳）は、影を落とさず、当たりも無い。
- `arch_2` は幅 4 m を使う。中心は、辺の端から 2 m の倍数の所。`arch_4` は、端から 2 か 3 m + 2 m の倍数（つまり 1 m 刻み）でよい。
- 動く部品（扉・灯鐘・昇降機・霧・拾い物の光）は表に書けない。区域のシーンに置く。
- 霧の壁は、奥の大きな物の形を透かす。抜けるまで見せたくない物は、霧の外にいる間だけ描かない（手本 `d_tower/bell_veil.gd`）。口の高さだけで隠そうとしても、カメラを上へ向けると見える。
- 位置は 0.25 m の倍数、向きは 90 度単位が基本（模様のつながり）。瓦礫と岩は自由な向きでよい。

## 3. 区域のシーン

| 子 | 決まり |
|---|---|
| `Geometry` | `<区域>_geometry.scn` をそのまま置く |
| `Props`・`Lights` | 子の名前を部屋の ID と同じにすると、部屋と一緒に見せ消しされる。部屋の明かりは `Lights/<部屋>/` に |
| `Lights` | `WorldEnvironment` 1 つと、月・補助光の `DirectionalLight3D` 2 つを、この順で置く。値は art.md 4 章。読み込むときに `LevelSky` が引き取り、前の区域から 2 秒で移る |
| `Navigation` | `navigation_mesh` に `<区域>_nav.res` |
| `Spawns` | `EnemySpawn`。`spawn_id` は全区域で違う名前にする（倒した印に使う） |
| `Zones` | 境の通路 `gates/g*.tscn` を**原点に**置く。`AmbienceZone` で部屋の響き（`room` は audio.md 6.4）。**屋外の領域に、境の通路の中を含めない**（重なると、通路の響きが屋外に戻る）。手本は `a_shore` の `Shore` |
| `Markers` | 開始点 `start` と、灯鐘と同じ ID の印（`RestBell` ができるまでの立つ位置）。−Z が前 |

根の `far` に、見える遠景を書く: `tower`・`chain_tower`・`town`・`shore`（`FarScenery`）。

**戻り方**: 区域の物は、入るたびに作り直される。扉や拾い物は `_ready` で `GameState.has_flag` を読んで形を合わせる。敵は、歩いて行き来する間は倒れたまま、休息・死亡・灯鐘の移動で全区域が戻る。

### 3.1 空・水・霧・画質

手本は `a_shore/`。どれも `src/world/shaders/` のシェーダーで、画像は足さない（`kit_overlay.png` と `water_normal.png` を使い回す）。

| 物 | 使い方 |
|---|---|
| 空 | `a_shore_sky.tres` を写し、`Environment` の `sky` に入れる。`top`・`middle`・`horizon`・`low`（水平線の下。霧の色に近づける）・`cover`（雲の量）・`moon_energy`（0 で月なし） |
| 海・浅瀬 | `ground` の `sea_material`・`shallow_material` に `sea.gdshader`・`shallow.gdshader` の材質。水の深さは `level_ground.gd` が頂点の UV2.x に焼く。地面を使わない水面で使うなら、UV2.x に深さ m を入れる |
| 街の水路と深い水 | 手本は `b_town/`。水路は `canal.gdshader`（浅瀬に、提灯と灯鐘の照り返しを足したもの）、街の外は `sea.gdshader` を暗い色で。深さは `level_town.gd` が焼き、岸と壁の際だけ浅くして泡を出す。**浅い所は底が見える明るい青緑、落ちて死ぬ所は黒**で見分ける |
| 道しるべの月の光 | 影なしの `SpotLight3D`。向きは月と同じ、目当てから 22 m。目当てが遠くから見えるように `distance_fade_begin` は 90 m（光までの距離で測るため、60 m では手前で消えた） |
| 灯の影に描かない部品 | 床・屋根・水路の縁・丸天井は `FireLight.SHELL_LAYER` に置かれる（`build_level.gd` の `SHELL`）。影つきの灯を足すときは、`shadow_caster_mask` からこの層を外す。外さないと、灯 1 つで三角形が 20 万増える |
| 霧の層 | `Lights/Mist` の下に `MistSheet`。立てた板は人の行けない所（海・谷）、`flat` の板は低い地面の 0.3〜0.4 m 上。`optional` は画質「低」で消える |
| 床と砂 | 区域の材質の `floor_tone`・`sand_tone`・`puddle`・`cloud_shade`・`water_y`（砂がこの高さの近くだけ濡れて照る）。書かなければ、前と同じ見た目 |
| 空の無い暗い区域 | 手本は `c_crypt/`。石を `stone_tint` で暗くし、影なしの上からの平行光で床と塩の上の面を拾う。月が無くても、1 つ目の `DirectionalLight3D` に強さ 0 の月を置く（区域が替わる 2 秒の間、前の月を影つきのまま消すため） |
| 部屋ごとの空気 | 手本は `d_tower/tower_air.gd`。`airs` に 部屋 → `Environment` を書くと、いる部屋の値へ 2 秒で移る。空（`Sky`）は全部で同じ物を使い、明るさは `background_energy_multiplier` で変える |
| 窓からの光の筋 | `MistSheet` を月の向きへ傾け、上下を逆にして（濃いほうを窓へ）2 枚交わらせる。手本 `d_tower` の `Lights/f/Beam1A`・`Beam1B` |
| 黒くつぶれる鉄 | 区域の材質の `iron_tone`・`iron_metal`。屋内では、金属らしさを下げないと、光を当てても明るくならない |
| 品だけを照らす光 | `ShownItem.light_layer` に描く層の番号（墓所の剣は 20）を書き、光の `light_cull_mask` をその層だけにする。まわりの物は明るくならない |
| 月だまり | `MoonPool`（影なしの `SpotLight3D`）。眠る灯鐘へ、月の向きから当てる |
| 水の足あと | `WaterFeet`（`Fx` の子）が全員に付く。材質が `water` の床か、当たりの meta `water_y` より低い床で、輪としぶきが出る |

**画質**（`LevelQuality`。設定 `video/quality` が変わると、その場で効く）: 区域のシーンには「中」の値を書く。低 = 月の影 1024 px（距離は「中」と同じ。短くすると、広い部屋の奥の壁に月の光が抜ける）、灯の影・グロー・寝かせた霧なし。高 = 月の影 4096 px・2 分割・1.6 倍の距離、くぼみの陰（SSAO）あり。描画の細かさ `video/render_scale` は、ここでは変えない。

**明るさの測り方**: 遊びのカメラで主人公の後ろから撮り、外套・床・敵・壁の枠の平均の色を比べる（`docs/screenshots/wld7/scripts/` の `view.gd` と `tab.py`。合格の値は art.md 2 章）。

## 4. 境の通路

`gates/g1.tscn`〜`g5.tscn`。形は world.md 7 章の寸法のとおりで、`<ID>_rooms.json` から組む。区域の側でするのは、`Zones` の原点に置くことと、壁に `gap` を空けることだけ。

| ID | 区域の側の口（中心と、空ける幅） |
|---|---|
| G1 | A: 東の壁 (48, 68) 幅 4、床 0／B: 南の壁 (58, 50) 幅 4、床 0 |
| G2 | B: 小部屋の西の口 (18, −12) 幅 4、床 0／A: 北の壁 (12, 12) 幅 4、床 3 |
| G3 | B: 西の壁 (44, −4) 幅 4、床 −0.6／C: 北の壁 (26, 8) 幅 4、床 −6 |
| G4 | C: 西の壁 (−52, 50) 幅 4、床 −12／A: 西の壁 (−60, 68) **幅 4・高さ 3**（`arch_2`）、床 0 |
| G5 | A: 北の壁 (0, 0) 幅 4、床 3／D: 南の壁 (0, −18) 幅 4、床 3 |

- 扉は、今いる区域の側だけが、近づくと開く。印（`flags_a`・`flags_b`）が全部立つまでは開かない。案内（押す・調べる）と印は、扉のそばの `HandA`・`HandB`（`door.gd`）が受け持つ。
- 扉の見た目は `RegionGateDoor.part`（`door_4`・`door_2`・`great_gate_6`・`tide_gate_4`）。葉のメッシュの名前は `_door`・`_door_l`・`_door_r` で終わらせる。
- `tide_gate_4` は回さず上へ開く。`rise` 3.1、`hides` に使わない印（天井のある所では枠と鎖車も）を書く。+Z が枠と印の側なので、区域の側へ向ける。印は `BellMarks` の `gate_door` と `letter` で灯す。
- G5 の A 側は大扉 `great_gate_6` で、その真上の水道橋の 1 径間（x −4〜4）も G5 の表が持つ（区域の入れ替えで脚が消えないように）。区域 A の側は、見えない床だけを置く。水道橋の x 4〜20 は、脚が G2 の道を塞ぐので、脚の無い石の床と岩山にした。
- 新しい通路を作るときは、両端の部屋に `side` を書き、書かない部屋（中央）を 2 m 以上はさむ。扉から中央まで 8 m 以上。
