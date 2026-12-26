# data/ のキーの一覧

`data/` の JSON の行と、`src/core/data/` の型の対応表。**キーの名前 = 型のフィールドの名前。** 片方を変えたら、もう片方とこの表を同じ依頼で直す。知らないキーと、欠けた必須キーは `push_error` になる。

行を足すだけなら、下の「ファイルの形」と「行の足し方」を読めば足りる。その後ろはキーの辞書。

- 技の時刻（`data/moves/<ID>.json`）のキーは [全体設計 9.2](../docs/design/architecture.md)。値の正本は [combat.md](../docs/design/combat.md)。
- 行の ID は表のキーに書き、行の中には書かない。
- 割合は 0〜1、角度は**正面からの片側の度**（正面 120 度 = 60）、時間は秒、距離は m。
- 「既定」がある行は省略できる。
- JSON には注釈を書けない。値の理由は combat.md に書く。

## ファイルの形

どのファイルも `{ "format": 1, "<表の名前>": … }`。

| ファイル | 表の名前 | 中身 | 型 |
|---|---|---|---|
| `player.json` | `player`、`interactions` | 主人公 1 人の値、物の使い方の ID → 行 | `PlayerTuning`、`InteractData` |
| `camera.json` | `camera` | カメラとロックオンの値 | `CameraTuning` |
| `feel.json` | `feel` | 手応えの種類 → 行 | `FeelData` |
| `growth.json` | `growth` | 成長の係数 | `GrowthData` |
| `weapons.json` | `weapons`、`shields` | ID → 行 | `WeaponData`、`ShieldData` |
| `bell_arts.json` | `arts` | ID → 行 | `BellArtData` |
| `enemies.json` | `common`、`enemies` | 全部の敵に共通の値、ID → 行 | `EnemyTuning`、`EnemyData` |
| `bosses.json` | `bosses` | ID → 行 | `BossData` |
| `regions.json` | `regions` | ID → 行 | `RegionData` |
| `sounds.json`、`music.json`（まだ無い）、`audio_mix.json` | `sounds`／`music`・`ambience`／`mix`・`rooms` | 音。キーは [音の設計](../docs/design/audio.md) 7 章と `src/audio/*_data.gd` | `SoundData`、`MusicData`・`AmbienceData`、`MixData`・`RoomData` |
| `moves/<ID>.json` | `character`、`clips`、`moves`、`sway` | `character` はファイル名と同じ ID。`moves` と `sway` は省略できる | `MoveData` |
| `items.json` | `items` | ID → 行。武器 3・鐘技 1 の拾い物も入っている。画面に出す名前と説明は `weapons.json`・`bell_arts.json` と同じ文 | `ItemData` |
| `shop.json` | `shop` | `[{ "item": ID, "price": 整数, "stock": 整数 }, …]`。並びが画面の順 | 辞書 |
| `text/ui.json`、`text/notes.json` | `text`、`notes` | キー → 文。`{dodge}` はボタンの絵になる。碑文のキーは読んだ印と同じ（`a.read.move`）。2 つのファイルで同じキーは使えない | 文字 |
| `endings.json` | `endings` | 結末の ID → 秒の表。キーは [src/ui/ending/README.md](../src/ui/ending/README.md) | `EndingData` |
| `text/ending.json` | `text` | 結びの文と制作の表示。story.md 9.4〜9.6 の写し | 文字 |
| `text/dialogue.json` | `dialogue` | ID → 会話 1 つ `{ }`。下の「会話」 | 辞書 |
| `npcs.json` | `npcs` | 話せる人の ID → 行。キーは [src/npc/README.md](../src/npc/README.md) | `NpcData` |

「まだ無い」ファイルは、この形で作れば `DataDB` がそのまま読む。

## 会話（`text/dialogue.json`）

選び方は story.md 4.1、分岐の表は同 4.2。並びの順に意味がある（後ろの `stage` ほど進んだ段階）。

| キー | 意味 |
|---|---|
| `who` | 話す人。`npcs.json` の ID |
| `kind` | `first` 初対面、`stage` 段階、`aside` 小話、`repeat` 繰り返し（ほかの行の `repeats` から使う）、`lead` 前置き（選んだ会話の前に続けて出る） |
| `places` | 出る部屋。`["a_e"]` など。書かなければどこでも |
| `needs`・`unless` | 全部立っていれば出る印・1 つでも立っていれば出ない印 |
| `flag` | 聞き終えたら立てる印 |
| `repeats` | この段階で、交互に出す繰り返しの ID |
| `lines` | 文の並び。1 つが 1 回の送り。`\n` で改行し、34 字 × 3 行まで |

## 行の足し方

### 敵を 1 種足す（例 `tide_hound`）

1. **ID を決める。** 小文字と `_`。全体設計 6.3 の表に足す。
2. **combat.md 13 章**に、体力などの行と、技の表を足す（数値の正本はこちら）。
3. **`enemies.json`** の `enemies` に行を足す。近い敵の行を写して直すのが早い。必須は 8 つ:

   ```json
   "tide_hound": {
     "name": "潮の猟犬",
     "health": 150, "poise": 25, "height": 1.0, "echoes": 25,
     "walk_speed": 1.6, "run_speed": 4.4,
     "moves": ["atk_bite"]
   }
   ```

4. **`moves/tide_hound.json`** を新しく作る。`clips` に全クリップ（`idle`・`walk_f`・`run_f`・`stagger`・`death` などと攻撃）、`moves` に手順 3 で書いた技:

   ```json
   {
     "format": 1,
     "character": "tide_hound",
     "clips": {
       "idle": { "length": 2.8, "loop": true },
       "run_f": { "length": 0.75, "loop": true, "speed": 4.4 },
       "atk_bite": { "length": 1.3, "loop": false }
     },
     "moves": {
       "atk_bite": {
         "clip": "atk_bite", "active": [[0.55, 0.68]], "hitbox": "head",
         "track_until": 0.43, "lunge": [0.45, 0.68, 0.8],
         "damage": 55, "poise": 18, "guard_stamina": 18, "guardable": true, "parryable": true,
         "range": [0.0, 1.8], "angle": 40, "weight_ai": 1.0, "cooldown": 0.0
       }
     }
   }
   ```

