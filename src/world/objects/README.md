# 世界の物の置き方（灯鐘・三つの鐘・響き溜まり・落下死・扉・拾い物・壊れる壁・塩の柱・霧の壁・昇降機）

区域の担当は、`.tscn` をそのまま置き、下の値だけを書く。約束（署名）は [architecture.md](../../../docs/design/architecture.md) 4.7・5.9、数と場所は [world.md](../../../docs/design/world.md)。動いている見本は `--level=test_room`（鐘・扉・拾い物）、`--level=sample_lift`（昇降機・斬ると割れる石板・霧の壁）、`--level=a_shore`（全部の組み合わせ）。

| 物 | 置く所 | 書く値 | 向きと広さ |
|---|---|---|---|
| `rest_bell.tscn` 灯鐘 | `Interactables` | `bell_id`（`data/regions.json` の `bells` の ID） | 原点は床。+Z が使う人の側。復帰と移動では手前 2.2 m に、鐘を向いて立つ。手前 3 m・左右 1.5 m を平らに空ける。休む間のカメラは斜め前 4.5 m（`rest_view.gd`）なので、正面から左右どちらか 58 度の側も空いていると見え方がよい |
| `toll_bell.tscn` 三つの鐘 | `Interactables` | `flag_id`（`a.bell.rung`・`b.bell.rung`・`c.bell.rung`）。頭の文字で、胴の印・音・知らせが決まる | 立つ所は手前 3.075 m。案内は、正面の側の半円（半径 4.2 m）ならどこでも出て、離れた所や脚の陰から使うと、正面へ歩いて回ってから打つ（歩く間は攻撃を受け、受けたら中断する）。手前 4 m・左右 2.7 m を平らに空ける |
| `echo_pool.tscn` 響き溜まり | **置かない** | — | `LevelRoot` が `GameState` のとおりに出し入れする |
| `kill_zone.gd` 落下死の領域 | `Zones` に `Area3D` を置いて付け、`CollisionShape3D` を子に置く | 深い水なら `water` を入れ、`water_y` に水面の高さ | **上の面は、落ちる縁の 1.5 m ほど下**。水なら水面の下 6 m まで含める。立てる床を入れない |

| `door_2.tscn`・`door_4.tscn` 扉 | `Interactables`。口（`arch_2`・`arch_4`）と同じ原点 | 下の「扉」 | 閂と、押す人の側が +Z。開く葉の先は、口から奥へ 1.9 m |
| `locked_note.gd` 開かない理由の文 | `Interactables` に `Area3D` を置いて付ける | `text_key`、`until_flags`（全部立ったら無くなる）、`counts_flags`（立った数で文を替える） | 読む人の側が +Z。壁や板の面から 0.25 m 手前に置く（中に入れると選べない） |
| `inscription.tscn` 床の碑文 | `Interactables` | `flag_id`（`a.read.move` など。story.md 5 章）と、区域の材質 `kit`。割れた版は `cracked` | 原点は床。1.2 × 0.8 m で、当たりは無い。踏むか 1.3 m まで近づくと読める。文は `ui.json` の、印と同じ名前のキー（全区域ぶん入っている） |
| `pickup.tscn` 拾い物 | `Interactables` | `item_id`・`count`・`flag_id` | 原点は、立てる床。**台の上の物は、原点を台の手前の床に置き、`look_offset` で光だけを台へ上げる**（手本 `a_shore` の `PickupVessel01`） |
| `break_wall.tscn` 壊れる壁・石板 | `Props/<部屋>`。口（`arch_2`）と同じ原点 | `flag_id`、`fragile`、`kit`（区域の材質） | どちらの側からでも壊せる |
| `salt_pillar.tscn` 折れる塩の柱 | `Props/<部屋>`。原点は床 | `look`（a・b）、`hang`、`kit`（区域の材質） | 向きは自由。下の「塩の柱」 |
| `fog_gate.tscn` 霧の壁 | `Interactables` | `flag_id`（ボスを倒した印）、`passable`、`wide`（幅 8 m） | 外が +Z、闘技場の中が −Z。前後 1.5 m を平らに空ける |
| `first_look.gd` 出た時の見せ方 | 近道の扉と同じ場面に `Node3D` で | `flag_id`（扉の印）、`target`（見せたい物の場所）、`max_turn` | 外が +Z。初めて開けて出た時の 1 回だけ、カメラがその向きへ回る（手本 `gates/g2.tscn`） |
| `gate_reveal.gd` 鐘で開く門を見せる | `Zones` に `Camera3D` で。置いた位置と向きが画になる | `flag_id`（鐘の印）、`gate`（同じ区域の `RegionGate`）、`seconds` | 門は、その後ずっと開けたまま。敵に追われている間は画を替えない（手本 `b_town` の `WaterGateView`） |
| `shown_item.gd` 見えている品 | `Interactables` に `Node3D` で | `part`（品の .glb）、`flag_id`（隣の `Pickup` と同じ印） | 台に刺した武器など。拾うと消える（手本 `b_town` の `CleaverShown`） |
| `sound_spot.gd` 鳴り続ける物 | `Props/<部屋>` に `Marker3D` で | `sound`、`wait`（間の秒）、`breath`（間が伸び縮みする 1 回りの秒）、`bells`（鳴ると揺れる小鐘） | 手本 `b_town` の `ClockTick`・`ShrineBells` |
| `lift.tscn` 昇降機 | `Props`。原点は下の階の床の真ん中 | 下の「昇降機」 | — |

