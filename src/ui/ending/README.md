# 結末の作り方

`Game.play_ending(&"knell")` の 1 回の呼び出しで、暗転 → 場面の用意 → 結末 → 言葉 → 制作の表示 → 保存 → 題、まで進む。物語と秒の正本は [story.md](../../../docs/design/story.md) 9.3〜9.6。

| ファイル | 役割 |
|---|---|
| `data/endings.json` | 秒の表: 画・カメラ・合図・言葉（型 `EndingData`） |
| `data/text/ending.json` | 結びの文（2 つの結末の分）と制作の表示。story.md の写し |
| `src/ui/ending/ending_screen.gd` | 時計を進め、言葉・暗さ・飛ばす印を出す。止める・終わる |
| `src/ui/ending/ending_clock.gd` | 曲の耳に届いている所に合わせる時計 |
| `src/world/ending/ending_stage.gd` | 場面を裏で読み、暗い間に全部 1 度描き、時刻に合わせて画と合図を進める |
| `src/world/ending/ending_set.gd`・`sets/*.tscn` | 場面 1 つ。区域の地形をそのまま使い、映る部屋だけを残す |

## 1. 結末を 1 つ足す（END-1b）

1. `data/endings.json` に `"silence": { … }` を足す。**コードは変えない。** 場面は `sets` に書いた物だけが読まれる。
2. 沈黙の始まりは `"starts": -3.0`、曲の層は `"layer": 1`（大鐘の代わりに声）。層は時計が曲の前に入れる。0.0 秒の合図に大鐘を鳴らさない。
3. 使い回せる場面: `tower`（大鐘の間・大階段。張り出し `k` もある）、`beach`、`choir`、`town`、`sea`。同じ場面に別の人の組を足すなら、`Cast` の下に組を増やす（弔鐘の組は、画の `cast` に書かなければ描かれず、動かない）。
4. 新しい場面は `sets/<名前>.tscn` を作る（2 章）。大水路は `b_town` の部屋 `c`・`e`、納骨堂は `c_crypt` の `c`、岸の道は `a_shore` の `i` など。
5. 選ぶ物は、確認の板を開く時に `Game.prepare_ending(ID)`（裏で読み始める）、「進む」が返ったら `Game.play_ending(ID)` を呼ぶだけ。先に読ませないと、初めての起動では暗いままの時間が 4〜6 秒、ディスクが冷えていると 18 秒まで延びた。やめた時は何もしなくてよい（区域を離れる時に片付く）。操作を止める・音を消す・保存するのは `Game`。`PLAYING` か `SCRIPTED` の間だけ効く。

### 表の書き方

- `shots`: `{ "at", "set", "cast": [組…], "air", "eye", "eye_to", "look", "look_to", "fov", "dip" }`。次の画の始まりまで続き、カメラは `eye` → `eye_to` へ一定の速さで動く。`dip` は [前に暗くなる秒, 始まって明ける秒]。書かなければ切り替え。同じ場面・同じ組が続く間、人の動きは途切れない。
- `cues`: `[秒, 種類, 名前, 値…]`。

| 種類 | 値 | 例 |
|---|---|---|
| `sfx` | 音の ID、大きさ dB | `[-3.0, "sfx", "amb_rope"]` |
| `fx` | 効果の ID、x、y、z、大きさ | `[0.0, "fx", "rubble", 0, 29, -57, 2]` |
| `feel` | 手応えの ID（振動だけ） | `[0.0, "feel", "toll_bell"]` |
| `call` | `場面/物の道`、関数、値… | `[7.5, "call", "town/Cast/Watch/Bearer", "gaze", -2, 70, -190]` |

- `texts`・`credits`: `{ "at", "each", "keys" }`。1 枚ずつ `each` 秒。制作の表示の 1 枚目だけ題の大きさ、2 行の物は「役／名前」。

## 2. 場面を 1 つ足す

```text
<名前> (EndingSet)      rooms 残す部屋・wide 遠くから全体を見る・far 遠景・haze
├─ Geometry             区域の <名前>_geometry.scn（部屋の名前は区域の表と同じ。座標もワールドのまま）
├─ Cast/<組>/           EndingActor と小物。画の cast に書いた組だけが見えて動く
└─ Airs/<名前>          EndingAir。environment と、その時だけの灯
```

- `EndingActor`: `character`・`model`（.glb。裏で読むために必ず書く）・`clip`・`from`・`rate`・`still`（姿勢で止める）・`hidden_parts`・`color`・`lantern`。合図で呼べる物は `ease_rate`（ループを止める）・`gaze`（首を向ける）・`dim`（提灯）。1 回の動きは画の時刻に合わせ続ける。
- 途中で初めて出る物（降る塩など）は、`warm_up()` と `cool_down()` を持たせると、暗い間に 1 度描かれる。持たせないと、出た瞬間に 40〜60 ms 止まる。
- 子の `_ready` は親より先に動く。鐘や体の骨を使う小物は、`owner.ready` か `get_parent().ready` を待つ（手本 `ending_rope.gd`・`ending_chest_glow.gd`）。
- 大鐘は `GreatBell`（`src/world/objects/`）。結末では `toll()` を呼ばない（煙が鐘の口を隠す）。`expect_toll(秒)` → 鳴る時に `forget_toll()`。

## 3. 止める・飛ばす・続き

| 出来事 | 起きること |
|---|---|
| 決定の長押し 1.0 秒 | 1 秒で暗くして、曲も消し、保存して題へ |
| Start・Esc | 曲も場面もその場で止まる。もう一度押すか決定で続く |
| コントローラーが外れた・窓を離れた | 止まる。つなぎ直して答えるか、戻ると続く |
| 途中で落ちた・強制終了 | 始めに保存してあるので、続きは下と同じ |

**続きから**: 結末を始めると印 `d.ending.resume` と `d.ending.<ID>` が立つ。`resume` が立っている間、続きと復帰は最後の灯鐘でなく大鐘の間の前（`d_tower` の印 `ending_resume`）から始まる。灯鐘で休むか渡ると下りる。沈王は倒れたままなので、もう 1 つの結末も選べる。

## 4. 大鐘楼への置き方（WLD-15b）

- `Markers` に **`ending_resume`** を足す: 大階段の上 (0, 21, −41)、向き 0（北の大鐘を見る）。無い間は `read_stairs` (3, 21, −41) に立つ。
- 選ぶ物の位置は今ある印 `ending_knell`・`ending_silence`。綱は沈王を倒した後に `GreatBell` が下ろす。
- 結末の場面は `d_tower_geometry.scn` の部屋 `h`・`i`・`j`・`k` をそのまま使う。部屋の名前や床の高さを変えたら、`sets/tower.tscn` と表のカメラも直す。`a_shore` の `b`・`c`、`b_town` の全部、`c_crypt` の `e`・`f` も同じ。
- 眠る巡礼のために、`tower.tscn` は大階段の上の段に柱を 1 本足している（本番の部屋には無い）。

## 5. 確かめ方

`EndingScreen.seek(秒)` で途中へ跳べる（合図は、その画の始めから出し直す）。撮影・通し・飛ばすの確認の場面は `docs/screenshots/end1a/scripts/`（Git に入らない）。検証用の部屋からでも `Game.play_ending` は動く（枠が無いので書かない）。