5. **起動して確かめる**（下の「確かめ方」）。`誤り 0 件` で、「まだ無いファイル」に `data/moves/tide_hound.json` が出なければよい。
6. Blender の動きは同じ `moves/tide_hound.json` を読んで作る。シーンは次の 7 で作る。
7. **シーン** `src/enemies/tide_hound/tide_hound.tscn` は `src/enemies/enemy.tscn` を継いだシーンにする。手本は `risen_folk.tscn`。感知・移動・行動・被弾・死亡は何も書かなくてよい。足すのは:
   - 根の `actor_id`（ID）と `lock_height`（胸の高さ）。体の太さや高さが人と違えば、`Collision` と `Hurtbox/Shape` の形。
   - `Hitboxes` の下に、技の `hitbox` と同じ名前の `Hitbox`（`actor` は `../..`、`bone_name`、`shape`、`local_offset`）。両手などをまとめて出すときは、判定と並べて `HitboxGroup` を置き、`members` に入れる。
   - `Looks` の `outfits`（着せ方の候補。`"Hood,Creel"` のように部品のメッシュ名を並べる）。付け外しが無ければ空。色も組で決めるときは `"0:Salt"` のように色の番号を前に付ける。`mixed` を false にすると抽選せず、`EnemySpawn.outfit` で選ばない限り始めの候補になる（兵は 0 = 番兵、1 = 近衛。灯持ちは 0 = 街、1 = 墓所。槍兵は 0 = 墓所の番、1 = 近衛）。
   - 武器を持つ敵は、`_ready` の後に `get_anim().attach_weapon` を呼ぶスクリプトを根に付ける（`EnemyBase` を継ぐ）。
   - 横歩き・後ろ歩きは、`clips` に `strafe_l`・`strafe_r`・`walk_b` があれば自動で使う。
   - 間合いの取り方が違う敵は、`Brain` と `chase`・`recover` のスクリプトを差し替える（手本 `lantern_bearer.tscn`）。弾は `Projectile` を継ぐ。
   - 間合いを保つ近接の敵の手本は `salt_lancer.tscn`: 下がり方（`LancerFooting`）、今の間合いで届く技だけを選ぶ `Brain`、途中で止まる突進（`lancer_attack.gd`）、突進の後だけ長い隙（`lancer_recover.gd`）、events で移る光（`Seam`）。
   - 大きい敵の手本は `bell_breaker.tscn`: 体と受ける当たりの大きさ、輪（`EnemyCombat.fired` → `RingWave`）、光る素材（`Glow` = `BossGlow`）、技の間ひるまない `attack` の差し替え。
8. **置く**: 区域の `Spawns` に `EnemySpawn` を置く。`--level=test_room` で確かめるなら `test_room.tscn` の `Spawns` に足す。

手順 3 だけ先に入れてもよい。`moves/<ID>.json` ができるまでは誤りにならず、「まだ無いファイル」に出る。

### ほかの行

| 足す物 | すること |
|---|---|
| 敵の技 | `moves/<敵 ID>.json` の `clips` と `moves` に足し、`enemies.json` の `moves` に ID を並べる（ボスは使う段階の `moves`） |
| 武器 | `moves/player.json` に技を足す → `weapons.json` に行を足す |
| 物の使い方 | `moves/player.json` のクリップの `events` に `[秒, "use", 値]` を足す → `player.json` の `interactions` に行を足す |
| 鐘技 | `moves/player.json` に技を足す → `bell_arts.json` に行を足す |
| ボスの段階 | `bosses.json` の `phases` の並びに足す |
| 型に新しいキー | `src/core/data/` の型にフィールドを足すと、同じ名前のキーが使える。この文書の表にも足す |

### 確かめ方

AGENTS.md 3 章の「起動の確認」を実行し、ログの `DataDB:` の行を見る。

```text
DataDB: 誤り 0 件 | 武器 4、盾 1、鐘技 2、敵 5、ボス 3、区域 4、… | moves 2 人、クリップ 64、技 22
DataDB: まだ無いファイル 16: data/items.json、…
```

誤りがあれば、その上に 1 件 1 行で出る。

| 文面の例 | 直す所 |
|---|---|
| `EnemyData risen_folk（data/enemies.json）: 必須のキー health がない` | 行にキーを足す |
| `EnemyData risen_folk（data/enemies.json）: 知らないキー helth` | キーのつづり |
| `data/enemies.json: risen_folk.moves: data/moves/risen_folk.json にない技: atk_bite` | 技の ID か、`moves` の書き忘れ |
| `data/growth.json: JSON として読めない（23 行目の近く）: …` | 前の行のカンマや括弧 |
| `…: moves.sword_light_1.cancel_move: 時刻が 0〜0.95 秒（クリップの長さ）に収まらないか、順が逆` | 時刻か、クリップの `length` |

## moves/<ID>.json の補足

キーの意味は [全体設計 9.2](../docs/design/architecture.md)。ここは、そこに書いていない約束。

- `hitbox` は体のシーンの `Hitboxes` の下のノード名。主人公は `weapon`。民は `hand_r`（右手）と `hands`（両手）。飛び道具や輪だけの技には書かない。
- 敵の `guard`（`[[開始, 終了], …]`）は、盾が体を隠している区間。正面の軽攻撃を弾き、技は止まらない。`weight_guarded` は、相手が盾を構え続けているときの重み（書かなければ `weight_ai`）。
- 主人公の `next` は、`cancel_attack` 以降に軽攻撃を押したときの技。連撃の最後・強・走り・回避後は 1 段目に戻る。強攻撃は、どの技からも武器の `heavy` へつながる。
- 鐘技の `active` は `[[発動, 発動]]`。響撃は衝撃波を出す時刻、清鐘は強化が始まる時刻。威力・範囲・強化の値は `bell_arts.json`。
- `events` の `sfx` は音の ID（今は `swing_sword`・`swing_cleaver`・`swing_spear`・`swing_claw`・`art_shockwave`・`art_clear`、死亡の `fall_knee`（膝）・`fall_helm`（兜）・`fall_bell`（胸の小鐘）。DOC-4 で変えたらここも直す）。`foot` は `L` か `R` で、足が着く時刻。クリップを作った CHR の行が足す。移動などのクリップは `clips` の行に同じ形で書く（例 `run_f`）。
- `sway` に書けるのは `root`・`end`・`stiffness`・`drag`・`gravity`・`radius`。数は省略できる（既定 1.0・0.4・1.0。`radius` は今は使わない）。ここが足すのは、体の向き直りと走り出し・止まりの分だけで、布の揺れの本体はクリップに焼いてある。Blender が出す `<ID>_clips.json` の `limit` は写さない。
- 灯持ちの `events`: `lamp`（値 `"強さ,かける秒"`。その時刻から、その秒をかけて提灯の灯を移す。ふだん 1.0、消えると 0）、`shell`（`show` で右手の玉を見せる）、`throw`（`WeaponR`。玉を放す時刻）、`pour`（`Jar`。油が出る時刻）。`throw` と `pour` は動きを作る側の目印で、火の玉と火だまりが実際に出るのは同じ時刻の `active`。技が止められれば、玉は自分で隠れる。
- 槍兵の `events`: `seam`（値 `"強さ,かける秒"`。`lamp` と同じ書き方で、関節の目地の青い光を移す。ふだん 1.0、突進の構えで 4.0、死亡で 0）。死亡の `seam` が 0 に着くのは 1.70 秒。塩になって崩れる効果は、体が動かなくなる 1.8 秒より後に重ねる。
- 鐘割りの `events`: `glow`（`on`・`off`。背の鐘の割れ目の赤橙）、`strike`（`maul` 床を打つ・`foot` 踏む・`bell` 鐘に当たる）、`pull`（槌が抜ける）、`brace`（槌にすがる）、`knee`（`L`・`R`。膝が着く）、`toll`（倒れた背の鐘が鳴る）。粉と揺れは、この時刻に出る。輪が出るのは、同じ時刻の `active`。
- イゼルの `events`: `blade`（値 `"割合,かける秒"`。両手の塩の刃の出ている割合。ふだん 1、登場の始めと撃破で 0。出し入れの手本は `tools/preview/izel_stage.gd` の `grow` と `share_at`）、`floor_glow`（`on`・`off`。`salt_ring` の床の塩が危険の色になる。体の `glow` とは別）、`dash`（値 `"距離 m,秒"`。`dash_chain` の 2・3 回目の前進。1 回目は `lunge`）、`aim`（`on`・`off`。技の途中で向き直ってよい間）、`plant`・`pull`（刃が床に入る・抜ける。`salt_spikes` の `plant` で列の向きが決まり、ひびが走る。`track_until` と同じ秒にする）、`float`（`salt_shards` の塩片が浮き始める）、`knee`（膝が着く）、`listen`（登場で、主人公の胸の鐘 `chest_bell` が 1 回鳴り、聞いて止まる）、`clasp`（両手が組み合わさる）、`harden`（値 `"割合,かける秒"`。撃破で体が白く固まる）。`dash` と `aim` は、どのボスの技にも書ける（`src/bosses/states/boss_attack.gd`）。ほかは `src/bosses/izel/izel_moves.gd` が読む。`pull`・`knee`・`clasp` は、まだ読んでいない。
- 沈王の `events`: `brace`（崩れで、剣を床に突いてすがる）、`knee`（膝が着く）、`listen`（登場で、主人公の胸の鐘 `chest_bell` が 1 回鳴る。イゼルと同じ）、`draw`（床の剣を抜き始める）、`drop`（撃破で、剣が手を離れる）、`sit`（座り込む）、`aim`・`dash`（二連斬りと四連の乱れの間の向き直り、4 撃目の前進。上のイゼルの行と同じ物）、`unwrap`（値 `"割合,かける秒"`。弔い布がほどける。0 秒から 1.0 秒で無くなる）、`wedge`（`1`〜`4`。剣の柄頭が床を打ち、その番号の楔が抜ける）、`tongue`（値 `"割合,かける秒"`。胸の舌の光）、`floor_glow`（`on`・`off`。床の危険の色。イゼルと同じ）、`plant`・`pull`（剣が床に刺さる・抜き始める）、`drag`（`on`・`off`。剣先が床を擦っている間）。`unwrap` と `tongue` の手本は `tools/preview/oldren_stage.gd` の `unwrap` と `light_up`。`strike`（`land`。跳び込みの着地。粉と揺れ）。`tongue` では大鐘も光って揺れ始め、`phase_change` の `sfx` の `oldren_toll` で大鐘が鳴って塩が落ちる。`floor_glow` の `on` は、技の輪の時刻も決める（書き忘れると輪が出ない）。`drop`・`pull`・`drag` は目印だけ。ほかは `src/bosses/oldren/oldren_moves.gd` が読む。
- `events` の `use` は、主人公の手が物に効く時刻。値は `interactions` の `use` と同じ（`take`・`door`・`lever`・`rest`・`toll`・`knell`）。`weapon_swap` の `swap` は武器が替わる時刻。
- 回避・受け流し・致命・回復には `moves` の行がない。時刻は `player.json`、全長は `clips` にある。

