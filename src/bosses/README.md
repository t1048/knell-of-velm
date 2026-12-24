# ボスの作り方

ボス 1 体は「データ + シーン 1 つ + そのボスだけの技のコード」でできる。戦いの始まりと終わり・段階・技の選び方・合図・体力の棒は、ここの部品が受け持つ。約束（署名）は [architecture.md](../../docs/design/architecture.md) 5.3、数値と規則は [combat.md](../../docs/design/combat.md) 14 章。

手本はガルム（`garum/`。弾と水）とイゼル（`izel/`。両手の刃、何度も進む突進、像を残す撃破）、沈王（`oldren/`。体力を持つ 2 段階、離れる相手への技の選び方、体が残る撃破）。石の床で試す場は `'--' --level=sample_boss`。`--boss=garum` を足すとボスを選べる（書かなければイゼル。沈王 `--boss=oldren` の時は、塩の柱が無くなって大鐘が吊られ、体が残る。最後のボスができたら、フォルダと `data/regions.json` の行を消す）。

| ファイル | 受け持ち |
|---|---|
| `boss.tscn`・`boss_base.gd` | ボスの体。段階、受け流し、防げない技の合図、場の外へ出ないこと |
| `boss_brain.gd`・`states/` | 技の選び方、間合いの取り方。`states/boss_attack.gd` は技の途中の前進と向き直り（下の「突進」） |
| `boss_arena.gd` | 闘技場。霧・登場・開始・敗北・撃破・相打ち・印・残響 |
| `states/boss_reel.gd` | 物に激しくぶつかった後の、短いよろけ。使うボスだけが、シーンの `StateMachine` に `reel` の名前で足し、`BossBase.REEL` へ移す（手本 `izel_moves.gd` の `_reel`） |
| `boss_scene_player.gd` | 演出（カメラと合図） |
| `boss_glow.gd` | 武器の一部を赤橙に光らせる |
| `src/ui/hud/boss_bar.gd`・`skip_hint.gd` | 体力の棒・演出を飛ばす印 |

## 1 体足す手順（例 `garum`）

1. **技とクリップ**: `data/moves/garum.json`。CHR の行が作る。`idle`・`walk_f`・`run_f`・`stagger`・`crit_victim_front`・`death` は必ず要る。`strafe_l`・`strafe_r` があれば、間合いを保つ間に横へ歩く。`hit_light` は要らない（ひるまない）。
2. **`data/bosses.json`** の行。キーは [data/README.md](../../data/README.md) の `BossData`。`rules`（相手の動きへの答え）と `intro`・`defeat`（演出）は下の章。
3. **シーン** `src/bosses/garum/garum.tscn`。`boss.tscn` を継いだシーンにする。手本は `garum/garum.tscn`。足すのは:
   - 根の `actor_id` と `lock_height`。
   - `Collision` と `Hurtbox/Shape` の形。`Collision` のカプセルの半径が、場の縁で止まる位置にもなる。
   - `Hitboxes` の下に、技の `hitbox` と同じ名前の `Hitbox`。
   - 光らせる物があれば、`Glow` の名前で `BossGlow` を置き、`materials` に素材の名前（`<ID>_clips.json` の `glow`）を入れる。いつ光るかは書かなくてよい。
4. **固有の技** `garum_moves.gd`。`BossBase` を継いで、シーンの根に付ける。
   - 弾・輪・波は、判定の開始と終わりが同じ技にして、`get_combat().fired(move, index, hit)` で出す。輪は `RingWave`（`src/fx/ring_wave.gd`）。
   - 出した物は必ず `add_to_group(BossBase.SHOT_GROUP)`。段階の変わり目と撃破で消える。
   - まっすぐ飛ぶ物の手本は `garum/water_arc.gd`（柱で防げる・無敵で抜けられる）。水しぶきと水の輪は `garum/garum_water.gd`。
   - 判定に時間の幅がある輪は、`hitbox` を書かない。`fired` が判定の始まりに出て、光は判定の終わりまで続く（手本はイゼルの `salt_ring`）。
   - 体が消えるときに足す物は `begin_vanish(秒)`。消える秒と沈む深さは `vanish_time`・`vanish_sink`（既定 2.2 秒・0.35 m）。
   - 演出の合図のうち、下の表に無い名前は `play_cue(名前, 値)` に来る。使うなら上書きする。
