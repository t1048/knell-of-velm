# 世界の物の置き方（灯鐘・三つの鐘・響き溜まり・落下死）

区域の担当は、`.tscn` をそのまま置き、下の値だけを書く。約束（署名）は [architecture.md](../../../docs/design/architecture.md) 4.7・5.9、数と場所は [world.md](../../../docs/design/world.md)。動いている見本は `src/main/test_room.tscn`（`--level=test_room`）。

| 物 | 置く所 | 書く値 | 向きと広さ |
|---|---|---|---|
| `rest_bell.tscn` 灯鐘 | `Interactables` | `bell_id`（`data/regions.json` の `bells` の ID） | 原点は床。+Z が使う人の側。復帰と移動では手前 2.2 m に、鐘を向いて立つ。手前 3 m・左右 1.5 m を平らに空ける |
| `toll_bell.tscn` 三つの鐘 | `Interactables` | `flag_id`（`a.bell.rung`・`b.bell.rung`・`c.bell.rung`）。頭の文字で、胴の印・音・知らせが決まる | 立つ所は手前 3.075 m。手前 4 m・左右 2 m を平らに空ける |
| `echo_pool.tscn` 響き溜まり | **置かない** | — | `LevelRoot` が `GameState` のとおりに出し入れする |
| `kill_zone.gd` 落下死の領域 | `Zones` に `Area3D` を置いて付け、`CollisionShape3D` を子に置く | 深い水なら `water` を入れ、`water_y` に水面の高さ | **上の面は、落ちる縁の 1.5 m ほど下**。水なら水面の下 6 m まで含める。立てる床を入れない |

- 灯鐘と同じ ID の `Markers` は、`RestBell` を置いたら要らない（`RestBell` が先に使われる）。
- 灯鐘は光源（影つき、14 m）を持つ。部屋の側で暖色の光を足さない。45 m より遠くでは光源を消し、にじみだけが残る。
- ナビは物の当たりを見ない。敵のいる部屋に三つの鐘を置くときは、部屋の表の側で、鐘の所（半径 1.6 m）のナビを抜く。
- 落下死の領域で、カメラは下りるのをやめ、縁を越えて真上近くから見下ろす。領域が深すぎると、カメラも深くまで付いていく。
- 三つの鐘を打っても、敵は眠りもひるみもしない（一つだけでは誰も眠らない。story.md 1.1）。2 度目からは、鳴って揺れるだけ。

**作りの部品**: `pendulum.gd` 吊った物の揺れ、`bell_light.gd` 光の強さ、`bell_wave.gd` 床と壁を伝う光の輪（見た目だけ。当たりは無い）。