## PlayerTuning — `data/player.json` の全体

行の ID を持たない 1 つの表。**全部のキーが必須。** 全長はここに書かず、`moves/player.json` のクリップの `length` を使う。能力で変わる値（最大体力、スタミナの回復、澄み水の量と数）は `growth.json`。

| キー | 形 | 意味 |
|---|---|---|
| `walk_speed` | 数 | 歩き m/s |
| `run_speed` | 数 | 走り |
| `sprint_speed` | 数 | ダッシュ |
| `lock_forward_speed` | 数 | ロックオン中の前 |
| `lock_side_speed` | 数 | ロックオン中の横 |
| `lock_back_speed` | 数 | ロックオン中の後ろ |
| `guard_speed` | 数 | ガード中 |
| `heal_speed` | 数 | 澄み水を飲む間 |
| `run_threshold` | 数 | スティックの傾きがこれ以上で走り |
| `acceleration` | 数 | 加速 m/s² |
| `deceleration` | 数 | 減速 m/s² |
| `turn_speed` | 数 | 向きを変える速さ 度/秒 |
| `attack_turn_speed` | 数 | 攻撃の予備動作の間（技の track_until まで） |
| `gravity` | 数 | 重力 m/s² |
| `max_fall_speed` | 数 | 下向きの速さの上限。正の数 |
| `step_height` | 数 | 自動で上る段差 m |
| `slope_angle` | 数 | 歩ける坂の上限。度 |
| `fall_delay` | 数 | 足が離れてからこの秒までは地上の扱い。過ぎると `fall` になり、行動を始められない |
| `fall_height` | [a, b] | [ダメージと `land` が始まる高さ m, 超えたら死亡] |
| `fall_damage` | [a, b] | 上の 2 つの高さでの、最大体力に対する割合 |
| `dodge_invuln` | [a, b] | 転がりの無敵 [開始, 終了] |
| `dodge_repeat_invuln` | [a, b] | 続けて転がったときの無敵 |
| `dodge_repeat_time` | 数 | これだけ空けると元の無敵に戻る |
| `dodge_distance` | 数 | 転がりの距離 m |
| `dodge_travel` | [[秒, 割合], …] | 転がりの、時刻と進んだ割合 |
| `dodge_cancel_action` | 数 | 攻撃・回避・受け流しへ移れる時刻 |
| `dodge_cancel_move` | 数 | 移動へ移れる時刻 |
| `backstep_invuln` | [a, b] | 後退の無敵 [開始, 終了] |
| `backstep_distance` | 数 | 後退の距離 m |
| `backstep_travel` | [[秒, 割合], …] | 後退の、時刻と進んだ割合 |
| `backstep_cancel_action` | 数 | 攻撃・回避・受け流しへ移れる時刻 |
| `backstep_cancel_move` | 数 | 移動へ移れる時刻 |
| `dodge_stamina` | 数 | 転がりの消費 |
| `backstep_stamina` | 数 | 後退の消費 |
| `sprint_stamina` | 数 | ダッシュの消費 毎秒 |
| `parry_stamina` | 数 | 受け流しの消費 |
| `dodge_tap_time` | 数 | これより短い押しが回避、長ければダッシュ |
| `buffer_time` | 数 | 先行入力を覚える秒 |
| `combo_reset` | 数 | これだけ空くと 1 段目から |
| `charge_min` | 数 | これ以上溜めると charged_mult と charged_poise が効く |
| `aim_margin` | 数 | 攻撃を向ける相手を探す距離 = 刃の長さ + 前進 + これ m |
| `parry_window` | [a, b] | 受付 [開始, 終了] |
| `parry_angle` | 数 | 受け流せる角度。正面からの片側の度 |
| `parry_cancel` | 数 | 失敗のとき、次へ移れる時刻 |
| `parry_success_cancel` | 数 | 成功のとき、攻撃できる時刻 |
| `critical_angle` | 数 | 正面の致命が出る角度。相手の正面からの片側の度 |
| `critical_face_angle` | 数 | ロックオンしていない相手に致命が出る、主人公の正面からの片側の度 |
| `critical_height` | 数 | 2 体の足元の高さの差がこれを超えると出ない m |
| `critical_align_time` | 数 | 位置と向きを合わせ終わる時刻。刃が入る 0.48 秒より前にする |
| `critical_hit_time` | 数 | crit_front と crit_back で刺さる時刻 |
| `critical_pull_time` | 数 | 同じく、刃先が体から抜ける時刻。抜く音は `audio_mix.json` の `pull_delay`（刺さってからの秒。停止の秒を含む） |
| `critical_mob_cancel` | 数 | 雑魚への致命で、刃を抜いた後に移動・回避・攻撃へ移れる時刻（初期値 1.3 秒） |
| `backstab_angle` | 数 | 相手の真後ろからの片側の度 |
| `backstab_range` | 数 | 背後攻撃が届く距離 m |
| `hurt_cancel_dodge` | 数 | 軽いよろけから回避できる時刻 |
| `knockdown_poise` | 数 | 体幹が 0 になった技の体幹ダメージがこれ以上なら倒れる |
| `knockdown_invuln` | 数 | 倒れてから無敵が続く秒。切れると同時に回避できる |
| `hurt_light_push` | [a, b] | 軽いよろけで押される [距離 m, 進み切るまでの秒]。初期値 [0.15, 0.12] |
| `hurt_heavy_push` | [a, b] | 重いよろけと死亡。形は同じ。初期値 [0.8, 0.25] |
| `knockdown_push` | [a, b] | 倒れ。形は同じ。初期値 [2.0, 0.42] |
| `guard_hit_cancel` | 数 | 盾で受けた反動から、攻撃・回避・受け流しへ移れる時刻 秒。初期値 0.2 |
| `guard_push` | [a, b] | 盾で受けたときに押される [距離 m, 秒]。初期値 [0.25, 0.15] |
| `guard_break_push` | [a, b] | 盾を崩されたとき。形は同じ。初期値 [0.7, 0.3] |
| `heal_at` | 数 | 回復が始まり、回数が減る時刻。前によろけると中断 |
| `heal_cancel` | 数 | 回避・移動・次の 1 杯へ移れる時刻 |
| `heal_vial` | [始め, 終わり] | 小瓶を手に見せる間 秒 |
| `heal_empty_time` | 数 | 残り 0 のとき、口もとまで運んでやめるまでの秒 |
| `interact_angle` | 数 | 主人公の正面から、この片側の度までの物を選ぶ |
| `interact_speed` | 数 | 物を使う位置へ寄る速さ m/s |
| `interact_slack` | 数 | 物に当たって体が届かない分を、見た目だけで埋めてよい距離 m |
| `interact_limit` | 数 | この秒で着けなければ、やめる |
| `interact_fight` | [水平, 上下] | 気づいた敵がこれより近い間は、休息と会話ができない（`Interactable.needs_calm` の物）m |

