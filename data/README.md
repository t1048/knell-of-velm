# data/ のキーの一覧

`data/` の JSON の行と、`src/core/data/` の型の対応表。**キーの名前 = 型のフィールドの名前。** 片方を変えたら、もう片方とこの表を同じ依頼で直す。知らないキーと、欠けた必須キーは `push_error` になる。

- 技の時刻（`data/moves/<ID>.json`）のキーは [全体設計 9.2](../docs/design/architecture.md)。値の正本は [combat.md](../docs/design/combat.md)。
- 行の ID は表のキーに書き、行の中には書かない。ファイル全体の形（`format` や表の名前）は、読み込みを作る CORE-7 がここへ足す。
- 割合は 0〜1、角度は**正面からの片側の度**（正面 120 度 = 60）、時間は秒、距離は m。
- 「既定」がある行は省略できる。

## WeaponData — `data/weapons.json` の武器 1 本

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `name` | 文字 | 必須 | 画面に出す名前 |
| `description` | 文字 | 既定 空 | 画面に出す説明文 |
| `power` | 数 | 必須 | 基本値 |
| `strength_scale` | 数 | 必須 | 筋力の補正 |
| `resonance_scale` | 数 | 必須 | 共鳴の補正 |
| `critical` | 数 | 必須 | 致命の倍率 |
| `blade_length` | 数 | 必須 | 刃の長さ m |
| `light` | [ID, …] | 必須 | 軽攻撃の技 ID。並びが連撃の順 |
| `heavy` | ID | 必須 | 強攻撃の技 ID |
| `run` | ID | 必須 | 走り攻撃の技 ID |
| `dodge` | ID | 必須 | 回避後攻撃の技 ID |
| `wave_mult` | 数 | 既定 0.0 | 溜めた強攻撃が出す波の倍率。0 なら出さない |
| `wave_range` | 数 | 既定 0.0 | 波の届く距離 m |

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
| `duration` | 数 | 既定 0.0 | 強化が続く秒。0 なら強化しない |
| `attack_mult` | 数 | 既定 1.0 | 強化の間の攻撃力の倍率 |
| `stamina_regen_mult` | 数 | 既定 1.0 | 強化の間のスタミナの回復の倍率 |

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
| `cut_physical` | 数 | 既定 0.0 | 軽減。0.1 = 10% 減らす。負なら弱点 |
| `cut_resonance` | 数 | 既定 0.0 | 共鳴の軽減 |
| `cut_fire` | 数 | 既定 0.0 | 火の軽減 |
| `walk_speed` | 数 | 必須 | m/s |
| `run_speed` | 数 | 必須 | m/s |
| `turn_speed` | 数 | 既定 180.0 | 予備動作の間の向き直り。度/秒 |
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
| `guard_chance` | 数 | 既定 0.0 | 正面の軽攻撃を防ぐ確率。盾を持つ敵だけ |
| `flinches` | 真偽 | 既定 true | 軽い攻撃でひるむか |
| `critical_range` | 数 | 既定 1.9 | 正面の致命が届く距離 m |
| `can_backstab` | 真偽 | 既定 true | 背後攻撃を受けるか |
| `back_mult` | 数 | 既定 1.0 | 背後からの通常攻撃の倍率 |
| `hit_fx` | ID | 既定 "splash" | 当たったときの効果。塩の敵は salt_burst |
| `special` | {ID: 数} | 既定 空 | その敵のコードだけが読む数値（火の玉の速さなど） |

## BossData — `data/bosses.json` のボス 1 体

`EnemyData` のキーも全部使える。ただし `health`・`poise`・`moves`・`wait` は `phases` の中に書く。既定が違うのは `critical_range` 2.6、`can_backstab` false、`back_mult` 1.2。必須は `name`、`walk_speed`、`run_speed`、`height`、`echoes`、`phases`。

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `phases` | [段階, …] | 必須 | 並びが段階の順 |
| `music` | ID | 既定 "boss" | 曲 ID |
| `parry_poise` | 数 | 既定 0.4 | 受け流されて減る体幹。最大に対する割合 |
| `punish_chance` | 数 | 既定 0.3 | 澄み水を飲み始めたときに技を選ぶ確率 |
| `punish_delay` | 数 | 既定 0.35 | そのときの遅れ。秒 |

## BossPhaseData — `bosses.json` の `phases` の 1 項目

| キー | 形 | 必須／既定 | 意味 |
|---|---|---|---|
| `health` | 数 | 必須 | この段階の体力 |
| `poise` | 数 | 必須 | 体幹 |
| `moves` | [ID, …] | 必須 | この段階で使う技 ID |
| `unlock_below` | {ID: 数} | 既定 空 | 技 ID → この段階の体力の割合がこれ以下で使う |
| `weights` | {ID: 数} | 既定 空 | 技 ID → 抽選の重み。書かなければ技の weight_ai |
| `wait` | [a, b] | 既定 [0.5, 1.2] | 技の間の秒。x = 最短、y = 最長 |
| `camera_distance` | 数 | 既定 6.0 | ロックオン中のカメラの距離 m |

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

- `wake_range` 4.0（伏せた敵が起きる距離）と `keep_distance` の既定は仮の値。ENM-1 が決めて combat.md に書く。
- `special` は、灯持ちの火の玉や、ガルムの `oar_combo` → `oar_slam`、沈王の輪の本数のように、その敵のコードだけが読む数値を入れる。使う名前は、足した担当がこの節に書く。
- 主人公の移動の値（歩き・加速・重力・落下。combat.md 4 章）を入れる型とファイルは、まだない。