- 灯鐘と同じ ID の `Markers` は、`RestBell` を置いたら要らない（`RestBell` が先に使われる）。
- 灯鐘は光源（影つき、14 m）を持つ。部屋の側で暖色の光を足さない。45 m より遠くでは光源を消し、にじみだけが残る。
- ナビは物の当たりを見ない。敵のいる部屋に三つの鐘を置くときは、部屋の表の側で、鐘の所（半径 1.6 m）のナビを抜く。
- 落下死の領域で、カメラは下りるのをやめ、縁を越えて真上近くから見下ろす。領域が深すぎると、カメラも深くまで付いていく。
- 効果は部品が自分で出す（拾い物と響き溜まりは胸の小鐘の光、手で開ける扉は初めの 1 回だけ塩と砂、灯鐘は塩と水滴）。区域の側で足さない。
- 三つの鐘を打っても、敵は眠りもひるみもしない（一つだけでは誰も眠らない。story.md 1.1）。2 度目からは、鳴って揺れるだけ。

## 扉

1 つの部品を、選ぶ値で 4 通りに使う。一度開くと印が立ち、閉じない。

| 使い方 | 選ぶ値 | 開かない側 | 例 |
|---|---|---|---|
| 押す扉 | `flag_id` だけ | なし（表からも裏からも） | A-a の戸 |
| 片側の扉 | `open_side_only` | 裏で「こちらからは開かない」 | C-g の扉、B-m の隠し戸 |
| 閂の扉（近道） | `open_side_only`・`bolted` | 同じ。閂が見える | A-m の門 |
| 鐘の門 | `needs`（印。全部立つと開く）・`locked_text` | 調べると文が出るだけ | 境の通路 G1・G3・G5 |

- 境の通路の端の扉は、`RegionGateDoor` と並べて `door.gd` の `Area3D` を置き、`gate_door` にその扉を選ぶ。`part` は要らない。印が立つと `RegionGate` が開ける。手本は `gates/g2.tscn`（押す側）・`g5.tscn`（鐘の門）。
- 鐘の印は `bell_marks.gd`。大扉は中の印 3 つを、ほかの門は `letter` の印 1 つを灯す。
- **敵の道**: 扉と壊れる壁の所は、部屋の表の `cuts` でナビを切る（`src/world/levels/README.md`）。開くと、扉が自分の床に道を足す。切り忘れると、閉じた扉へ敵が歩き続ける。
- 開いた葉には当たりが無い（主人公も敵も挟まれず、引っかからない）。カメラとの間に入った葉は、`SeeThrough` が薄く透けさせる。ほかの動く板にも `SeeThrough.watch(メッシュ)` で付けられる。

## 壊れる壁