## InteractData — `data/player.json` の `interactions`

物の使い方 1 種類。使う側の約束は [全体設計 4.7](../docs/design/architecture.md)、立つ位置の値は [animation.md](../docs/design/animation.md) 8 章。

| キー | 形 | 省略 | 意味 |
|---|---|---|---|
| `reach` | 数 | 必須 | 立つ位置（`clip` が無いか `any_side` なら物の原点）から、選べる半径 m |
| `clip` | 名前 | 空 | 体の動き。空なら、物を向くだけ |
| `use` | 文字 | `clip` があれば必須 | 物へ知らせる時刻。`clip` の `events` の `use` の値 |
| `stand` | [x, z] | `clip` があれば必須 | 立つ位置 m。物の原点から、体の右・手前。`clip` が無ければ z だけを使い、その間を取って向き合う（`talk`） |
| `raise` | 数 | 0 | 見た目だけを上げる高さ m |
| `both_sides`・`any_side` | 真偽 | false | 裏からも使える・どの向きからも使える |
| `free_at` | 数 | 終わりまで | この秒から移動・回避・攻撃へ移れる |
| `hold` | 名前 | 空 | `clip` の後に続けるループ。`Player.stand_up` か操作で終わる |
| `after` | 名前 | 空 | 最後に再生する動き |
| `safe` | 真偽 | false | 知らせた後は、終わるまで攻撃を受けない |
| `weapons` | 真偽 | true | false なら、使う間は剣と盾を隠す |

## CameraTuning — `data/camera.json` の全体

行の ID を持たない 1 つの表。**全部のキーが必須。** 上下の角度は見上げるほうが正。`[a, b]` の a は x、b は y。ボス戦の距離だけは `bosses.json` の `camera_distance`。

| キー | 形 | 意味 |
|---|---|---|
| `distance` | 数 | 注視点からの距離 m |
| `height` | 数 | 注視点の、足元からの高さ m |
| `fov` | 数 | 縦の視野角 |
| `home_pitch` | 数 | 背後へ戻したときの上下の角度 |
| `pitch_limit` | [a, b] | x = 見下ろす限度、y = 見上げる限度 |
| `follow_time` | 数 | 水平 秒 |
| `follow_max` | 数 | 水平の遅れの上限 m |
| `rise_time` | 数 | 高さ 秒。階段の揺れをならす |
| `rise_max` | 数 | 高さの遅れの上限 m |
| `range_time` | 数 | 通常とロックオンの間の、距離・注視点の高さ・視野角の移り変わり 秒 |
| `stick_speed` | [a, b] | 倒し切ったときの 横・縦 度/秒 |
| `stick_curve` | 数 | 傾きの何乗で効かせるか |
| `stick_ramp` | [a, b] | x = 全速になるまで、y = 全速から止まるまでの秒 |
| `mouse_speed` | 数 | 度/px |
| `auto_delay` | 数 | 視点の入力がこれだけなければ、走っている間に背後へ回る |
| `auto_speed` | 数 | その速さの上限 度/秒 |
| `auto_min_speed` | 数 | これより遅い移動では回らない m/s |
| `recenter_time` | 数 | 相手のいないロックオンで背後へ戻す |
| `recenter_speed` | 数 | その上限 度/秒 |
| `probe_radius` | 数 | 後ろを探る球の半径 m |
| `min_distance` | 数 | これより近づくときは、下がる代わりに頭の上へ逃がす m |
| `return_delay` | 数 | 壁が離れてから戻り始めるまで。階段や柱の並びで前後に揺れないため |
| `return_time` | 数 | 戻り終わるまで |
| `foresee_time` | 数 | これだけ先の壁を見て、前もって近づき始める 秒 |
| `glide_speed` | 数 | 行きたい所が急に離れたとき（転がる・殴られる・演出の終わり）、体の動きのほかにカメラが動ける速さ m/s |
| `near_rise` | 数 | 頭の上へ逃がす高さの上限 m |
| `near_tilt` | 数 | そのとき見下ろす角度 |
| `fade_distance` | [a, b] | 主人公が、x でいちばん薄く、y で元の濃さ |
| `fade_alpha` | 数 | いちばん薄いときの濃さ |
| `shake_angle` | 数 | 揺れの角度。強さ 1 のとき |
| `shake_offset` | 数 | m |
| `shake_rate` | 数 | 1 秒に揺れる回数 |
| `lock_distance` | 数 | ロックオン中の距離 m |
| `lock_boss_fov` | 数 | 相手がボスのときの縦の視野角 |
| `lock_height_ratio` | 数 | 注視点の高さを相手へ寄せる割合。0.35 = 主人公寄り 65% |
| `lock_height_shift` | 数 | 寄せる量の上限 m |
| `lock_height` | 数 | ロックオン中の、注視点の足元からの高さ m |
| `lock_pitch` | 数 | 相手が同じ高さのときの上下の角度 |
| `lock_low_pitch` | 数 | 天井が低くて上げられない所での `lock_pitch`。そこでは高さも `height` になる |
| `lock_pitch_ratio` | 数 | 相手を見上げる・見下ろす角度の、どれだけカメラを傾けるか |
| `lock_pitch_limit` | [a, b] | ロックオン中の上下の限度 [見下ろす, 見上げる] |
| `lock_turn_time` | 数 | 相手へ向き直るときのならす強さ 秒 |
| `lock_turn_speed` | 数 | 相手へ向き直る速さの上限 度/秒 |
| `lock_near` | [a, b] | 相手が x まで近いと `lock_near_speed`、y から先は `lock_turn_speed` まで m |
| `lock_near_speed` | 数 | 近い相手へ向き直る速さの上限 度/秒 |
| `critical_distance` | 数 | 致命の間の、注視点からの距離 m |
| `critical_fov` | 数 | 致命の間の、縦の視野角 |
| `critical_angle` | 数 | 真後ろと真正面からこの角度の中にいれば、横へ回り込む |
| `critical_shift` | 数 | 致命の間、注視点を相手の側へ寄せる m |
| `critical_time` | 数 | 寄るとき・戻るときの、ならす強さ 秒 |
| `lock_range` | 数 | ロックオンできる距離 m |
| `lock_angle` | 数 | 画面の中央からの角度 |
| `lock_center_weight` | 数 | 選ぶ点数のうち、画面の中央に近いことの割合。残りは距離の近さ |
| `lock_lose_range` | 数 | これより離れると外れる m |
| `lock_lose_time` | 数 | 続けて遮られると外れる秒 |
| `lock_next_range` | 数 | 相手が倒れたとき、この距離の中の別の相手へ移る |
| `lock_switch_angle` | 数 | 左右の切替で選べる、画面の中央からの横の角度 |
| `lock_switch_interval` | 数 | 切り替えてから、次を受けるまでの秒 |
| `lock_stick` | [a, b] | 右スティック。x 未満へ戻すまで次を受けず、y 以上で切り替える |
| `lock_mouse` | [a, b] | マウスの lock_mouse_time の間の移動 px。x と y の意味は同じ |
| `lock_mouse_time` | 数 | マウスの移動を足し合わせる秒 |