5. **撃破の知らせ**: `data/text/ui.json` に `banner_boss_garum`。
6. **置く**: 区域の `Zones` に下の「闘技場」。

## 闘技場を置く

`Zones` に `Node3D` を足し、`boss_arena.gd` を付ける。**原点は、場の中心の床の高さ**。

| 値 | 中身 |
|---|---|
| `boss_id`・`defeat_flag` | `garum`・`a.boss.garum` |
| `entry_gate`・`exit_gate` | `Interactables` の `FogGate`。`exit_gate` は、置くだけで通れなくなる（`passable` は闘技場が切る） |
| `player_start` | 登場の間に歩いて行く所の印。−Z がボスの向き |
| `boss_start` | ボスの立つ所の印。−Z が前 |
| `radius` | 場の半径 m。ボスはこの円から出ない |
| `fence` | 戦いの間だけ、縁を見えない壁で囲む。主人公も出られない。胸壁や、円でない部屋で入れる |
| `keeps_corpse` | 倒した体を残すか。残すと、入り直しても倒れた姿で居る |
| `relic` | 体が消えた所に残す物（場面） |

| | ガルム | イゼル | オルドレン |
|---|---|---|---|
| 原点・`radius` | (23, −0.6, 69)・13 | (−22, −12, 50)・14 | (0, 21, −57)・15 |
| `fence` | いいえ（岩と舟で塞いである） | いいえ | はい |
| `keeps_corpse`・`relic` | いいえ・なし（水に崩れる） | いいえ・`izel/izel_statue.tscn`（部品 `statue_choir` の 13 人目） | はい・なし（結末の画面に映る） |

- 場にはナビの面が要る。柱の所は、部屋の表の部品が抜く。
- 敵の場面は、区域を読むときに一緒に読まれる（`LevelRoot.get_actor_scenes`）。
- `EnemySpawn` でボスを置かない。`BossArena` が置く。

## 流れ

| 場面 | 起きること |
|---|---|
| 待つ | ボスは登場の始まりの姿で止まる。攻撃もロックオンも受け付けない。気づかない |
| 入る | 霧が閉じる → 登場（操作は止まり、主人公は `player_start` へ歩く）→ `boss_started` |
| 2 回目から | 登場なし。構えたボスと、すぐ始まる。覚えるのはゲームを閉じるまで |
| 倒れた | `boss_ended(false)`。ボスは技を振り終えて、始めの場所へ歩いて戻る。体力と霧が戻るのは、暗転の中の `reset()` |
| 倒した | 同じフレームで印・残響・`boss_ended(true)`（保存が続く）→ 撃破の演出（操作は奪わない）→ 霧が両方消える |
| 相打ち | 撃破になる。残響は手元に入り、霧は復帰した時に消えている |

- 演出は、決定の長押し 0.8 秒で飛ばせる。
- 段階の変わり目の `scene` は、初めて見る時だけ操作を止める（主人公は、ボスから 3 m の所まで下がって見る）。2 回目からは、動ける間にボスだけが変わる（ボスはその間、攻撃を受けない）。
- ボスは落ちても、場の外へ出ても死なない。始めの場所へ戻る。

## 段階（`phases`）

| 書き方 | 始まり | 体力の棒 |
|---|---|---|
| `health` と `poise` | 前の段階の体力が尽きた時。1 発でどれだけ減らしても、飛び越えない | 割れて、中央から満ち直す。使い切った数だけ小さな鐘が下に出る |
| `start_below` 0.5 | 前の段階の体力が半分以下になった時。体力は続き | その位置に、始めから刻みが出る |

`clip` を書くと、その動きの間は攻撃を受けない（`clip_from` で途中から始められる）。速さ・向き直り・間合い・カメラの距離は、書いた物だけが変わる。技を 1 つ足すだけなら、段階でなく `unlock_below` を使う。

## 技の選び方

次の順で決まる。前の技が終わると `wait` 秒待つ。