- `fragile` が false なら、響撃だけで壊れる。鐘技の側は、`enemy_hurt` の `Hurtbox` へ `move_id` が `art_shockwave` の `HitData` を渡すか、`take_shockwave(撃った人の位置)` を呼ぶ。武器で叩くと鈍い音がするだけ。
- true なら、斬る・回避やダッシュで突っ込む・響撃のどれでも割れる。歩き・ふつうの走りでは割れない。
- 部屋の表の `parts` に `wall_crack_2` を書かない（壊せない壁が重なる）。

## 塩の柱（イゼルの聖堂 C-k）

イゼルの突進が当たると折れる。塩片・塩柱・塩の輪を防ぐ。休息・復帰で戻り、保存はしない。見本は `--level=sample_boss`。

- 場所は world.md 11 章（中心から 9 m、15・75・135・195・255・315 度）。`look` は a と b を混ぜる。
- **部屋の表の `parts` に `salt_pillar` を書かない**（折れない柱が重なる）。代わりに **`cuts` へ、柱の中心から ±0.6 m の箱を書く**（手本 `sample_arena_rooms.json`）。立っている間、敵の道は柱を避け、折れると柱が自分で道を足す。
- `hang` は天井 9 m へ継ぐ塩で、折れても残る。聖堂では入れたまま、天井の無い場では切る。
- 折る側は `is_rammed(体の位置, 進む向き, 体の半径と余裕)` で調べ、`shatter(向き)` を呼ぶ。折れると `broken` が出る。根元の当たりは高さ 0.3 m の緩い台、破片に当たりは無い。
- 破片の位置は `assets/world/parts.json` の `shards` の写し。部品を作り直したら、`salt_pillar.gd` の `SHARDS` も直す。

## 霧の壁（ボスの闘技場が使う関数）

| 名前 | いつ |
|---|---|
| シグナル `entered(player)`・`left(player)` | 触れて通り抜け、壁から 0.6 m 離れた時。外 → 中が `entered` |
| `seal()` | 戦いの始まり。濃くなり、触れても通れない |
| `unseal()` | 主人公が倒れた時。また入れる |
| `dissolve()` | 倒した時。すぐ通れて、3 秒で消える。**印は闘技場が立てる**（次からは始めから無い） |
| `is_sealed()`・`is_gone()` | — |

戦いの間、カメラが霧の外へ出ると、霧は透ける（主人公が霧を背にすると、濃い霧で何も見えなくなるため）。

出口の霧は `passable` を false にする（`BossArena` の `exit_gate` に入れれば、闘技場が切る）。通り抜ける間も攻撃は当たる（D-020）。止められても霧の中で動けなくはならない。

## 昇降機

| 値 | 意味 |
|---|---|
| `rise` | 上の階までの高さ m |
| `home_top` | 休息・復帰で待つ階（B-p は上、D-g は下）。人が乗っていれば動かない |
| `entry_bottom`・`entry_top` | 乗り口の向き 度。0 = +Z、90 = +X、180 = −Z、270 = −X |
| `shift_bottom`・`shift_top` | 縁に沿ったずれ −1・0・1 m。外を向いて左が +（+Z の口なら +X、−Z の口なら −X） |
| `call_side` | 階の梃子を置く側。1 か −1 |
| `flag_id` | 近道 6。床の梃子を上で引くまで上で待ち、下では `locked_text` の文が出る |

- 階の梃子は、乗り口の中心から横へ 1.75 m。乗り口の外の部屋は、その側を幅 4 m より広くする（4 m ちょうどだと、梃子が壁に埋まって選べない）。
- 乗り口には、門と両脇の柵で幅 4 m を塞ぐ物が付く。区域の口は、乗り口の中心に合わせて幅 4 m で空ける。
- 床の厚みは 0.46 m。下の階は、床の所を抜いて（部屋の `floor` を `none`）、0.5 m より下に底を作る。
- 床は 5.94 m 四方で、部屋の壁の芯が 6 m だと、縁が壁へ 0.2 m 入る。見た目だけの重なり。
- 下りる途中で床の下に人がいれば、止まって上へ戻る。

**作りの部品**: `world_part.gd` 部品を置く・当たりを付ける・敵の道を足す補助、`lever.gd` 梃子、 `pendulum.gd` 吊った物の揺れ、`bell_light.gd` 光の強さ、`bell_wave.gd` 床と壁を伝う光の輪（見た目だけ。当たりは無い）。