## WeaponData — `data/weapons.json` の武器 1 本

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す名前 |
| `description` | 文字 | 既定 空 | 画面に出す説明文 |
| `power` | 数 | 必須 | 基本値 |
| `strength_scale` | 数 | 必須 | 筋力の補正 |
| `resonance_scale` | 数 | 必須 | 共鳴の補正 |
| `critical` | 数 | 必須 | 致命の倍率 |
| `blade_length` | 数 | 必須 | 握りから刃先まで m |
| `stop_distance` | 数 | 必須 | 技の前進が止まる、相手の手前 m |
| `blade_radius` | 数 | 既定 0.08 | 判定の厚みの片側 m |
| `blade_edge` | [a, b] | 既定 [0, 0] | 判定の幅。握りの軸から背の側へ a、切る側へ b m。両方 0 なら丸い棒 |
| `shaft_length` | 数 | 既定 0.0 | 握りからここまでは柄 m。0 なら全部が刃 |
| `shaft_mult` | 数 | 既定 1.0 | 柄で当たったときの、ダメージ・体幹・停止の倍率 |
| `grip` | [a, b] | 既定 [0, 0] | 共用の動きでの持ち方。a = 握りの中で起こす角度 度、b = 手を先の側へずらす m |
| `grips` | {クリップ: [a, b], …} | 既定 空 | クリップごとの持ち方。無ければ `grip`。その武器だけの技は、いつも [0, 0]。`at_ease` だけはクリップでなく、人と話す間の持ち方（剣先を下ろす。どの武器にも書く） |
| `light` | [ID, …] | 必須 | 軽攻撃の技 ID。並びが連撃の順 |
| `heavy` | ID | 必須 | 強攻撃の技 ID |
| `run` | ID | 必須 | 走り攻撃の技 ID |
| `dodge` | ID | 必須 | 回避後攻撃の技 ID |
| `wave_mult` | 数 | 既定 0.0 | 溜めた強攻撃が出す波の倍率。0 なら出さない |
| `wave_range` | 数 | 既定 0.0 | 波の届く距離 m |
| `wave_angle` | 数 | 既定 0.0 | 波の広がり。正面からの片側の度 |
| `wave_speed` | 数 | 既定 0.0 | 波の速さ m/秒 |
| `wave_height` | 数 | 既定 0.0 | 波の高さ m |
| `wave_thickness` | 数 | 既定 0.0 | 波の前後の幅 m |
| `wave_poise` | 数 | 既定 0.0 | 波の体幹ダメージ |

## ShieldData — `data/weapons.json` の盾

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す名前 |
| `description` | 文字 | 既定 空 | 画面に出す説明文 |
| `cut_physical` | 数 | 必須 | 防いだときの軽減。0.9 = 90% 減らす |
| `cut_resonance` | 数 | 必須 | 共鳴の軽減 |
| `cut_fire` | 数 | 必須 | 火の軽減 |
| `stability` | 数 | 必須 | 安定度。スタミナの消費 = 技の guard_stamina ×（1 − これ） |
| `guard_angle` | 数 | 既定 60.0 | 防げる角度。正面からの片側の度（正面 120 度 = 60） |

## BellArtData — `data/bell_arts.json` の鐘技 1 つ

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す名前 |
| `description` | 文字 | 既定 空 | 画面に出す説明文 |
| `cost` | 数 | 必須 | 使う共鳴ゲージ |
| `move` | ID | 必須 | data/moves/player.json の技 ID |
| `power` | 数 | 既定 0.0 | 衝撃波の攻撃力（共鳴の倍率の前）。0 なら攻撃しない |
| `range` | 数 | 既定 0.0 | 衝撃波の届く距離 m |
| `angle` | 数 | 既定 180.0 | 衝撃波の広がり。正面からの片側の度（前方 70 度 = 35） |
| `speed` | 数 | 既定 0.0 | 衝撃波の速さ m/秒 |
| `height` | 数 | 既定 0.0 | 衝撃波の高さ m。床から |
| `thickness` | 数 | 既定 0.0 | 衝撃波の前後の幅 m。この幅の中が当たる |
| `duration` | 数 | 既定 0.0 | 強化が続く秒。0 なら強化しない |
| `attack_mult` | 数 | 既定 1.0 | 強化の間の攻撃力の倍率 |
| `stamina_regen_mult` | 数 | 既定 1.0 | 強化の間のスタミナの回復の倍率 |
| `warn_time` | 数 | 既定 0.0 | 残りがこの秒になると、体の光が明滅し、HUD の輪が点線になる |

## GrowthData — `data/growth.json` の全体