1. **答え（`rules`）**: 条件がそろうと、待ちを飛ばす（前の技の終わりから 0.25 秒は空ける）。
2. **抽選**: 今の間合いで届く技から、重み（段階の `weights`、無ければ技の `weight_ai`）で引く。直前の技は `repeat_weight`（0.4）倍、2 つ前は 0.7 倍。**同じ技は 2 回まで**（ほかに届く技が無いときだけ、1.3 秒空けてまた出す。何もしなくならないように）。
3. 届く技が無ければ、どれかを決めて寄る。1.5 秒で出せなければ（`close` の答えは 0.8 秒、`far` は 4 秒）選び直す。阻まれて 0.8 秒進めなければ、抽選に出る技のうち、いちばん長い物をその場で出す。

`weights` を 0 にした技は抽選に出ず、答えでだけ出る。**答えの技も、その段階の `moves` に入れる。**

| `on` | 条件 | 使う値 |
|---|---|---|
| `far` | `distance` m より離れて `hold` 秒 | 寄りながら出す |
| `close` | `distance` m より近くに `hold` 秒 | 同上。少し離れても、続いた秒は 1 秒に 2 秒ずつしか減らない。主人公がよろけている間は数えない |
| `behind` | `distance` m より近く、正面から `angle` 度より外に `hold` 秒 | 今届く技だけ |
| `chain` | `after_move` を振り終えた | 今届く技だけ。止められたときは出さない |
| `drink` | 澄み水を飲み始めた | 書かなくても、`punish_chance`・`punish_delay` で全部のボスに付く |

どれも `moves`・`chance`・`below`（段階の体力の割合）・`phase`・`rest`（次に使うまでの秒）を付けられる。

そのボスだけの事情で重みを変えるなら、`weigh_move(技, 重み)` を上書きする（抽選・答え・阻まれた時のどれにも効く。0 を返した技は、どの道からも選ばれない。答えの技のうち、今届く物が全部 0 なら、寄れば届く物から選ぶ）。手本はイゼルの、柱に隠れた相手への突進と、沈王の、離れる相手への跳び込み。

調べるときは `BossBrain.move_started(技, 決め方)` を聞く。決め方は `pick`・`far`・`close`・`behind`・`drink`・`chain`・`blocked`。

## 演出（`intro`・`defeat`・段階の `scene`）

```json
"intro": {
  "clip": "intro", "seconds": 5.0, "camera_until": 4.5, "blend_out": 0.7,
  "shots": [
    { "at": 0.0, "eye": [1.6, 0.9, 12.0], "eye_to": [1.2, 0.8, 10.4], "look": [0.2, 2.4, 0.0], "fov": 40 },
    { "at": 1.1, "eye": [3.2, 0.5, 5.0], "look": [0.2, 1.1, 0.4], "fov": 46 }
  ],
  "cues": [[1.4, "fx", "splash,2.4"], [1.4, "shake", "0.35,0.35"]]
}
```

- 点は `[右, 上, 前]` m。`of` の足元から測る: `boss`（前 = ボスの正面）、`player`（前 = 主人公の正面）、`arena`（場の中心の床から、前 = ボスの側。大鐘など、場の真ん中の物を撮る）、`view`（ボスから、前 = 始まりのカメラの側。撃破に使う）。`player` だけは、その `shot` の始まりで測り直す（登場の間は歩いているため）。
- `eye_to`・`look_to` を書くと、次の `shot` までゆっくり動く。前の `eye_to`・`look_to`・`fov` と同じ値で次を始めれば、切れ目なくつながる（手本は沈王の登場。3 本で、床の輪から大鐘の口まで見上げる）。`blend` が 0 なら切り替わる。間に壁があれば、手前へ寄る。
- 登場の `seconds` は、`clip` の長さに合わせる。
- **音は、クリップの `events` に書いた物が鳴る。** `cues` に同じ音を書かない。

| 合図 | 値 |
|---|---|
| `sfx`・`sfx_player` | 音の ID。ボスから・主人公の胸から |
| `shake` | `強さ,秒` |
| `fx` | `効果の ID,大きさ`。ボスの足元 |
| `banner` | 撃破の知らせ |
| `open` | 霧が消える |
| `vanish` | 体が消え始める（`keeps_corpse` が false のとき）。書かなければ、演出の終わりから |

## 沈王の足す所（`oldren/oldren_moves.gd`）