行の ID を持たない 1 つの表。

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `stat_start` | 整数 | 必須 | 始めの能力。式の基準でもある |
| `stat_soft` | 整数 | 必須 | これを超えると伸びが小さくなる |
| `stat_max` | 整数 | 必須 | 能力の上限 |
| `health_base` | 数 | 必須 | 最大体力の基準 |
| `health_per` | 数 | 必須 | 生命 1 あたり |
| `health_per_soft` | 数 | 必須 | 生命 1 あたり（超えた分） |
| `stamina_base` | 数 | 必須 | 最大スタミナの基準 |
| `stamina_per` | 数 | 必須 | 持久 1 あたり |
| `stamina_per_soft` | 数 | 必須 | 持久 1 あたり（超えた分） |
| `stamina_regen` | 数 | 必須 | 毎秒 |
| `stamina_regen_delay` | 数 | 既定 0.45 | Stamina.regen_delay に入れる |
| `stamina_empty_delay` | 数 | 既定 0.9 | Stamina.empty_delay に入れる |
| `stamina_guard_scale` | 数 | 既定 0.35 | ガード中の回復の倍率 |
| `poise_base` | 数 | 必須 | 主人公の体幹の基準 |
| `poise_per` | 数 | 必須 | 持久 1 あたり |
| `poise_regen_delay` | 数 | 既定 3.0 | 最後に当たってから戻り始めるまでの秒 |
| `poise_regen` | 数 | 既定 1000.0 | 毎秒。「3 秒で全快」なので一気に戻す |
| `weapon_stat_per` | 数 | 既定 0.02 | 能力の補正 1 あたりの攻撃力 |
| `weapon_level_per` | 数 | 既定 0.12 | 強化 1 段階あたりの攻撃力 |
| `art_power_per` | 数 | 既定 0.04 | 共鳴 1 あたりの鐘技の威力 |
| `resonance_max` | 数 | 既定 100.0 | 共鳴ゲージ |
| `resonance_gain_per` | 数 | 既定 0.01 | 共鳴 1 あたりの、得るゲージの増え方 |
| `resonance_light` | 数 | 既定 6.0 | 軽攻撃の命中で得るゲージ |
| `resonance_heavy` | 数 | 既定 10.0 | 強攻撃の命中 |
| `resonance_parry` | 数 | 既定 30.0 | 受け流し |
| `resonance_critical` | 数 | 既定 20.0 | 致命 |
| `backstab_mult` | 数 | 既定 0.85 | 背後攻撃。致命の倍率に掛ける |
| `level_cost_base` | 数 | 必須 | 費用 = base × rate^(レベル − 1) |
| `level_cost_rate` | 数 | 必須 | 上の式の rate |
| `level_cost_round` | 整数 | 既定 10 | 費用を丸める単位 |
| `upgrade_shards` | [整数, …] | 必須 | 武器の強化 +1 からの鐘片 |
| `upgrade_echoes` | [整数, …] | 必須 | 武器の強化 +1 からの残響 |
| `heal_start` | 整数 | 既定 3 | 澄み水の初期の数 |
| `heal_max` | 整数 | 既定 7 | 澄み水の最大の数 |
| `heal_ratio` | 数 | 既定 0.45 | 1 回で戻る量。最大体力に対する割合 |
| `heal_time` | 数 | 既定 0.5 | 戻り切るまでの秒 |

## EnemyData — `data/enemies.json` の敵 1 種

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す名前 |
| `health` | 数 | 必須 | 区域の倍率の前 |
| `poise` | 数 | 必須 | 体幹 |
| `poise_regen_delay` | 数 | 既定 6.0 | 最後に当たってから体幹が戻り始めるまでの秒 |
| `poise_regen` | 数 | 既定 20.0 | 体幹の戻り。毎秒 |
| `stagger_time` | 数 | 既定 2.6 | 体幹が崩れて致命を受ける秒 |
| `break_time` | 数 | 既定 -1.0 | 体幹が 0 になった時の大よろけの秒。0 以上なら崩れで正面の致命を受けず、この秒だけよろけて体幹が全快する。負なら `stagger_time` で致命を受ける（鐘割り・ボス） |
| `cut_physical` | 数 | 既定 0.0 | 軽減。0.1 = 10% 減らす。負なら弱点 |
| `cut_resonance` | 数 | 既定 0.0 | 共鳴の軽減 |
| `cut_fire` | 数 | 既定 0.0 | 火の軽減 |
| `walk_speed` | 数 | 必須 | m/s |
| `run_speed` | 数 | 必須 | m/s |
| `turn_speed` | 数 | 既定 180.0 | 向きを変える速さ。度/秒 |
| `attack_turn_speed` | 数 | 既定 -1 | 予備動作の間の、向きを変える速さ。負なら `turn_speed` と同じ |
| `height` | 数 | 必須 | 身長 m |
| `echoes` | 整数 | 必須 | 倒すと得る残響。区域の倍率の前 |
| `moves` | [ID, …] | 必須 | 使う技 ID |
| `keep_distance` | [a, b] | 既定 [0.0, 3.0] | 保とうとする間合い m。x = 最小、y = 最大 |
| `wait` | [a, b] | 既定 [0.6, 1.6] | 技の硬直の後に待つ秒。x = 最短、y = 最長 |
| `sight_range` | 数 | 既定 14.0 | 視界の距離 m |
| `sight_angle` | 数 | 既定 55.0 | 視界。正面からの片側の度（110 度 = 55） |
| `hear_run` | 数 | 既定 6.0 | 走りが聴こえる距離 m |
| `hear_walk` | 数 | 既定 2.0 | 歩きが聴こえる距離 m |
| `wake_range` | 数 | 既定 4.0 | 伏せた敵が起きる距離 m |
| `leash_range` | 数 | 既定 28.0 | 出現位置からこれより離れたら戻る m |
| `lose_time` | 数 | 既定 5.0 | 見えないまま追う秒 |
| `call_range` | 数 | 既定 5.0 | 気づいたとき、この距離の仲間へ知らせる m |
| `run_beyond` | 数 | 既定 5.0 | 相手がこれより遠ければ走って追う m |
| `weave` | 数 | 既定 0.0 | 歩いて寄るときの、左右へのよろめき。片側の度 |
| `voice` | ID | 既定 空 | 声の音 ID の頭。`folk` なら `folk_alert`・`folk_idle` を鳴らす。空なら鳴らさない |
| `guard_chance` | 数 | 既定 0.0 | 正面の軽攻撃を防ぐ確率。盾を持つ敵だけ。0 より大きければ、クリップ `guard_idle`・`guard_hit` が要る |
| `guard_angle` | 数 | 既定 60.0 | 盾で防げる角度。正面からの片側の度 |
| `counter_chance` | 数 | 既定 0.0 | 盾で防いだ直後に、`guard` の区間を持つ技で打ち返す確率 |
| `seize_chance` | 数 | 既定 0.0 | 待つ間、相手の隙（振り終わり・回復・盾を崩された）に踏み込む確率。0 より大きい敵は、構え続ける相手への間も半分にする |
| `spread_share` | 数 | 既定 1.0 | 仲間と詰まったとき、ずれる割合。1 より小さい敵は正面に残り、仲間が横へ回る |
| `flinches` | 真偽 | 既定 true | 軽い攻撃でひるむか |
| `break_away` | 表 | 既定 なし | 軽い攻撃の連打から抜けて返す動き（下の BreakAwayData）。書かない敵は抜けない |
| `critical_range` | 数 | 既定 1.9 | 正面の致命が届く距離 m |
| `critical_gap` | [a, b] | 既定 [1.1, 0.9] | 致命の間の、2 体の体の中心の間 m。a = 正面、b = 背後 |
| `can_backstab` | 真偽 | 既定 true | 背後攻撃を受けるか |
| `back_mult` | 数 | 既定 1.0 | 背後からの通常攻撃の倍率 |
| `hit_fx` | ID | 既定 "splash" | 当たったときの効果。塩の敵は salt_burst |
| `special` | {ID: 数} | 既定 空 | その敵のコードだけが読む数値（火の玉の速さなど）。鐘割りは `stomp_`・`toll_` の `radius`・`speed`・`height`・`width`（輪。m と m/秒）と、`stomp_hug`（張り付いたとみなす距離 m）・`stomp_near`・`stomp_far`（その内と外で、踏み鳴らしの重みに掛ける） |

### BreakAwayData — 敵 1 種の `break_away`

動きの説明は combat.md 12 章「連打から抜ける動き」。知らないキー・欠けた必須キー・その敵の `moves` にない技は誤りになる。