| ファイル | 受け持ち |
|---|---|
| `oldren_moves.gd` | 技の選び方、粉と揺れ、合図を下の部品へ渡す |
| `oldren_look.gd` | 布がほどける、胸の舌の光。防げない技の合図の間は、赤橙と混ざらないよう光を落とす |
| `oldren_toll.gd` | 大鐘の輪と響き割りの輪。床の合図・大鐘の振り・輪の時刻をそろえる |
| `toll_floor.gd`・`.gdshader` | 床の合図。`everywhere` が true なら一面へ走る縞、false なら端に線 |
| `oldren_warm_up.gd` | 初めて出る時に止まらないよう、先に描いておく |

- **大鐘は、区域に置いた `GreatBell`**（[src/world/objects/README.md](../world/objects/README.md)「大鐘」）。王が、場の中にある物をグループで探す。真下が `BossArena` の原点になるように置く。無ければ、輪は王の足元から出て、ほかは同じに動く。
- **時刻は技の時計で数える。** 王は打たれると止まるので、輪が出るまでの残りを毎刻み大鐘へ渡す（`expect_toll`）。タイマーで数えると、音・揺れ・輪がずれる。
- 変わり目を飛ばすか終わると `_finish_change` が、休息・復帰では `reset_to_spawn` が、布・光・楔・鐘をまとめて決まった姿にする。変わる物を足したら、両方と `lie_dead` に書く。
- シェーダーは `OldrenToll._held` が持ち続ける。離すと捨てられ、次に出る時に約 90 ms 止まる（先に描いておくだけでは足りない）。
- 床の粉と揺れは `data/feel.json` の `king_step`・`king_knee`・`king_hilt`・`king_land`。
- 技の選び方の値は `special` の `walk_in`・`flee_speed`・`leap_from`・`near_toll`・`flee_toll`。輪は `toll_*`・`slam_ring_*`。規則は combat.md 14 章。

## 突進（`states/boss_attack.gd`）

| 書く所 | 値 | 意味 |
|---|---|---|
| 技の `lunge` | `[開始, 終了, 距離]` | 1 回目の前進 |
| 技の `events` の `dash` | `"距離 m,秒"` | 2 回目からの前進 |
| 技の `events` の `aim` | `on`・`off` | 技の途中で向き直ってよい間 |
| `bosses.json` の `special` の `charge_keep` | m | 突進（前進 3 m 以上）が、進む線の上の相手の手前で止まる距離。体の中心どうし。書かなければ、敵と同じ止まり方（0.75 m） |
| 同じく `aim_turn` | 度/秒 | `aim` の間の速さ。書かなければ `turn_speed` |

- `charge_keep` は、体の半径の和（主人公は 0.35 m）より大きく、刃が前を通る所より近くにする。イゼルは 0.8〜1.4 m のどれでも当たった。
- どれも書いていないボス（ガルム）は、敵の技と同じに動く。
- 突進で進んでいる刻みかは、`boss_attack.gd` の `is_rushing()` で分かる。

## イゼルの塩（`izel/`。BOS-3b）

| ファイル | 受け持ち |
|---|---|
| `izel_salt.gd` | いつ何を出すか、止められた時の片付け |
| `salt_spikes.gd` | ひびと走る塩柱。列の幅のどこかが柱に掛かれば、そこで止まる。`lay` → `launch`、出す前に止められたら `cancel` |
| `salt_floor.gd` | 塩の輪の前触れ（床の色）。輪そのものは共用の `RingWave` |
| `salt_shard.gd` | 浮く塩片。`hover` → `launch` |
| `salt_look.gd`・`.gdshader` 3 つ | 形と材質。画像は使わない |
| `salt_warm_up.gd` | 戦いの前に、塩の描き方を 1 度使っておく。初めての技で画面が止まらない（塩の輪で 120 → 13 ms） |
| `src/fx/salt_chips.gd` | 飛び散るかけら。粒の処理を使わず、描画 1 回で済む。柱も使う |

- 出した物は全部 `SHOT_GROUP`。新しい描き方を足したら、`salt_warm_up.gd` にも足す。
- 折れる柱は、背景の部品 [`salt_pillar.tscn`](../world/objects/README.md)。

## 防げない技・受け流せる技の合図

`guardable` と `parryable` の値だけで決まる。`events` には書かない。

- 防げない判定: 予備動作の始まり（2 撃目以降なら前の判定の終わり）に `Fx.warn_flash`（光と唸り）。`Glow` があれば、判定が終わるまで武器が光る。
- 受け流せる判定: 0.30 秒前に `cue_parry`。判定ごと。