| キー | 形 | 必須・既定 | 意味 |
|---|---|---|---|
| `after` | 整数 | 必須 | 軽い攻撃で続けてこの回数ひるむと、抜ける。1 以上。兵と槍兵は 2、民と灯持ちは 1（直剣では、民は 2 撃で倒れ、灯持ちは 2 撃目で体幹が崩れるので、2 では一度も抜けない） |
| `at` | 数 | 必須 | その回のひるみの、この時刻から抜ける 秒 |
| `distance` | 数 | 必須 | 跳びのく距離 m。0 なら跳ばずに盾を上げる（`guard_chance` が 0 より大きい敵だけ） |
| `time` | 数 | 必須 | 抜け始めてから返しを始めるまでの秒。跳ぶ敵は、着地の 0.38 秒より長くする。盾の敵は、受けるのを待つ長さ |
| `moves` | [ID, …] | 必須 | 抜けた後の返しの技。間合いに合う物から選ぶ |
| `near` | [ID, …] | 必須（空でもよい） | `moves` が合わないときと、跳ぶ場所が無いときの技 |
| `approach` | 数 | 既定 0.0 | 返しの技が届かないとき、これだけまでなら寄ってから返す m |

## EnemyTuning — `data/enemies.json` の `common`

行の ID を持たない 1 つの表。**全部のキーが必須。** 全部の敵とボスに効く。

| キー | 形 | 意味 |
|---|---|---|
| `attack_limit` | 整数 | 同時に攻める数 |
| `attack_gap` | 数 | 誰かが技を始めてから、別の敵が始めるまでの最短 秒 |
| `offscreen_wait` | 数 | 画面の外の敵の、待つ時間の倍率 |
| `approach_range` | 数 | この距離まで来たら、攻める順番を取る m |
| `approach_time` | 数 | 順番を取ってから技を出せないまま持てる秒 |
| `wait_ring` | [a, b] | 順番を待つ敵の間合い m。keep_distance と比べて遠いほう |
| `spread_angle` | 数 | 囲むとき、隣の敵との間に空ける角度。相手から見た度 |
| `alert_time` | 数 | 気づいて止まっている秒 |
| `notice_sight` | [a, b] | 見え続けて気づくまでの秒。x = 目の前、y = 視界の端の距離 |
| `notice_hear` | 数 | 走りを聴き続けて気づくまでの秒 |
| `notice_close` | 数 | hear_walk の中に居続けて気づくまでの秒（背後も） |
| `see_interval` | 数 | 視線を調べる間隔 秒 |
| `memory_time` | 数 | 見えなくなっても、居場所が分かっている秒 |
| `search_time` | 数 | 最後に見た所で探す秒 |
| `return_notice` | 数 | 持ち場へ戻る間に気づき直すのは、追う限界のこの割合より近いときだけ |
| `ledge_distance` | 数 | 落ちる場所の、これだけ手前で止まる m |
| `charge_distance` | 数 | 前進がこれ以上の技は突進とみなし、縁で止まらない m |
| `separation` | 数 | 仲間とこれより近いと離れる m |
| `acceleration` | 数 | m/s² |
| `deceleration` | 数 | m/s² |
| `push_light` | [a, b] | ひるみで押される [距離 m, 秒] |
| `push_heavy` | [a, b] | 重い攻撃・崩れ・死亡 |
| `flinch_reset` | 数 | 当てられない時間がこれだけ続くと、連続ひるみの回数を数え直す 秒（初期値 2.0） |
| `hit_twitch_angle` | 数 | ひるまない軽い攻撃を受けたとき、上体（胸と頭）が当たった向きへ傾く合計角度 度（初期値 12.0、鐘割りは半分） |
| `hit_twitch_times` | [a, b] | 上体の揺れの [行き 秒, 戻り 秒]（初期値 [0.05, 0.18]） |
| `critical_down` | 数 | 致命に耐えた敵が、倒れてから起き始めるまでの秒 |
| `pace_spread` | 数 | 個体ごとの速さの違い。0.1 = ±10% |
| `voice_interval` | [a, b] | 気づいていない敵の気配の音の間隔 秒 |
| `rest_range` | [a, b] | 気づいていない敵は、主人公が y より遠いと休み、x より近いと起きる m |

## BossData — `data/bosses.json` のボス 1 体

`EnemyData` のキーも全部使える。ただし `health`・`poise`・`moves`・`wait` は `phases` の中に書く。既定が違うのは `critical_range` 2.6、`critical_gap` [1.6, 0.9]、`can_backstab` false、`back_mult` 1.2。必須は `name`、`walk_speed`、`run_speed`、`height`、`echoes`、`phases`。

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `phases` | [段階, …] | 必須 | 並びが段階の順 |
| `music` | ID | 既定 "boss" | 曲 ID |
| `parry_poise` | 数 | 既定 0.4 | 受け流されて減る体幹。最大に対する割合 |
| `punish_chance` | 数 | 既定 0.3 | 澄み水を飲み始めたときに技を選ぶ確率 |
| `punish_delay` | 数 | 既定 0.35 | そのときの遅れ。秒 |
| `repeat_weight` | 数 | 既定 0.4 | 直前と同じ技の重みに掛ける |
| `rules` | [答え, …] | 既定 空 | 相手の動きへの答え。`BossRuleData` |
| `intro`・`defeat` | 演出 | 既定 なし | 登場と撃破。`BossSceneData` |

## BossRuleData — `bosses.json` の `rules` の 1 項目

意味と使い方は [src/bosses/README.md](../src/bosses/README.md)「技の選び方」。

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `on` | 名前 | 必須 | `far`・`close`・`behind`・`drink`・`chain` |
| `distance` | 数 | 既定 0 | 距離 m |
| `angle` | 数 | 既定 110 | `behind` の、正面からの片側の度 |
| `hold` | 数 | 既定 0 | 条件が続く秒。`drink` では、飲み始めてからの遅れ |
| `moves` | [ID, …] | 既定 空 | 出す技。空なら、今届く技のどれか |
| `chance` | 数 | 既定 1.0 | 条件がそろうたびに 1 回引く確率 |
| `below` | 数 | 既定 1.0 | 段階の体力の割合がこれ以下のときだけ |
| `phase` | 整数 | 既定 0 | この段階だけ。0 なら全部 |
| `rest` | 数 | 既定 0 | 次に使うまでの秒 |
| `after_move` | ID | 既定 空 | `chain` の、前の技 |

## BossSceneData — `bosses.json` の `intro`・`defeat`・段階の `scene`

カメラの点の測り方と合図の一覧は [src/bosses/README.md](../src/bosses/README.md)「演出」。

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `seconds` | 数 | 必須 | 演出の長さ |
| `clip` | 名前 | 既定 空 | 登場の動き。段階では `phases` の `clip`、撃破では `death` が動く |
| `shots` | [{…}, …] | 既定 空 | カメラ。`at`・`of`・`eye`・`eye_to`・`look`・`look_to`・`fov`・`blend` |
| `cues` | [[秒, 名前, 値], …] | 既定 空 | 合図 |
| `camera_until` | 数 | 既定 演出の終わり | カメラを返す秒 |
| `blend_out` | 数 | 既定 0.6 | 返すのに掛ける秒 |

## BossPhaseData — `bosses.json` の `phases` の 1 項目

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `health` | 数 | `start_below` が無ければ必須 | この段階の体力 |
| `poise` | 数 | 同上 | 体幹。無ければ前の段階のまま |
| `start_below` | 数 | 既定 0 | 前の段階の体力の割合がこれ以下になったら、その続きの体力で始まる |
| `clip` | 名前 | 既定 空 | 変わり目の動き。その間は攻撃を受けない |
| `clip_from` | 数 | 既定 0 | `clip` を途中から始める秒。それより前の `events` は出ない |
| `scene` | 演出 | 既定 なし | 変わり目の演出 |
| `walk_speed`・`run_speed`・`turn_speed`・`keep_distance` | 数・[a, b] | 既定 前の段階のまま | 移動と間合い |
| `moves` | [ID, …] | 必須 | この段階で使う技 ID |
| `unlock_below` | {ID: 数} | 既定 空 | 技 ID → この段階の体力の割合がこれ以下で使う |
| `weights` | {ID: 数} | 既定 空 | 技 ID → 抽選の重み。書かなければ技の weight_ai |
| `wait` | [a, b] | 既定 [0.5, 1.2] | 技の間の秒。x = 最短、y = 最長 |
| `camera_distance` | 数 | 既定 6.0 | ロックオン中のカメラの距離 m |

## FeelData — `data/feel.json` の 1 種類

種類の名前は `src/fx/feel_director.gd` と `src/core/actor_base.gd` が呼ぶ: `hit_light` `hit_heavy` `hit_shaft`（長槍の柄） `poise_broken` `critical`（刺さった） `critical_pull`（抜けた） `kill`（主人公が当てた）、`blocked` `guard_broken` `parried`（盾）、`hurt_light` `hurt_heavy` `burn`（火だまり） `death`（主人公が受けた）、`land_light` `land` `dodge` `step`（足もと）。`breaker_step`（足・槌をつく） `breaker_slam`（叩きつけ・倒れる） `breaker_stomp`（踏む・膝） `breaker_toll`（背の鐘）は、`src/enemies/bell_breaker/` が主人公との近さを掛けて出す。`heal`（澄み水が効いた） `rest`（灯鐘で満たされた） `echo_in`（残響が届いた） `echo_back`（取り戻した） `level_up` `forged` `gain` `gain_great`（武器・鐘技・器を拾った）は、`FeelDirector.play_on_player` が主人公の体に出す。`rest_bell` `toll_bell` は、鐘の物（`src/world/objects/`）が揺れと振動だけを読む。

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `stop` | 数 | 既定 0 | 停止の秒。当たったときは技の `hit_stop` と比べて長いほう。`hit_*`・`hurt_*` には書かない（技の側で決める）。`dodge` などの足もとでは使わない |
| `shake` | [a, b] | 既定 [0, 0] | カメラの揺れ [強さ 0〜1, 秒] |
| `rumble` | [a, b] | 既定 [0, 0] | 振動 [弱いモーター, 強いモーター] 0〜1 |
| `rumble_time` | 数 | 既定 0 | 振動の秒 |
| `veil` | 数 | 既定 0 | 画面の縁が暗くなる強さ 0〜1 |
| `effects` | [ID, …] | 必須 | 出す効果（`src/fx/effects/`） |
| `size` | 数 | 既定 1 | 効果の大きさ。`parry_ring` には効かない |

## RegionData — `data/regions.json` の区域 1 つ

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す区域名 |
| `scene` | 文字 | 必須 | LevelRoot のシーンのパス（res://…） |
| `music` | ID | 必須 | 曲 ID |
| `ambience` | ID | 既定 空 | 環境音 ID。空なら無し |
| `health_mult` | 数 | 必須 | 敵の体力の倍率 |
| `attack_mult` | 数 | 必須 | 敵の攻撃力の倍率 |
| `echo_mult` | 数 | 必須 | 残響の倍率 |
| `start_marker` | ID | 既定 空 | 灯鐘を打つ前の開始点（Markers の下の名前）。初めの区域だけ |
| `bells` | {ID: 文字} | 既定 空 | 灯鐘 ID → 移動の画面に出す名前 |

## ItemData — `data/items.json` の道具 1 つ

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す名前 |
| `description` | 文字 | 必須 | 画面に出す説明文 |
| `kind` | ID | 必須 | `material` `echo` `vessel` `key` `note` `weapon` `art` のどれか |
| `echoes` | 整数 | 既定 0 | 使うと得る残響 |
| `sell_price` | 整数 | 既定 0 | 売値。0 なら売れない |

## この表で決めたこと（combat.md に値がないもの）

- `special` は、灯持ちの火の玉や、ガルムの `oar_combo` → `oar_slam`、沈王の輪の本数のように、その敵のコードだけが読む数値を入れる。使う名前は、足した担当がこの節に書く。今ある名前:

| 敵・ボス | 名前と意味 |
|---|---|
| `lantern_bearer` | `fire_speed` 火の玉の速さ m/s、`fire_homing` 追尾 度/秒、`fire_gravity` 落ちる速さ m/s²、`fire_lead` 横の動きを先読みする割合、`pool_radius` 火だまりの半径 m、`pool_time` 残る秒、`pool_interval` ダメージの間隔 秒 |
| `salt_lancer` | `pocket` 懐とみなす距離 m、`pocket_sweep` 入られた時にすぐ払う確率、`pocket_patience` 払わずに下がる秒、`sweep_near`・`sweep_far` 懐の内と外で払いの重みに掛ける、`retreat_speed` 下がる速さ m/s、`retreat_time` 続けて下がる秒、`charge_chance` 突進の間合いで 1 秒ごとに選ぶ確率、`charge_stiff` 突進の後に向き直れない秒 |
| `garum` | `wave_speed` 掬い波の速さ m/s、`wave_width` 幅 m |
| どのボスにも | `charge_keep` 突進が相手の手前で止まる距離 m（体の中心どうし）、`aim_turn` 技の途中の向き直り 度/秒。書かなければ、敵と同じ動き |
| `izel` | `spike_rows` 塩柱の列、`spike_angle` 隣の列との角度 度、`spike_speed` 先頭の速さ m/s、`spike_width` 列の幅 m、`shard_count` 塩片の数、`shard_interval` 塩片の間隔 秒、`shard_speed` 塩片の速さ m/s、`pillar_reel` 柱にぶつかってよろける秒、`pillar_poise` その時に減る体幹（最大に対する割合）、`hidden_rush`・`hidden_salt` 相手が柱の陰にいる間、突進の重みと、塩柱・塩片の重みに掛ける |
| `oldren` | `toll_speed` 輪の速さ m/s、`toll_thickness` 輪の厚み m、`toll_beat` 鐘の拍 秒、`toll_double_below` 2 段階目の体力の割合がこれ以下で輪 2 本、`toll_double_interval` 2 本の間隔 秒、`slam_ring_radius` `toll_slam` の輪の半径 m、`slam_ring_delay` 輪が出るまでの遅れ 秒、`walk_in` 今の間合いで届かない技のために寄ってもよい距離 m、`flee_speed` 相手がこれより速く離れていれば、下がっているとみなす m/s、`leap_from` 下がっていない相手へ跳び込む、いちばん近い距離 m、`side_overhead` まわりを回る相手への振り下ろしの重みに掛ける、`slam_ring_share` 剣に対する、その輪の威力と体幹の割合、`near_toll`・`flee_toll` 大鐘の重みに掛ける倍率（2 m 以内の相手・逃げる相手） |
