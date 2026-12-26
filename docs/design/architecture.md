# 全体設計 ― 沈鐘のヴェルム

方針は [vision.md](vision.md)、数値は [combat.md](combat.md)、作業の割り振りは [../spec.md](../spec.md) が正。この文書は**部品どうしの約束**の正本。担当は 1〜3 章と、自分の部品の節（5 章）を読めば始められる。

## 目次

1. 全体の決まり
2. フォルダ構成と持ち分
3. autoload とシーンの構成
4. 共通の部品（`src/core/`）
5. 部品ごとの公開する約束（プレイヤー・敵・ボス・カメラ・UI・音・セーブ・ワールド、補助の効果）
6. 衝突レイヤー・グループ・ID・フラグの名前
7. 入力アクション
8. イベントの流れ
9. データの形式（`data/`）
10. セーブの形式と版
11. レベルの読み込みとメモリ
12. 骨格とアニメーションの約束
13. 約束を変えるとき
14. 書き出し（exe）

## 1. 全体の決まり

- **この文書の署名がそのまま契約。** 名前・引数・戻り値・型を変えない。足りない関数を自分の部品の中に足すのは自由。ほかの部品の内側（`_` で始まるもの、子ノード）へは触らない。
- **命令は関数、事実はシグナル。** 「〜してほしい」は相手の公開関数を呼ぶ。「〜が起きた」は `Events` のシグナルで知らせる。`Events` のシグナルで命令しない。
- **数値と文言は `data/` に置く。** コードに攻撃力・秒数・台詞を書かない。
- GDScript は静的型付け。1 ファイル約 400 行まで。超えそうなら子ノードへ分ける。
- 時間は秒、距離は m、角度は度（コードの中だけラジアン）。1 unit = 1 m。上は +Y。
- **前方向**: 体（`ActorBase`）の前は Godot の決まりどおり **−Z**。`.glb` の中のモデルは glTF の決まりどおり **+Z** を向く（左手が +X）。この差は `Visual` ノードの Y 180 度回転 1 か所だけで吸収する。ほかの場所で回さない。
- 物理は 60 Hz、物理補間は有効。瞬間移動させたら、その場で `reset_physics_interpolation()` を呼ぶ。
- 命中時の一瞬の停止は `Engine.time_scale` でなく `ActorBase.freeze()` で行う（音楽と UI を止めないため）。
- 乱数・時刻に頼る処理は、結果が仕様どおりか見て分かるようにする（ログの `print` は `OS.is_debug_build()` のときだけ）。

## 2. フォルダ構成と持ち分

プロジェクトのルートがリポジトリのルート（`res://` = `D:/Document/repo/knell-of-velm`）。

| フォルダ | 中身 | 部品（担当の単位） |
|---|---|---|
| `src/core/` | 全員が使う型と部品 | 土台（CORE） |
| `src/autoload/` | autoload のスクリプト。1 ファイル = 1 担当 | 3 章の表 |
| `src/main/` | 起動シーン `main.tscn` | 土台（CORE） |
| `src/player/` | 主人公。`states/` に状態ごとのファイル | プレイヤー（PLY） |
| `src/enemies/` | 敵の基礎、感知、行動選択、飛び道具。`<敵 ID>/` に種類ごとのシーン | 敵（ENM） |
| `src/bosses/` | ボスの基礎と闘技場。`<ボス ID>/` に固有の技 | ボス（BOS） |
| `src/camera/` | カメラとロックオン | カメラ（CAM） |
| `src/ui/` | HUD・画面・部品・テーマ | UI（UI） |
| `src/audio/` | 音の再生部品（プール、足音、環境音の領域） | 音（AUD） |
| `src/save/` | 進行の中身、セーブのファイルの読み書きと移行、安全な床 | セーブ（SAV） |
| `src/world/` | レベルの読み込み、灯鐘、扉、拾い物、響き溜まり | ワールド（WLD） |
| `src/world/levels/<区域>/` | 区域ごとのシーン | ワールド（区域ごとに 1 担当） |
| `src/npc/` | NPC と会話 | NPC（NPC） |
| `src/fx/` | 粒子・シェーダー・画面効果 | 効果（FX） |
| `data/` | JSON の表（9 章） | ファイルごとに 1 担当 |
| `assets/characters/<ID>/<ID>.glb` | キャラクター | 制作（CHR） |
| `assets/characters/weapons/<ID>.glb` | 武器と盾 | 制作（CHR） |
| `assets/world/<組>/` | 地形・建物・小物の `.glb` | 背景（KIT） |
| `assets/audio/{music,sfx,ambience}/` | OGG（曲・環境音）、WAV（効果音） | 音（AUD） |
| `assets/ui/` | 自作の図形・記号 | UI |
| `tools/blender/`, `tools/audio/`, `tools/world/`, `tools/preview/` | 制作の道具。**ゲームから参照しない** | 各制作担当 |
| `docs/`, `build/`, `tools/blender/` | `.gdignore` を置き、Godot に取り込ませない | CORE-1、REL |

- `project.godot`、`default_bus_layout.tres`、`export_presets.cfg` は作業ボードの `CORE`・`AUD-1`・`REL` の行だけが変更する。ほかの担当が必要になったら報告に書く。
- `.gd.uid` と `.import` は、対応するファイルと一緒にコミットする。

## 3. autoload とシーンの構成

### 3.1 autoload（登録順。上ほど先に動く）

| 名前 | ファイル | 責任 | 担当 |
|---|---|---|---|
| `Events` | `src/autoload/events.gd` | 事実を知らせるシグナルだけ。状態も処理も持たない | CORE |
| `DataDB` | `src/autoload/data_db.gd` | `data/` を読み、型付きの値で返す | CORE |
| `Settings` | `src/autoload/settings.gd` | 設定の保持・保存・適用 | INP |
| `InputDevice` | `src/autoload/input_device.gd` | 最後に触った機器、ボタンの絵、割り当て、振動、切断 | INP |
| `GameState` | `src/autoload/game_state.gd` | 1 周の進行（能力・所持品・残響・フラグ）。唯一の正本 | SAV |
| `SaveManager` | `src/autoload/save_manager.gd` | 3 枠のファイルの読み書き | SAV |
| `AudioManager` | `src/autoload/audio_manager.gd` | 曲・効果音・環境音の再生 | AUD |
| `Fx` | `src/autoload/fx.gd` | 粒子などの効果のプール | FX |
| `Game` | `src/autoload/game.gd` | 進行の流れ（タイトル・開始・死亡・休息・移動・結末・ポーズ） | CORE |

- autoload には `class_name` を付けない（名前の衝突で読み込めなくなる）。
- CORE-2〜CORE-6 が、全 autoload と、ほかの部品から型として参照されるクラスを、**この文書の署名どおりの空の実装**（安全な既定値を返す）で先に作る。後の担当は中身だけを埋める。だから誰も待たない。
- 空の実装の中では何も `push_error` しない。未実装の印は `# STUB: <担当の行 ID>` のコメントで残し、埋めた担当が消す。
- `process_mode`: `InputDevice`・`AudioManager`・`Game`・UI は `ALWAYS`、`World` は `PAUSABLE`。

### 3.2 起動シーン `src/main/main.tscn`

```text
Main (Node, main.gd)
├─ World (Node3D, PAUSABLE)
│  ├─ Levels (Node3D)            … LevelLoader が区域を足し引きする
│  ├─ Actors (Node3D)            … Player はここ。区域を入れ替えても残る
│  ├─ CameraRig (camera_rig.tscn)
│  └─ LevelLoader (level_loader.gd)
└─ UiRoot (CanvasLayer, ui_root.tscn, ALWAYS)
   ├─ Hud
   ├─ Screens                    … 画面の積み重ね
   └─ Fader                      … 暗転。いちばん手前
```

- タイトルも `UiRoot` の画面。`change_scene_to_file` は使わない（音と状態を途切れさせないため）。
- 検証用に `src/main/test_room.tscn`（1 部屋）を持つ。区域と同じ `LevelRoot` で作り、`--level=test_room` の引数（`OS.get_cmdline_user_args()`）でタイトルを飛ばして直接開ける。`--level=<区域の ID>` でどの区域からも始められ、`--at=<灯鐘の ID か印>` で場所も選べる（書かなければ区域の開始点か、最初の灯鐘）。引数は debug ビルドでだけ有効。

### 3.3 `Game` の公開する約束

```gdscript
enum Mode { TITLE, LOADING, PLAYING, PAUSED, SCRIPTED, DEAD, ENDING }

signal mode_changed(mode: Mode)

func register_main(main: Node) -> void
func get_mode() -> Mode
func get_player() -> Player                 # いなければ null
func get_camera() -> CameraRig
func get_ui() -> UiRoot
func get_loader() -> LevelLoader
func new_game(slot: int) -> void            # タイトルからだけ。枠を消して始める
func continue_game(slot: int) -> void       # タイトルからだけ。読めなければ何も起きず、SaveManager.get_active_slot() も替わらない
func return_to_title() -> void              # どこからでも。保存して枠を離れ、区域と主人公を片付ける。await しなくてよい
func set_paused(paused: bool) -> void       # PLAYING と PAUSED の間だけ
func set_scripted(active: bool) -> void     # 会話・休息・演出の間は true。操作を止める
func rest_at(bell_id: StringName) -> void    # RestBell が、鳴った瞬間に呼ぶ。8.2 の休息
func finish_rest() -> void                  # 立たせて操作を戻す。画面 rest は閉じるだけでよく、呼ばなくてよい
func travel_to(bell_id: StringName) -> void # 打ったことのある灯鐘だけ。開いている画面は、暗くなってから Game が閉じる。着いた灯鐘が RestBell.greet で迎える
func go_to(region_id: StringName, spot_id: StringName) -> void   # 暗転 → 区域を開く → 灯鐘か印の所に立つ → 明転。移動・復帰・続きから・はじめると同じ道。澄み水は満ち、着いたら保存する。await できる
func prepare_ending(ending_id: StringName) -> void # 場面を裏で読み始める。確認の板を開く時に呼ぶ。やめても持っていて、別の区域に入ると手放す
func play_ending(ending_id: StringName) -> void   # &"knell"（弔鐘）か &"silence"（沈黙）。PLAYING か SCRIPTED の間だけ。暗転 → 区域を片付ける → 結末 → 保存 → 題
func quit_game() -> void
```

時間の掛かる流れ（移動・死亡・休息・タイトルへ）は通し番号を持ち、新しい流れが始まると古いほうは黙ってやめる。操作は**明け始めと同時に**返すので、`LOADING` の間に倒れても、休息の途中で移動しても、固まらない。

`Game.Mode` を見て操作を受けるかを決めるのは `PlayerInput`・`CameraInput`（視点。遊んでいる間だけマウスの矢印を消す）・`UiRoot` だけ。ほかの部品は `mode_changed` で見た目を変える程度にとどめる。

## 4. 共通の部品（`src/core/`、担当 CORE）

### 4.1 列挙

```gdscript
class_name Defs extends RefCounted

enum Faction { PLAYER, ENEMY, NEUTRAL }
enum DamageType { PHYSICAL, RESONANCE, FIRE }
enum Outcome { NONE, HIT, BLOCKED, GUARD_BROKEN, PARRIED, EVADED, KILLED }
enum HitWeight { LIGHT, HEAVY, KNOCKDOWN }
enum CriticalKind { NONE, FRONT, BACK }
enum Surface { STONE, WATER, SAND, WOOD, METAL }
enum Stat { VITALITY, ENDURANCE, STRENGTH, RESONANCE }   # 生命・持久・筋力・共鳴
```

### 4.2 命中

```gdscript
class_name HitData extends RefCounted
var attacker: ActorBase
var move_id: StringName
var damage: float               # 倍率を掛けた後。相手の軽減の前
var damage_type: Defs.DamageType
var poise_damage: float
var guard_stamina: float        # 防いだ側が失うスタミナ（軽減の前）
var weight: Defs.HitWeight
var direction: Vector3          # 攻撃側から見た水平の向き。長さ 1
var position: Vector3           # 当たった点（ワールド）
var guardable: bool = true
var parryable: bool = false
var evadable: bool = true
var hit_stop: float = 0.06
var stops_attacker: bool = true   # 当たった瞬間に攻撃側も止まるか。輪は 2 体目から false

class_name HitResult extends RefCounted
var outcome: Defs.Outcome
var damage_dealt: float
var poise_broken: bool            # 受けた後の体幹が 0
var just_broken: bool             # この 1 回で 0 になった（崩れている間の追撃では false）
var target: ActorBase

class_name Hitbox extends Node3D          # 武器や手足に置く
signal touched(target: Hurtbox, position: Vector3)
@export var actor: ActorBase
@export var bone_name: StringName         # 追従する骨。空なら親に従う
@export var shape: Shape3D                # 刃に沿ったカプセルなど
@export var local_offset: Transform3D
@export var sees_from_body: bool = true   # 壁の確認の起点。true = 攻撃側の胸、false = 判定の形の中心
@export var ignores_walls: bool = false   # true なら壁の向こうにも当たる
var weak_shape: Shape3D                    # 効きの弱い所（槍の柄）。無ければ null。同じ刻みで両方に触れたら shape のほうで当たる
var weak_offset: Transform3D
func begin(hit: HitData, weak_hit: HitData = null) -> void   # 判定の開始。当てた相手の記録を消す。weak_hit は weak_shape で当たったとき
func end() -> void
func is_active() -> bool
static func is_blocked(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3, target: Hurtbox) -> bool   # 間に壁があるか。輪も使う
static func get_target_mask(attacker: ActorBase) -> int

class_name Hurtbox extends Area3D
signal hit_taken(hit: HitData, result: HitResult)
@export var receiver: Node                # ActorBase、または receive_hit を持つ壊れる物
func take_hit(hit: HitData) -> HitResult
```

- `Hitbox` は `Area3D` の重なり通知を使わない。物理フレームごとに、前フレームから今フレームまでの刃の軌道を 0.15 m 以下に刻んで `PhysicsDirectSpaceState3D.intersect_shape` で調べる（速い振りの抜けを防ぐ）。骨の位置は `Skeleton3D.get_bone_global_pose` から取る。
- 1 回の `begin`〜`end` で、同じ相手には 1 回だけ当たる。`Hurtbox.take_hit` は `Hitbox` が呼ぶ（相手ごとに `HitData.copy()` の写しへ `position` と `direction` を入れる）。`touched` はその後の知らせで、聞いた側は `take_hit` を呼ばない。
- 壁越しには当たらない。起点から、当たった点と相手の体の中心の両方が `world`（レイヤー 1）に遮られていれば当てず、当てた相手にも数えない（同じ振りの間に壁から出れば当たる）。弾・火だまり・床を伝う波は `sees_from_body` を false に、壁を抜ける攻撃（大鐘の衝撃波など）は `ignores_walls` を true にする。
- 命中の判定順は [combat.md](combat.md) の「命中の処理順」。

### 4.3 体力・スタミナ・体幹

```gdscript
class_name Health extends Node
signal changed(current: float, maximum: float)
signal depleted
func setup(maximum: float, current: float = -1.0) -> void   # -1 は満タン
func damage(amount: float) -> float       # 実際に減った量
func heal(amount: float) -> void
func get_current() -> float
func get_maximum() -> float

class_name Stamina extends Node
signal changed(current: float, maximum: float)
signal exhausted
func setup(maximum: float, regen_per_sec: float) -> void
func can_start() -> bool                  # 1 以上あれば行動を始められる
func spend(amount: float) -> void         # 0 で止まる
func drain(amount_per_sec: float, delta: float) -> bool     # 尽きたら false
func set_regen_scale(value: float) -> void
func get_current() -> float
func get_maximum() -> float

class_name Poise extends Node
signal changed(current: float, maximum: float)
signal broken
func setup(maximum: float, regen_delay: float, regen_per_sec: float) -> void
func damage(amount: float) -> bool        # 0 になったら true
func restore_full() -> void
func set_armor(bonus: float) -> void      # 攻撃中の踏ん張り。体幹より先に減る。終わりに 0 を入れる
func get_armor() -> float                 # 残りの踏ん張り。0 より大きければ動きを止めない
func get_current() -> float
func get_maximum() -> float
```

### 4.4 体の土台

```gdscript
class_name ActorBase extends CharacterBody3D
signal died(actor: ActorBase)
signal hit_received(hit: HitData, result: HitResult)
@export var actor_id: StringName          # assets と data の名前。例 &"risen_folk"
@export var faction: Defs.Faction
@export var lock_height: float = 1.2
func is_alive() -> bool
func receive_hit(hit: HitData) -> HitResult
func get_lock_point() -> Vector3
func get_facing() -> Vector3              # 水平。長さ 1
func turn_toward(direction: Vector3, degrees_per_sec: float, delta: float) -> void
func freeze(seconds: float) -> void       # 動きとアニメーションだけを止める
func is_frozen() -> bool
func on_parried(by: ActorBase) -> void
func get_critical_kind(attacker: ActorBase) -> Defs.CriticalKind
func find_critical_stage(attacker: ActorBase, kind: Defs.CriticalKind) -> CriticalStage   # 2 体が立つ所。合わせられなければ null
func begin_critical(attacker: ActorBase, kind: Defs.CriticalKind, damage: float) -> void  # この先は受けた側が自分で進める
func is_in_critical() -> bool                          # 入れている、または受けている間。双方とも攻撃を受けない
func get_anim() -> AnimDriver
func end_hitboxes() -> void               # 出している判定を全部止める
# 状態が physics_update の中で呼ぶ。速度を決めるだけで、move_and_slide は土台が後で 1 回呼ぶ
func move_toward_velocity(wanted: Vector3, acceleration: float, deceleration: float, delta: float) -> void
func apply_gravity(gravity: float, max_fall_speed: float, delta: float) -> void
func apply_lunge(delta: float, toward: ActorBase = null, keep: float = 0.0) -> void   # 技の前進。相手の keep m 手前で止まる
# 子クラスが上書きして答える（状態から毎回計算する。フラグの消し忘れを作らない）
func _think(delta: float) -> void         # 入力か思考
func _is_untouchable() -> bool            # 演出・致命の間。結果は NONE
func _is_invulnerable() -> bool           # 回避の無敵
func _get_parry_angle() -> float          # 受付中なら片側の度、外なら負
func _get_guard() -> ShieldData           # 構えていなければ null
func _mitigate(hit: HitData) -> float     # 自分の軽減・弱点・背後の倍率
```

- `_ready` と `_physics_process` を上書きするときは `super` を呼ぶ。
- `died` は、命中が原因なら `hit_received` と `Events.hit_landed` の後に出る。落下などで `Health` が 0 になったときも出る。
- `NONE` の命中は、止めも知らせも起こさない。`EVADED` は止めずに知らせだけ出す。
- `freeze` の秒は、いちばん近い物理の刻みに丸める（0.06 秒 = 4 刻み）。

子ノードの名前は固定: `Health`、`Stamina`（プレイヤーだけ）、`Poise`、`Hurtbox`、`Hitboxes`、`StateMachine`、`Visual`（`AnimDriver`。この下に `.glb`）、`Collision`。

### 4.5 状態機械

```gdscript
class_name StateMachine extends Node
signal transitioned(from: StringName, to: StringName)
@export var initial_state: StringName
func start() -> void
func request(to: StringName, params: Dictionary = {}) -> bool   # 今の状態が断れば false
func force(to: StringName, params: Dictionary = {}) -> void     # 被弾・死亡・演出用
func get_current() -> StringName
func physics_update(delta: float) -> void

class_name ActorState extends Node        # 状態 1 つ = ファイル 1 つ。ノード名が状態名
var actor: ActorBase
var machine: StateMachine
func enter(from: StringName, params: Dictionary) -> void
func exit(to: StringName) -> void
func physics_update(delta: float) -> void
func allows(to: StringName) -> bool       # 今この状態から抜けてよいか
```

体の `_physics_process` は、`freeze` 中でなければ「入力または思考 → `StateMachine.physics_update` → `move_and_slide`」の順に 1 回ずつ動かす。

### 4.6 アニメーションの再生

```gdscript
class_name AnimDriver extends Node3D
signal action_event(event_name: StringName, value: String)   # 9.2 の events
signal action_finished(clip: StringName)                     # JSON の length まで進んだ。姿勢は最後のまま止まる
signal active_started(index: int)                            # 判定の開始（active の番号）。姿勢はその時刻のもの
signal active_ended(index: int)                              # 判定の終了。途中で別の動きに変わっても必ず出る
func setup(character_id: StringName) -> void
func play_loop(clip: StringName, speed_scale: float = 1.0, blend: float = 0.15) -> void
func play_action(move: MoveData, blend: float = 0.08) -> void
func play_clip(clip: StringName, blend: float = 0.10, from: float = 0.0) -> void   # 技でない 1 回再生。from 秒から始められる
func set_loop_phase(share: float) -> void                          # ループの位置を 0〜1 で決める（群れの動きをずらす）
func set_upper_body(clip: StringName, weight: float) -> void      # ガードなどを上半身へ重ねる
func play_upper_body(clip: StringName) -> void                     # 上半身へ 1 回だけ重ねる（飲む・持ち替え）。events も出る
func hold(active: bool) -> void                                    # 溜めの姿勢で止める
func set_frozen(frozen: bool) -> void
func get_time() -> float                                           # 今の技の経過秒。ループでは 1 周の中の秒
func get_lunge_step(delta: float) -> float                         # この刻みで技が進む距離。ActorBase.apply_lunge が使う
func get_clip() -> StringName                                      # 求められているクリップ。上半身の重ねは含まない
func get_blend() -> float                                          # そのクリップへつなぐ秒
func has_clip(clip: StringName) -> bool
func hold_pose(clip: StringName, time: float) -> void              # その秒の姿勢で止める。知らせは出さない
func attach_weapon(slot: StringName, scene: PackedScene) -> void  # &"WeaponR" か &"WeaponL"
func get_skeleton() -> Skeleton3D
```

- 時計は `AnimDriver` が持ち、物理の刻みごとに「姿勢 → 上半身の重ね → 揺れ → 知らせ」の順で 1 回進める（`callback_mode_process` は MANUAL）。判定と姿勢が必ず同じ刻みになり、描画の fps に左右されない。
- 判定は、`active_started` で `Hitbox.begin`、`active_ended` で `Hitbox.end` を呼ぶ。`Hitbox` は同じ刻みの最後に調べる。
- `hold(true)` は、技の `hold_at` で時計を止める。早めに呼んでよい。振り始めた後は効かない。
- `play_loop` を毎フレーム呼んでよい（同じクリップなら速さだけ変わる）。`speed` を持つクリップどうしは、足の運びの位置をそろえて切り替わる。
- つなぎは重みを合計 1 に直して混ぜる（`deterministic` は false）。取り込みで消えた「動かない骨」のトラックは、`setup` が基準の姿勢で補う。
- 主人公の見た目のひねり（斜め移動）と段差のならしは、`PlayerVisual` と `PlayerMotor` が `Visual` の Y の回転と高さを動かして行う。体・判定・盾の向きは変わらない。
- `Visual` の Y 180 度回転は `setup` が入れる。`.glb` が下に無ければ `assets/characters/<ID>/<ID>.glb` を置く。
- ループの有無は `.glb` やクリップ名でなく `data/moves/<ID>.json` の `clips` で決め、`setup` が `loop_mode` を設定する。
- 無いクリップを求められたら `push_error` を 1 回出し、`idle` を続ける。時計・判定・終わりの知らせは JSON のとおりに進む。落ちない。
- 揺れ骨の**正はクリップに焼いた動き**。`AnimDriver` は、クリップが知らない分（体の向き直り、ループ中の走り出しと止まり）だけを、`sway`（12.1）の列ごとの振り子で足す（15 度まで、体の側へはほとんど動かさない、水平より上へは足さない）。`SpringBoneSimulator3D` は、焼いた骨の動きにも反応して二重に揺れるので使わない。

### 4.7 調べられる物

```gdscript
class_name Interactable extends Area3D    # レイヤー interactable
signal interacted(player: Player)         # 使われた
@export var action: StringName = &"look"  # 使い方。data/player.json の interactions の ID（型 InteractData）
@export var prompt_key: StringName        # data/text/ui.json のキー。いつ変えてもよい
@export var focus_priority: int = 0         # 重なったときに大きいほうを選ぶ
@export var underfoot: float = 0.0         # 原点からこの距離の中では、向きを問わず使える（床の碑文 0.9）
@export var needs_calm: bool = false       # 敵が近いと使えない。休息と会話だけ true（D-020）
func can_interact(player: Player) -> bool # false の間は案内も出ない
func interact(player: Player) -> void     # 使われた時に 1 回。上書きしたら super を呼ぶ
func get_action() -> InteractData
func get_stands(player: Player) -> Array[Transform3D]   # 立つ所の候補（−Z が体の向き）。前から順に、歩いて行ける所を使う
func get_way(player: Player) -> Array[Vector3]          # 寄る前に歩いて通る点。空ならまっすぐ寄る。三つの鐘が、正面へ回るのに使う
func is_behind(player: Player) -> bool    # 物の裏（−Z の側）にいるか
# 使われている間。物を動かす側が上書きする
func begin_use(player: Player) -> void    # 体の動きが始まる
func advance_use(time: float) -> void     # 刻みごと。体と同じ時刻（クリップの秒）
func end_use(used: bool) -> void          # 体が離れた。used = interact まで届いたか

class_name PropTrack extends RefCounted   # 物が動く量の表 1 本（<ID>_clips.json の props）
static func find(clip: StringName, prop: StringName, character: StringName = &"player") -> PropTrack
func sample(time: float) -> float
```

**使われる順番**: （`get_way` の点を歩く →）主人公が立つ位置へ寄る → `begin_use` → `advance_use`（刻みごと）→ 知らせる時刻に `interact` → `end_use(true)`。知らせる時刻より前に、よろけ・落下・死亡・復帰・演出で中断されたら、`interact` は呼ばれず `end_use(false)` が来る。寄る途中でやめたら何も呼ばれない。

**置き方**（手本は `src/world/objects/`）

- 原点は床の高さで、部品（`.glb`）の原点と同じ所。+Z が使う人の側。`action` と `prompt_key` を選ぶだけで、選べる範囲は立つ位置のまわりに自動でできる。`CollisionShape3D` を直接の子に置くと、その形が範囲になる。

| `action` | 使う物 | 知らせる時刻 | 物が引く表（`PropTrack`） |
|---|---|---|---|
| `rest_bell` | 灯鐘。鳴らした後ひざまずき、`Player.stand_up` を待つ | `strike_bell` 0.70 | `rest_bell_rope_degrees` |
| `toll_bell` | 三つの鐘。続けて立ち上がる | `strike_bell` 1.00 | `toll_bell_striker_degrees` |
| `great_bell` | 結末の大鐘。剣と盾を隠す | `ring_great_bell` 3.20 | `rope_up` |
| `door_2`・`door_4` | 小扉・大扉（どちらも表と裏） | `push` 0.60 | `fist_forward`・`shield_forward` |
| `lever` | 梃子 | `push` 1.10 | `fist_forward` |
| `fog` | 霧の壁（表と裏）。使う間、物が主人公を歩かせる | `pass` 0.525 | — |
| `pickup` | 拾い物・響き溜まり（どの向きからでも） | `pickup` 0.30 | — |
| `look` | 読む・開かない扉。体は向くだけ | 向き終えた時 | — |
| `talk` | 話す（`Npc`）。相手と 1.7 m の間を取って向き合う | 向き終えた時 | — |

- 種類を足すときは `interactions` に行を足し、クリップの `events` に `[秒, "use", 値]` を書く。
- **物を動かすのは物の側。** `advance_use` の秒で表を引き、式は animation.md 8 章のとおり。`end_use` の後と、扉のように手より先へ進む所からは、自分の `_physics_process` で動く。`end_use(false)` なら元へ戻す。
- 動くメッシュは `physics_interpolation_mode` を OFF にする。主人公の手は補間されないので、そのままでは物だけ 1 刻み遅れて見える。`PropTrack.find` は `_ready` で呼ぶ（区域は裏のスレッドで組むため）。
- 読む物は `UiRoot.show_reading`（操作を止めない）。話す画面を開くときは、`interact` の中で `Game.set_scripted(true)`、閉じたら `false`。
- `interact` の中で自分を消してよい。

**選び方**（`PlayerReach`）: 範囲の中・正面 75 度まで・`can_interact`・立つ位置まで壁や段や穴なしで歩ける物のうち、`focus_priority` の大きい物。同じなら近くて正面の物。拾い物は、立つ所が無ければその場で拾う。**`needs_calm` の物（灯鐘と、話す相手）だけは、気づいた敵が水平 8 m・上下 3 m より近くにいる間と、ボス戦の間は選ばない**（案内も出ない）。扉・梃子・拾い物・碑文・霧の壁・三つの鐘・響き溜まりは、追われていても使える。変わると `Events.interact_target_changed`。値は `data/player.json` の `interact_*`。

## 5. 部品ごとの公開する約束

### 5.1 プレイヤー（`src/player/`、担当 PLY）

```gdscript
class_name Player extends ActorBase
signal state_changed(state: StringName)
signal resonance_changed(current: float, maximum: float)
signal action_denied(reason: StringName)               # 押した行動が今は出せない。1 回の押しに 1 回。&"stamina"・&"heal"・&"resonance"・&"art"（替える鐘技が無い）・&"weapon"（替える武器が無い）
signal art_rung(art: StringName)                       # 鐘技が効いた瞬間。手応えは feel.json の同じ名前の行
signal charge_ready                                    # 強攻撃が十分に溜まった瞬間（刃の光と音）
func spawn_at(at: Transform3D) -> void                 # 位置・体力・状態を初期化
func refresh_from_state() -> void                      # GameState の能力・武器・回復数を読み直す
func set_control_enabled(enabled: bool) -> void
func play_scripted(clip: StringName) -> void           # 終わるまで await できる
func restore() -> void                                 # 休息。体力・スタミナ・体幹・共鳴を満たし、清鐘を終える
func is_kneeling() -> bool                             # 灯鐘を打った後、ひざまずいて待っているか
func stand_up() -> void                                # 立つ。立ち終わるまで await できる。待っていなければ何も起きない
func get_weapon() -> WeaponData
func get_resonance() -> float                          # 鐘技に使うゲージ 0〜100
func add_resonance(amount: float) -> void
func get_clear_left() -> float                         # 清鐘の残り 秒。効いていなければ 0
func can_critical(target: ActorBase) -> bool            # 今軽攻撃を押せば、致命か背後攻撃が出るか
func get_nearest_interactable() -> Interactable        # 無ければ null
func get_safe_ground() -> SafeGround                   # 最後に立っていた安全な床
func get_state() -> StringName
func get_move_speed() -> float

class_name PlayerInput extends Node                    # 入力 → 意図。ここだけが Input を読む
enum Intent { NONE, LIGHT, HEAVY, DODGE, PARRY, HEAL, ART, WEAPON_NEXT, WEAPON_PREV, INTERACT }
func sample(delta: float) -> void
func get_move() -> Vector2                             # 傾きの大きさを保つ。長さ 0〜1
func peek_intent() -> Intent
func consume_intent() -> Intent                        # 先行入力（0.25 秒、最後の 1 つ）を取り出す
func clear_buffer() -> void
func is_guard_held() -> bool
func is_sprint_held() -> bool
func is_heavy_held() -> bool
```

中の部品（公開しない）: `PlayerMotor`（移動と重力）、`PlayerCombat`（攻撃・判定・消費）、`PlayerDefense`（盾の構え、受けた攻撃への反応の選び方）、`PlayerItems`（澄み水の効き目、武器の持ち替え）、`PlayerArts`（共鳴ゲージ・響撃・清鐘）、`PlayerReach`（調べる物の選び方）、`PlayerVisual`（武器・盾・小瓶の見せ方、上半身の重ね）、`ThinLook`（カメラが近いとき、中を見せずに薄くする素材）、`states/*.gd`（状態は [combat.md](combat.md) の遷移表と同じ名前）。

- シーンは `src/player/player.tscn`。`GameState` に書くのは回復数・武器の選択・残響だけで、必ず `GameState` の関数を通す。
- 押しっぱなしの移動は、イベントでなく物理フレームごとの `Input.get_vector` で読む。

### 5.2 敵（`src/enemies/`、担当 ENM）

```gdscript
class_name EnemyBase extends ActorBase
signal aggro_changed(active: bool)
@export var region_scale_id: StringName                # data/regions.json の倍率
@export var patrol_path: NodePath
@export var start_dormant: bool = false                # 伏せて待ち、近づくと起きる
func setup(data: EnemyData, region: RegionData) -> void
func reset_to_spawn() -> void                          # 休息・死亡で最初の状態へ
func set_target(target: ActorBase) -> void
func get_target() -> ActorBase
func is_aggro() -> bool
func start_move(move_id: StringName) -> bool           # 技を 1 つ始める
func get_enemy_data() -> EnemyData
func get_echo_reward() -> int
func get_state() -> StringName                         # combat.md 12 章の状態の名前（盾で防いだ反動は guard_hit）
func is_staggered() -> bool                            # STAGGER 状態か（体幹の崩れ・受け流された後。正面の致命を受けられるかは shows_break_ring()）
func kill() -> void                                    # 落下など、命中でない死
func can_rest() -> bool                                # 休ませてよいか（気づいていない、または倒れ切った）
func set_resting(resting: bool) -> void                # 処理を止める。呼ぶのは EnemyDirector

class_name EnemyBrain extends Node                     # どの技をいつ使うか
func think(delta: float) -> void
func choose_move(distance: float, angle_deg: float) -> StringName   # 使わないなら &""

class_name EnemySenses extends Node
func can_see(target: ActorBase) -> bool
func can_hear(target: ActorBase) -> bool

class_name EnemyDirector extends Node                  # 区域に 1 つ。同時に攻める数を絞る
func request_attack(enemy: EnemyBase) -> bool
func release_attack(enemy: EnemyBase) -> void
func register(enemy: EnemyBase) -> void                # EnemyBase が自分で呼ぶ
func get_awake_count() -> int                          # 起きている敵の数（確認用）
func update_look(enemy: EnemyBase) -> void             # 離れた敵の影と形の細かさを切り替える

class_name Projectile extends Node3D                   # 弾の土台。見た目は子クラスが足す（手本 FireShell）
signal struck(target: Hurtbox, result: HitResult)
signal broke(at: Vector3)
var gravity: float                                     # 下の 4 つは launch の前に決める
var radius: float
var lifetime: float
var linger: float                                      # 砕けてから光を消し切るまで残る秒
func launch(hit: HitData, from: Vector3, velocity: Vector3, homing_deg_per_sec: float, target: ActorBase) -> void
func shatter(at: Vector3, normal: Vector3, wet: bool) -> void
static func solve_arc(from: Vector3, to: Vector3, speed: float, fall: float) -> Vector3   # 山なりの始めの速度
func _on_break(at: Vector3, normal: Vector3, wet: bool) -> void                           # 子クラスが上書きする

class_name EnemySpawn extends Marker3D                 # 区域のシーンに置く
@export var enemy_id: StringName
@export var spawn_id: StringName                       # 例 &"a.spawn.folk_01"
@export var start_dormant: bool = false
@export var patrol_path: NodePath                      # Path3D か、Marker3D を子に並べたノード
@export var outfit: int = -1                           # 着せ方の番号。-1 なら種類に任せる。兵は 0 = 番兵、1 = 近衛（区域 D）
@export var region_scale_id: StringName                # 空なら、置いた区域の倍率
func spawn(into: Node3D) -> EnemyBase
func reset() -> void
```

種類の違いは `data/enemies.json` と `data/moves/<ID>.json` で表す。専用のコードが要るのは灯持ち（火の玉・火だまり）・鐘割り（輪の攻撃）・槍兵（間合いと突進）。シーンは `src/enemies/<ID>/<ID>.tscn`（`src/enemies/enemy.tscn` を継ぐ。足し方は [data/README.md](../../data/README.md)）。

- 子の部品: `Brain`（判断）、`Senses`（感知）、`Motor`（道の探索・段・縁・落下）、`Combat`（技の判定）、`Guard`（盾。`guard_chance` が 0 なら何もしない）、`Looks`（色と部品・足の運び）。状態は `src/enemies/states/`。
- 離れた敵の描き方（`EnemyLook.set_distance`。カメラからの距離）: 18 m を超えると影を落とさず、10.5 m を超えると粗い形へ早く替える。ボスには使わない。近くの形は変わらない。18 m より近い敵の影は、同じ骨で動く粗い写しが落とす（`src/fx/coarse_shadow.gd`。11 章の「人の影」）。
- `EnemyDirector` は `LevelRoot` の直下に置く。敵は親をたどって見つける。無ければ、順番なしで攻める。
- 判定の開始と終わりが同じ技は、`EnemyCombat.fired(move, index, hit)` で知らせる。火の玉と輪はこれを聞いて出す。
- `EnemySpawn` はグループ `resettable`。`reset()` で、倒した敵も同じ姿で戻る（作り直さない）。
- `Navigation` のメッシュは `tools/world/bake_nav.gd` で焼く（横 0.15・縦 0.05・体の半径 0.45）。地図の目の細かさは `EnemyDirector` が合わせる。
- 灯持ちは `Brain`・`chase`・`recover` を差し替え、`circle` は使わない。火の玉 `FireShell`（`Projectile` の子）と火だまり `FirePool` は、グループ `resettable` に入り、休息と復帰で消える。
- 主人公の響きに消される物は、層 6 の `Hurtbox` を持ち、`receive_hit` で共鳴だけに応えて null を返す（`FirePool.add_ear`）。
- `EnemyMotor.can_walk(向き, 距離)` で、縁と壁までの余裕を調べられる。`EnemyDirector.blocks_lane` で、撃つ線の上に仲間がいるかを調べられる。
- 槍兵は `Brain`・`chase`・`circle`・`attack`・`recover` を差し替える。`circle` と `chase` は `LancerFooting` で下がり、突進はクリップの途中から「槍を引く」区間へ移って止まる。
- 鐘割りは `Brain` と `attack` を差し替える。輪は撃った場所の区域に足し、背の鐘の光は `BossGlow` を使う。技がどう終わっても、`_on_transitioned` で光を消す。
- ボスは `_find_data()` を上書きして `BossData` を返す。`on_parried` は通常敵では崩れになるので、これも上書きする。

### 5.3 ボス（`src/bosses/`、担当 BOS）

```gdscript
class_name BossBase extends EnemyBase
signal phase_changed(phase: int)
signal act_finished                                    # 演出の動きが終わりの姿勢まで来た
func start_fight(player: Player) -> void               # 戦いを始める。登場は BossArena が先に流す
func abort_fight() -> void                             # プレイヤーの死亡。技を振り終えて、始めの場所へ歩いて戻る。体力などが戻るのは reset_to_spawn
func get_phase() -> int                                # 1 から
func get_boss_data() -> BossData                       # 体ごとの写し。段階が変わると、速さや技が書き替わる
func get_health_ratio() -> float                       # 今の段階の始まりの体力に対する割合
func play_cue(cue_name: StringName, value: String) -> void   # 演出の合図のうち、そのボスだけの物。固有のコードが上書きする

class_name BossArena extends Node3D                    # 区域のシーンに置く
@export var boss_id: StringName
@export var defeat_flag: StringName                    # 例 &"a.boss.garum"
@export var entry_gate: NodePath                       # 入ると閉じる霧
@export var exit_gate: NodePath                        # 倒すまで通れない霧
@export var player_start: NodePath                     # 霧をくぐった後の立ち位置
@export var boss_start: NodePath                       # ボスの立つ所
@export var radius: float                              # 場の半径。ボスはこの外へ出ない
func is_cleared() -> bool
func reset() -> void                                   # 休息・復帰。倒したボスは戻さない
func get_boss() -> BossBase                            # 居なければ null

```

- 固有の技は `src/bosses/<ID>/<ID>_moves.gd` に置く。段階の切り替え・技の重み・待ち時間は `data/bosses.json`。
- `Events.boss_started`、`boss_phase_changed`、`boss_ended` を `BossArena` が出す。体力の棒と曲はそれを聞いて動く。
- ボスは、`EnemyBase` の部品のうち判断（`BossBrain`）と `chase`・`recover` を替え、`wait`（戦いの前）と `act`（演出）を足した物。シーンは `src/bosses/boss.tscn` を継ぐ。足し方・闘技場の置き方・演出の書き方は [src/bosses/README.md](../../src/bosses/README.md)。
- 出した弾・輪・波は、グループ `boss_shot` に入れる（撃破と段階の変わり目で消える）。
- 演出で主人公を歩かせるのは `Player.walk_scripted(to: Transform3D)`。操作を戻すのは `set_control_enabled(true)`。

### 5.4 カメラ（`src/camera/`、担当 CAM）

```gdscript
class_name CameraRig extends Node3D
func setup(target: Player) -> void
func get_flat_basis() -> Basis                         # 移動入力をワールドの向きへ直す
func snap_behind() -> void                             # 復帰・移動の直後
func shake(strength: float, seconds: float) -> void    # strength 0〜1
func set_override(point: Node3D, blend: float = 0.6) -> void   # 演出。null で戻す
func set_closeup(axis: Vector3) -> void                # 致命の間の寄り。主人公から相手への向き。ZERO で戻す
func get_camera() -> Camera3D
func get_lock_on() -> LockOnController

class_name LockOnController extends Node
signal target_changed(target: ActorBase)
func toggle() -> void                                  # 対象が無ければカメラを背後へ戻す
func cycle(direction: int) -> void                     # -1 左、+1 右
func release() -> void
func get_target() -> ActorBase                         # 無ければ null
func is_locked() -> bool
```

- カメラは `_process` で動かし、対象の位置は `get_global_transform_interpolated()` で読む（カメラ自身の物理補間は切る）。
- 対象の候補は、グループ `lockable` に入った生きている `ActorBase`。数値は [combat.md](combat.md) の「カメラとロックオン」。

### 5.5 UI（`src/ui/`、担当 UI）

```gdscript
class_name UiRoot extends CanvasLayer
signal screen_changed(top: StringName)
func open_screen(id: StringName, params: Dictionary = {}) -> UiScreen
func close_top() -> void
func close_all() -> void
func get_top() -> StringName                           # 無ければ &""
func fade_out(seconds: float) -> void                  # await できる
func fade_in(seconds: float) -> void                   # await できる
func show_toast(text: String, icon: Texture2D = null) -> void
func show_banner(kind: StringName, text: String) -> void   # &"region" &"boss_down" &"bell"。死亡は画面 death
func show_reading(text: String, source: Node3D) -> void    # 碑文と短い文。操作は止まらず、source から離れると閉じる
func is_reading() -> bool
func is_away() -> bool                                     # 窓から離れている。離れた後に開く画面が聞く（結末）

class_name UiScreen extends Control                    # すべての画面の親
@export var pauses_game: bool = true
func open(params: Dictionary) -> void
func close() -> void
func get_first_focus() -> Control                      # コントローラーの最初の位置
func on_cancel() -> bool                               # true なら閉じる
signal closed                                          # 閉じ始めた。閉じるのを待つ側は、消える動きを待たずにこれで進む

class_name GlyphLabel extends RichTextLabel            # 「{dodge} で回避」をボタンの絵に置き換える
func set_glyph_text(text: String) -> void

class_name DialogueScreen extends UiScreen             # 画面 dialogue。params は name・lines・choices
signal finished(result: StringName)                    # DONE・SKIPPED・INTERRUPTED（攻撃や復帰で途切れた）・選んだ物の ID。閉じてから 1 回だけ

class_name LevelUpScreen extends UiScreen              # 画面 level_up。params は要らない。灯鐘の外（エダ）から開くときは、呼ぶ側が set_scripted で操作を止める
signal finished()                                      # 閉じた
```

| 画面 ID | 内容 | 開く側 |
|---|---|---|
| `title` | 開始・続き・設定・終了 | `Game` |
| `slots` | セーブ 3 枠の選択・消去 | `title` |
| `pause` | 所持品・能力・記録・設定・タイトルへ | 入力 `pause` |
| `settings` | 画面・音・操作・割り当て | `title`、`pause` |
| `rest` | 灯鐘のメニュー（レベルアップ・移動・立つ） | `Game.rest_at` |
| `level_up` | 能力の強化 | `rest`、エダ |
| `travel` | 灯鐘どうしの移動 | `rest` |
| `shop` | 売買 | トルク |
| `forge` | 武器の強化 | トルク |
| `dialogue` | 会話 | `Npc` |
| `message` | 確認の問いと知らせ | 各所（`UiRoot.ask`） |
| `note` | 拾った記録。遊びは止まる | `Notices`（`Events.item_gained`） |
| `death` | 「鐘は、途絶えた」。`finished` を待って暗転する | `Game` |
| `disconnected` | コントローラーが外れた | `InputDevice` |
| `ending` | 結末と制作の表示。秒の表は `data/endings.json`、場面は `src/world/ending/`。足し方は [src/ui/ending/README.md](../../src/ui/ending/README.md) | `Game.play_ending` |

- UI は `Events`・`GameState`・`Player` の公開関数だけを読む。ゲームの値を UI の中に持たない。
- フォーカスが消えた状態を作らない。画面を開くたびに `get_first_focus()` へ移し、閉じたら前の画面の位置へ戻す。
- 文字の書体は `SystemFont`（`Yu Mincho` → `MS Mincho` → 既定）。書体の同梱はしない。

### 5.6 入力機器と設定（`src/autoload/`、担当 INP）

```gdscript
# InputDevice
enum Kind { KEYBOARD, XBOX, PLAYSTATION }
signal kind_changed(kind: Kind)
signal gamepad_lost
signal bindings_changed
signal bindings_rescued                                # 逃げ道の操作で、割り当てが初めに戻った
func get_kind() -> Kind
func get_glyph(action: StringName) -> Texture2D
func get_glyph_text(action: StringName) -> String      # 絵が無いときの文字
func get_glyph_parts(action: StringName) -> Array[GlyphMap.Part]   # 組み合わせも含む、左からの絵と重ねる文字
func rebind(action: StringName, event: InputEvent) -> StringName   # ぶつかったら変えずに相手の名前。無ければ &""。使えない入力なら action
func can_swap_binding(action: StringName, event: InputEvent) -> bool
func swap_binding(action: StringName, event: InputEvent) -> void   # 相手に、action の前の入力を渡す
func reset_bindings() -> void
func get_pad() -> int                                  # 使っているコントローラー。無ければ NO_PAD
func has_playstation_pad() -> bool
func vibrate(weak: float, strong: float, seconds: float) -> void   # 設定の強さを掛ける。強い振動の途中の弱い振動は出さない
func stop_vibration() -> void                          # ポーズ・切断・窓から離れたとき・終了では自動

# Settings
signal changed(key: StringName)
func get_value(key: StringName) -> Variant
func set_value(key: StringName, value: Variant) -> void
func get_default(key: StringName) -> Variant
func fit(key: StringName, value: Variant) -> Variant   # 使える値に直す（範囲・歩・型）
func reset_section(section: StringName) -> void        # input には割り当ても入る
func try_value(key: StringName, value: Variant) -> void   # 試す。end_trial まで、ファイルには前の値が残る
func end_trial(keep: bool) -> void
func save() -> void                                    # 変えて 1 秒で自分でも保存する
func follow_air(air: Environment) -> void              # 自分の世界を持つ絵（SubViewport）の空気にも、明るさを効かせる
```

設定のキー（`user://settings.cfg`。セーブ枠とは別）: `video/window_mode`、`video/render_scale`（0.5〜1.0、既定 0.77、FSR）、`video/quality`（low・medium・high）、`video/vsync`、`video/brightness`（0.6〜1.6）、`video/text_scale`（1.0〜1.3）、`video/show_fps`、`audio/master`、`audio/music`、`audio/sfx`、`audio/ambience`、`input/stick_deadzone`（既定 0.18）、`input/pad_sensitivity`、`input/mouse_sensitivity`、`input/invert_y`、`input/invert_x`、`input/vibration`（0〜1）、`input/bindings`、`game/camera_shake`（0〜1）。壊れていたら 1 つ前の設定、それも駄目なら既定に戻し、止まらない。知らないキーは捨て、範囲の外は端の値、型の違う物は既定。範囲と選ぶ物は `Settings.LIMITS`・`CHOICES`。ファイルは `SettingsFile`（書く順は `SaveFile` と同じ）、窓と描画へ移すのは `SettingsVideo`、割り当ての規則と書く形は `InputBindings`。

### 5.7 音（`src/audio/`、担当 AUD）

```gdscript
# AudioManager
func play_sfx(id: StringName, volume_db: float = 0.0) -> void              # 画面の音
func play_sfx_at(id: StringName, position: Vector3, volume_db: float = 0.0) -> void
func play_ui(id: StringName) -> void
func play_music(id: StringName, fade: float = 1.5) -> void                 # 同じ曲なら何もしない
func stop_music(fade: float = 1.5) -> void
func set_music_layer(layer: int, fade: float = 1.0) -> void                # 沈王の 2 段階目
func prepare_music(id: StringName) -> void                                 # 先に読む。始める瞬間を画に合わせるとき
func get_music_time() -> float                                             # 曲の、耳に届いている秒。画を曲に合わせる結末が使う
func set_music_paused(paused: bool) -> void                                # 今の曲をその場で止める・続ける
func set_ambience(id: StringName, fade: float = 2.0) -> void
func duck_music(db: float, seconds: float) -> void                         # 鐘の音を立てる
func stop_all() -> void                                                    # 終了前に必ず呼ぶ
func start_loop(id: StringName, owner_node: Node3D) -> void                # owner_node に付いて鳴り続ける
func stop_loop(id: StringName, owner_node: Node3D) -> void
func set_hit_chime(active: bool) -> void                                   # 清鐘の間、命中に澄んだ音を重ねる

class_name AmbienceZone extends Area3D                 # 部屋の響き・屋内・環境音と曲の切り替え
@export var room: StringName                           # data/audio_mix.json の rooms
@export var indoor: bool
@export var changes_place: bool                        # true なら下の 2 つに替える
@export var ambience: StringName
@export var music: StringName

class_name FootstepPlayer extends Node3D               # AnimDriver の events から鳴らす
func step(foot: StringName) -> void                    # 足元の Surface を調べて選ぶ
```

- バス: `Master` → `Music`・`SFX`（→ `Room`。3D の音と響き）・`Ambience`・`UI`。ID と実ファイルの対応は `data/sounds.json` と `data/music.json`、混ぜ方の値は `data/audio_mix.json`。この 3 つは `DataDB` でなく `src/audio/sound_library.gd` が読む。
- 無い ID は `push_warning` を 1 回だけ出し、無音で続ける（音の完成を待たずに製造できる）。
- 命中・受け流し・灯鐘の音は、`AudioManager` が `Events` を聞いて鳴らす。武器の振りと足音は `AnimDriver.action_event` から鳴らす（主人公の全部と敵の足音は `AudioManager` が自動でつなぐ。敵の振り・声は `EnemyBase`）。

### 5.8 セーブと進行（`src/autoload/`・`src/save/`、担当 SAV）

```gdscript
# GameState … 進行の唯一の正本。いつ何を呼ぶかは save.md 2 章
signal stats_changed                                   # 能力か、武器の強化が変わった
signal inventory_changed
func reset_new() -> void
func to_dict() -> Dictionary
func from_dict(data: Dictionary) -> void
func get_level() -> int
func get_stat(stat: Defs.Stat) -> int
func get_level_cost() -> int
func is_stat_full(stat: Defs.Stat) -> bool
func level_up(stat: Defs.Stat) -> bool                 # 残響が足りないか、能力が上限なら false
func get_max_health() -> float                         # 能力から決まる値。Player はここから読む
func get_max_stamina() -> float
func get_max_poise() -> float
func get_attack_power(weapon_id: StringName, plus: int = 0) -> float   # plus = 1 で、もう 1 段階強化した値
func get_art_power(art_id: StringName) -> float        # 共鳴の倍率を掛けた威力
func get_resonance_gain() -> float                     # 得るゲージに掛ける倍率
func get_derived(raise: int = -1) -> Dictionary[StringName, float]     # health・stamina・poise・attack・art・parry_gain。raise の能力を 1 上げた後の値も出せる
func preview_derived(steps: Dictionary[Defs.Stat, int]) -> Dictionary[StringName, float]   # 能力をまとめて上げた後の値
func get_echoes() -> int
func add_echoes(amount: int) -> void
func spend_echoes(amount: int) -> bool
func drop_echoes(region: StringName, position: Vector3) -> void    # 死亡。前の響き溜まりは消える。位置は SafeGround の値
func get_echo_pool() -> Dictionary                     # {} か {"region","position","amount"}
func collect_echo_pool() -> int
func get_item_count(id: StringName) -> int
func get_items() -> Dictionary[StringName, int]        # 武器と鐘技を除く
func add_item(id: StringName, count: int = 1) -> void  # 武器・鐘技の ID なら、使えるようになる
func remove_item(id: StringName, count: int = 1) -> bool               # 武器と鐘技は false
func use_echo_item(id: StringName) -> bool             # 残響の欠片を 1 つ使う
func get_shop_left(id: StringName) -> int
func buy_item(id: StringName) -> bool
func sell_item(id: StringName) -> bool
func get_owned_weapons() -> Array[StringName]
func get_current_weapon() -> StringName
func set_current_weapon(id: StringName) -> void
func get_weapon_level(id: StringName) -> int
func get_upgrade_cost(id: StringName) -> Dictionary[StringName, int]   # {"shards","echoes"}。最大なら {}
func upgrade_weapon(id: StringName) -> bool
func get_owned_arts() -> Array[StringName]
func get_current_art() -> StringName
func set_current_art(id: StringName) -> void
func get_heal_charges() -> int
func get_heal_max() -> int
func use_heal() -> bool
func refill() -> void                                  # 休息。回復数を満タンにする
func has_flag(id: StringName) -> bool
func set_flag(id: StringName, value: bool = true) -> void
func count_tolls() -> int                              # 打ち直した三つの鐘の数
func is_bell_lit(id: StringName) -> bool
func get_lit_bells() -> Array[StringName]              # 見つけた灯鐘
func get_last_bell() -> StringName
func set_last_bell(id: StringName) -> void             # 初めての灯鐘なら Events.bell_lit を出す
func get_resume_region() -> StringName                 # 再開・復帰する区域
func get_play_seconds() -> float

# SaveManager
signal saved(slot: int)
signal save_failed(slot: int, reason: String)
func get_slot_info(slot: int) -> Dictionary            # {"state": "empty"|"ok"|"broken"|"newer", "level", "echoes", "tolls", "region", "place", "play_seconds", "saved_at", "recovered"}。place は、続きから立つ所の名前
func get_latest_slot() -> int                          # 「続きから」の枠。無ければ 0
func start_slot(slot: int) -> bool                     # 新しい旅。消して、初めに戻して、最初の記録を書く
func save_slot(slot: int) -> bool                      # その場で書き終える
func load_slot(slot: int) -> bool                      # 成功すると GameState に入り、使う枠になる
func delete_slot(slot: int) -> void
func get_active_slot() -> int                          # 1〜3。無ければ 0
func set_active_slot(slot: int) -> void                # 頼まれた保存を書き終えてから替える。0 で枠を離れる
func request_autosave(at_once: bool = false) -> void   # 1 秒以内の重複はまとめる。死亡は true（待たない）
func flush() -> void                                   # 頼まれた保存を今すぐ書き終える

class_name SafeGround extends Node                     # 主人公の子に置く。最後に立っていた安全な床
func get_region() -> StringName
func get_position() -> Vector3
```

### 5.9 ワールド（`src/world/`、担当 WLD）

```gdscript
class_name LevelRoot extends Node3D                    # 各区域のシーンの根
@export var region_id: StringName
@export var far: Array[StringName]                     # 見える遠景（FarScenery の名前）
func get_marker(marker_id: StringName) -> Transform3D  # Markers の下の Marker3D
func has_marker(marker_id: StringName) -> bool
func get_spawn_point(spot_id: StringName) -> Transform3D   # 灯鐘の ID なら RestBell.get_spawn、無ければ同じ名前の印
func find_free_spot(at: Transform3D) -> Transform3D    # 真下の床の上で、敵から離れた所
func reset_actors() -> void                            # 敵を戻す（全区域）。グループ resettable の reset() を呼ぶ。倒したボスは、ボスの部屋が印を見て戻さない
func get_director() -> EnemyDirector

class_name LevelLoader extends Node
signal region_ready(region_id: StringName)             # 裏の用意が終わった
signal region_changed(level: LevelRoot)
func preload_region(region_id: StringName) -> void     # 裏で読んで組む。いつも 1 つずつ。ほかを読んでいれば、その後に始まる。何度呼んでもよい
func drop_preload(region_id: StringName) -> void
func enter_region(region_id: StringName) -> void       # 直接の移動。前の区域を外してから足す。await の後、床も敵もそろっている。人は Game.go_to が置く
func cross_region(region_id: StringName) -> void       # 境の通路での入れ替え。RegionGate だけが呼ぶ
func unload() -> void                                  # タイトルへ戻るときと結末の前。戻った後は、裏で何も組んでいない
func get_current() -> LevelRoot
func is_ready(region_id: StringName) -> bool
func is_settled() -> bool                              # 移動の途中でなく、敵がそろった
func get_sky() -> LevelSky                             # blend_to(environment, 秒) で、区域の中でも空気を変えられる

# 下の物の置き方は src/world/objects/README.md
class_name RestBell extends Interactable               # 灯鐘
@export var bell_id: StringName
func get_spawn() -> Transform3D
static func find(level: LevelRoot, id: StringName) -> RestBell   # 無ければ null
func get_view() -> RestView                            # 休む間のカメラの位置。CameraRig.set_override へ渡す
func greet() -> void                                   # 渡って着いたとき、小さく鳴る

class_name TollBell extends Interactable               # 打ち直す三つの鐘。2 度目からは鳴るだけ
@export var flag_id: StringName                        # &"a.bell.rung" など
func is_rung() -> bool

class_name Pickup extends Interactable
@export var item_id: StringName
@export var count: int = 1
@export var flag_id: StringName                        # 拾った印。例 &"b.pickup.shard_02"
@export var look_offset: Vector3                       # 台の上の物。原点は手前の床、光だけを上げる
static func drop(item: StringName, amount: int, at: Vector3, parent: Node3D) -> Pickup   # 敵の落とす物。印なし

class_name Door extends Interactable                   # 扉と近道。鍵は無い（D-012）
@export var flag_id: StringName                        # 開いた印
@export var open_side_only: bool = false               # +Z の側からだけ。反対側では「こちらからは開かない」
@export var bolted: bool = false                       # 閂
@export var needs: Array[StringName]                   # この印が全部立つと開く（鐘の門）。手では開かない
@export var gate_door: NodePath                        # 境の通路の RegionGateDoor に案内と印を付けるとき
func set_open(open: bool, instant: bool) -> void
func is_open() -> bool

class_name LockedNote extends Interactable             # 調べると、開かない理由の文が出る所
class_name BreakWall extends Node3D                    # 壊れる壁・石板。fragile なら武器や突進でも割れる
signal broken
func take_shockwave(from: Vector3) -> void             # 響撃を受けた。Hurtbox（enemy_hurt）からも届く
class_name FogGate extends Interactable                # 霧の壁。BossArena が使う
signal entered(player: Player)
signal left(player: Player)
func seal() -> void                                    # 戦いの間。unseal で戻り、dissolve で消える
func unseal() -> void
func dissolve() -> void
class_name Lift extends Node3D                         # 昇降機。グループ resettable
signal arrived(at_top: bool)
func send(to_top: bool) -> void
class_name Lever extends Interactable                  # 梃子。Lift が置く
signal pulled(player: Player)


class_name EchoPool extends Interactable               # 響き溜まり。LevelRoot が出し入れする
func vanish() -> void

class_name KillZone extends Area3D                     # 落下死。入った敵も死ぬ。カメラは下りるのをやめて見下ろす
@export var water: bool                                # 深い水。飛沫を上げて沈む
@export var water_y: float
class_name RegionGate extends Node3D                   # 区域の境（11 章）。グループ region_gate
func get_region_at(at: Vector3) -> StringName          # 通路の中の点が、どちらの区域の側か。外なら &""。SafeGround が使う
func is_middle(at: Vector3) -> bool                    # 中央か。ここの響き溜まりは両方の区域に置く
@export var region_a: StringName                       # DoorA の側。region_b は DoorB の側
@export var flags_a: Array[StringName]                 # この印が全部立つまで DoorA は開かない。flags_b も同じ
func keep_open(from_start: bool = false) -> void       # 印がそろったら、今の区域の側の扉を離れても閉じない。GateReveal が呼ぶ
class_name RegionGateDoor extends Node3D               # 通路の端の扉。part = door_2・door_4・tide_gate_4 など
@export var rise: float = 0.0                          # 0 より大きければ、回さず真上へ開く（潮門）
class_name FirstLook extends Node3D                    # 近道を初めて出た時に 1 回だけ、CameraRig.recenter(向き) で target のほうを見せる
class_name GateReveal extends Camera3D                 # 鐘を打った後、離れた門が開く画を 1.5 秒見せる。追われている間は見せない
class_name ShownItem extends Node3D                    # 拾う前から見えている品（台に刺した大鉈など）。見た目だけ
class_name SoundSpot extends Marker3D                  # 置いた所で、間をあけて鳴り続ける音（時計・軒の小鐘）
# AmbienceZone は 5.7
class_name FinalChoice extends Interactable            # 結末を選ぶ所。綱と張り出しの先
@export var ending_id: StringName                      # &"knell" か &"silence"
@export var bell: NodePath                             # GreatBell。is_rope_down() になるまで選べない
@export var reach: float                               # 選べる範囲の半径 m
```

区域のシーンの形（全区域で同じ）:

```text
<region_id> (LevelRoot)
├─ Geometry      … 部屋の表から組んだ <region_id>_geometry.scn（11 章。手で直さない）
├─ Props         … 表に書けない小物。子の名前を部屋の ID にすると、部屋と一緒に見せ消しされる
├─ Lights        … 光（同上）と WorldEnvironment・月・補助光（この 3 つは読み込むときに LevelSky が引き取る）
├─ Navigation    … NavigationRegion3D（焼いた結果を .tres で持つ）
├─ Spawns        … EnemySpawn
├─ Interactables … RestBell、Pickup、Door、碑文、NPC
├─ Zones         … KillZone、RegionGate、AmbienceZone、BossArena
├─ Markers       … Marker3D（復帰・移動・演出の位置）
└─ EnemyDirector
```

### 5.10 NPC（`src/npc/`、担当 NPC）

```gdscript
class_name Npc extends Interactable                    # シーンは src/npc/npc.tscn。+Z が正面
@export var npc_id: StringName                         # &"eda" &"tolk" &"pilgrim"
@export var place: StringName                          # いる部屋。&"a_e" など。会話の places と合わせる
@export var hidden_parts: PackedStringArray            # 消しておく持ち物（巡礼の荷など）
func get_dialogue_id() -> StringName                   # フラグから今の会話を選ぶ。話すことが無ければ空（案内も出ない）
func is_talking() -> bool
func reset() -> void                                   # 今ここにいる人かを決め直す（休息・復帰で LevelRoot が呼ぶ）
func get_eye() -> Vector3                              # 顔の位置
```

`NpcRoster`（static）が、だれがどの部屋にいるかを `data/npcs.json` の `places` と印から 1 か所に決める。`settle()` は `Game` が休息と復帰で呼び、`get_place(id)`・`is_at(id, place)` は `Npc` と `NpcPresence`（人と一緒に出入りする物の親。`npc_id`・`place`・`while_away`）が聞く。切り替わるのは、休息・復帰・区域に入った時だけ。

会話は `data/text/dialogue.json`（1 会話 = 条件の印 + 行の並び + 立てる印）、人ごとの値と、会話の後に開く画面は `data/npcs.json`。人と会話の足し方は [src/npc/README.md](../../src/npc/README.md)。

**会話**: 調べるボタン → 間を取って向き合う → `set_scripted(true)`、カメラが 2 人の斜めへ → 画面 `dialogue` → 聞き終えたら印 → `opens` の画面（エダは `level_up`）か、選んだ画面（トルク）→ 閉じたら `set_scripted(false)`、カメラが背後へ戻る。

| 重なり | 扱い |
|---|---|
| 気づいた敵が近い | 案内が出ず、話せない（D-020） |
| 話の途中・後の画面・確認の板で攻撃を受ける | 全部閉じて、すぐ操作が戻る。途切れた会話の印は立てず、次に初めから聞ける |
| 戻るボタンで飛ばす | 印は立つ。後の画面は開かない |
| 話の途中で倒れる | 会話が閉じ、普段どおりの死亡と復帰 |
| 話の途中の Start・窓から離れる | 何も起きない。窓から離れたままなら、操作が戻った所でポーズが開く |
| コントローラーが外れる | 知らせが重なり、つなぎ直すと同じ文から続く |
| 主人公に斬られる | 傷つかない。手を止めて顔を上げ、仕事に戻る。何度斬っても話せる |

### 5.11 効果（`src/fx/`、担当 FX）

```gdscript
# Fx
func spawn(id: StringName, position: Vector3, direction: Vector3 = Vector3.UP) -> void
func attach(id: StringName, to: Node3D, seconds: float) -> void
func warn_flash(actor: ActorBase, seconds: float) -> void   # 防げない攻撃の赤橙の光
func spawn_sized(id: StringName, position: Vector3, direction: Vector3, size: float) -> void
func attach_sized(id: StringName, to: Node3D, lift: Vector3, size: float) -> void   # 1 度だけ。to についていく
var feel: FeelDirector                                      # play_on_player(種類, 倍率)・play_refill・play_level_up・play_forged
var echoes: EchoMotes                                       # 残響の粒。gather(点の並び, 主人公, 残響の数, 着いた時の手応え)・rise（足もとから）
func detach(to: Node3D) -> void                             # to についている効果を消す。敵の技の終わりには EnemyCombat.finish が呼ぶ
func keep_look(id: String, look: BaseMaterial3D) -> void    # コードで作った材質の描き方を、捨てられないように持っておく
func add_trails(actor: ActorBase) -> void                   # Hitboxes の刃（カプセル）に軌跡を付ける。敵は ENM が呼ぶ

class_name RingWave extends Node3D                          # 広がる輪の攻撃（響撃・鐘割り・ボスで共用）。src/fx/ring_wave.gd
signal finished
enum Form { FLOOR, UPRIGHT }                                # 床を伝う／前を向いた面の中を縦に広がる
var form: Form = Form.FLOOR                                 # 下の値は start の前に決める
var arc: float = 180.0                                      # 広がり。前（縦では真上）からの片側の度
var hit_span: Vector2                                       # 当たる区間。中心からの距離 m の始まりと終わり
var ignores_walls: bool = false
var tint: Color                                             # 透明なら自動: 敵の防げない輪は赤橙、ほかは響きの青
var glow: float = 1.0
var linger: float = 0.18                                    # 広がり切った輪が、その場に残って消える秒（当たらない）。響撃は 0.4 で、届く端を読ませる
var flash: float = 2.5                                      # 出た瞬間の中心の光
func start(hit: HitData, max_radius: float, speed: float, height: float, thickness: float) -> void   # hit が null なら見た目だけ
func fade_out() -> void
func get_front() -> float
```

`RingWave` の使い方（敵とボスは `EnemyCombat.fired` で受け取った `hit` を渡す）:

```gdscript
var ring := RingWave.new()
level.add_child(ring)                    # 撃った者の子にしない（一緒に動いてしまう）
ring.global_position = 床の上の中心        # 向き（−Z が前）は arc を絞るときと、縦の輪のときに決める
ring.start(hit, 20.0, 9.0, 1.2, 0.8)     # 半径・速さ・高さ・幅
```

- 広がり切る、全部が壁に当たる、撃った者が倒れるか消える、のどれかで自分で消える。ボスの輪は、足したときにグループ `boss_shot`（`BossBase.SHOT_GROUP`）へ入れると、段階の変わり目で消える。
- 床の輪は 0.5 m までの段と坂に沿い、壁（レイヤー 1）に着いた区切りはそこで止まる。見えている輪と当たる所は同じ。
- `hit` の `position`・`direction`・`stops_attacker` は、相手ごとに輪が入れる。

`id`: `spark`（盾・金属）、`splash`（水と飛沫）、`salt_burst`、`parry_ring`、`shield_mark`、`ember`（火が砕ける）、`douse`（火が消える）、`heal`（澄み水が効いた）、`refill`（灯鐘で満たされた）、`dust`、`bell_glow`（胸の小鐘が光る）。粒子は `GPUParticles3D`、同時 24 個まで。

- 効果 1 種は `src/fx/effects/<ID>.tscn`（根は `FxEffect`）。`pool_size` の数だけ始めに作って使い回し、足りなければいちばん古い物を使い直す。足すときは `fx.gd` の `IDS` にも書く。
- 今の上限: `spark` 3、`splash` 4、`salt_burst` 4、`dust` 3、火の粉 `ember` 3、消えた火の湯気 `douse` 2、砕けた石の粉 `rubble` 2、壁を突いた塩 `salt_spray` 2、崩れ落ちる塩 `salt_fall` 4、`heal` 2、`refill` 2、`bell_glow` 3、`parry_ring` 2、`shield_mark` 3、赤橙の光 3。
- **残響の粒 `EchoMotes`** は 1 枚の MultiMesh で、同時に 200 粒まで。倒した敵の骨の位置から胸の小鐘へ流れ込み（民 20 で 17 粒、鐘割り 160 で 38 粒、ガルム 800 で 72 粒）、倒れたときは胸から響き溜まりへ落ちる。1 回は 1.5 秒以内。敵とボスは `Events.enemy_died` を出すだけでよい。
- 胸の小鐘の光 `bell_glow` の輪は、ごく薄くしておく。はっきりした輪は `parry_ring`（致命を入れられる印）だけ。
- 描き方の用意: 初めて区域に立つ暗転の間に、`Fx` が全部の効果・残響の粒・`RingWave` を見えない大きさで 1 度描く。`IDS` に足した効果は、自動でここに入る。出るたびに作る灯持ちの火の玉と火だまりは、見本（`FireShell.make_look`・`FirePool.make_sample`）を置く。区域とボスのシェーダー 21 種と透けた扉は `src/world/level_warm.gd` が置く。**区域で使う新しいシェーダーを作ったら、この表に足す。** ドライバが見たことのないシェーダーは、初めて描く瞬間に 0.1〜1.7 秒止まる（遊ぶ人の PC での 1 回目に、必ず起きる）。体の材質をコードで写して光らせる物（槍兵の目地・ボスの武器・イゼルの固まり）は `src/fx/look_warm.gd` が、主人公の体に着せて置く。人と敵の材質は画像の使い方と裏表が全部同じなので、これで足りる。**写した材質の `emission_enabled`・`disable_fog`・`transparency` などの新しい組み合わせを作ったら、ここに足す。** 用意から漏れた物は、出た瞬間に 1 コマ 20〜80 ms 止まる（写した材質の分は `PIPELINE_COMPILATIONS_*` に出ない。1 コマの内訳で、`_process` と描画の間が長くなる）。見分け方は `Performance.PIPELINE_COMPILATIONS_SURFACE` の増え方。
- 火の光は `FireLight`（`strength` に明るさを書く）を使う。`Fx.fire_lights` が、カメラに近い 5 つだけを灯し、影は提灯 1 つに絞る。床と屋根（`SHELL_LAYER`）は、灯の影に描かない。`OmniLight3D` を直に置かない。鐘割りの割れ目の赤橙も、色を変えた `FireLight`。
- 命中・着地・死亡の手応えは `FeelDirector`（`Fx` の子）が `Events` と主人公のシグナルを聞き、`data/feel.json` の 1 行を選んで、効果・揺れ・振動をまとめて 1 回出す。ほかの部品は、命中のために `shake` や `vibrate` を呼ばない。

## 6. 衝突レイヤー・グループ・ID・フラグの名前

### 6.1 3D 物理レイヤー

| 番号 | 名前 | 載せるもの | 調べる側（mask に入れる） |
|---|---|---|---|
| 1 | `world` | 地形・建物。カメラも遮る | 体、カメラ、視線、飛び道具 |
| 2 | `world_low` | 手すり・瓦礫など。体だけ止め、カメラは通す | 体 |
| 3 | `player_body` | プレイヤーの体 | 敵の体、トリガー |
| 4 | `enemy_body` | 敵の体 | プレイヤーの体、敵の体 |
| 5 | `player_hurt` | プレイヤーの `Hurtbox` | 敵の `Hitbox`・飛び道具 |
| 6 | `enemy_hurt` | 敵と壊れる物の `Hurtbox` | プレイヤーの `Hitbox`・響撃 |
| 7 | `interactable` | `Interactable` | プレイヤーの調べる範囲 |
| 8 | `trigger` | `KillZone`・`AmbienceZone`・`BossArena` の `Area3D`（mask は 3。`KillZone` だけは 3 と 4） | — |
| 9 | `arena_wall` | ボス戦の霧の壁 | 体 |

`Hitbox` は体を持たず、調べるだけ。床の材質は `StaticBody3D` のメタデータ `surface`（`stone`・`water`・`sand`・`wood`・`metal`）。無ければ `stone`。

### 6.2 グループ

`player`、`enemy`、`boss`、`lockable`（ロックオンの候補）、`rest_bell`、`resettable`（`reset()` を持ち、休息で戻る物）、`water_surface`。

### 6.3 ID

| 種類 | ID |
|---|---|
| 区域 | `a_shore`（弔いの岸）、`b_town`（沈み街）、`c_crypt`（塩の墓所）、`d_tower`（大鐘楼） |
| 灯鐘 | `bell_a1`、`bell_b1`、`bell_b2`、`bell_c1`、`bell_d1` |
| 敵 | `risen_folk`、`risen_soldier`、`salt_lancer`、`lantern_bearer`、`bell_breaker` |
| ボス | `garum`、`izel`、`oldren` |
| 武器・盾 | `keeper_sword`（鐘守の直剣）、`cleaver`（大鉈）、`long_spear`（長槍）、`royal_sword`（王の剣）、`keeper_shield` |
| 鐘技 | `art_shockwave`（響撃）、`art_clear`（清鐘） |
| NPC | `eda`、`tolk`、`pilgrim` |
| 道具 | `bell_shard`（鐘片）、`echo_small`・`echo_large`（残響の欠片）、`clear_vessel`（澄み水の最大 +1）、`key_*`、`note_*`（記録） |
| 曲 | `title`、`shore`、`town`、`crypt`、`tower`、`boss`、`oldren`、`ending` |

### 6.4 フラグ

`<区域の頭文字>.<種類>.<名前>`。種類は `pickup`・`door`・`shortcut`・`boss`・`bell`・`npc`・`secret`・`read`・`ending`。例 `b.shortcut.lift_to_shore`。

進行の要: `a.bell.rung`、`b.bell.rung`、`c.bell.rung`（三つの鐘を打ち直した印）。3 つそろうと `d_tower` の扉が開く。結末: `d.ending.knell`・`d.ending.silence`（始めた印）、`d.ending.resume`（次は大鐘の間の前から。灯鐘で休むか渡るか、別の区域に入ると下りる。save.md 2 章）。

## 7. 入力アクション

ゲーム中（vision.md 5 章の表をそのまま実装する）:

| アクション | コントローラー | キーボード・マウス |
|---|---|---|
| `move_left` `move_right` `move_forward` `move_back` | 左スティック | A D W S |
| `look_left` `look_right` `look_up` `look_down` | 右スティック | （マウスの移動は別に読む） |
| `attack_light` | RB | 左クリック |
| `attack_heavy` | RT（軸、しきい値 0.5） | Shift + 左クリック |
| `guard` | LB | 右クリック |
| `parry` | LT（軸、しきい値 0.5） | F |
| `dodge` | B（0.22 秒未満で回避、以上でダッシュ） | Space（同じ） |
| `lock_on` | R3 | Q、中クリック |
| `lock_left` `lock_right` | 右スティックを弾く | マウスの左右 |
| `interact` | A | E |
| `heal` | X | R |
| `bell_art` | Y | C |
| `art_next` | 十字キー上 | 1 |
| `weapon_prev` `weapon_next` | 十字キー左・右 | 2・3 |
| `pause` | Start | Esc |

画面の中: `ui_up` `ui_down` `ui_left` `ui_right`（十字キー・左スティック・矢印・WASD）、`ui_accept`（A・Enter・E・左クリック）、`ui_cancel`（B・Esc）、`ui_tab_left` `ui_tab_right`（LB・RB、Z・X）、`ui_detail`（Y・C）。

- **Shift + 左クリックは `attack_light` も同時に反応する。** `PlayerInput` は `attack_heavy` を先に調べ、成立したら `attack_light` を捨てる。
- 画面を閉じた A・B の押下が、そのまま調べる・回避にならないよう、画面が閉じたフレームで `PlayerInput.clear_buffer()` を呼び、ボタンが離されるまで無視する。
- 移動の遊びは `Input.get_vector` の第 5 引数に `Settings` の値を渡す。アクション側の遊びは 0.05 にする。
- 絵の切り替え: スティックは 0.3 以上、マウスは 1 フレーム 4 px 以上で「触った」とみなす（揺れによる点滅を防ぐ）。PlayStation は機器名（`Input.get_joy_name` に `PS`・`DualSense`・`DualShock`・`Sony`）で見分ける。

## 8. イベントの流れ

### 8.1 `Events` のシグナル（全部）

```gdscript
signal player_spawned(player: Player)
signal player_died(position: Vector3)
signal hit_landed(hit: HitData, result: HitResult)
signal critical_landed(attacker: ActorBase, target: ActorBase, kind: Defs.CriticalKind)   # 刺さり切った。hit_landed は出ない
signal critical_pulled(attacker: ActorBase, target: ActorBase, kind: Defs.CriticalKind)   # 刃が抜けた
signal enemy_died(enemy: EnemyBase, echoes: int)
signal boss_started(boss: BossBase)
signal boss_phase_changed(boss: BossBase, phase: int)
signal boss_ended(boss_id: StringName, defeated: bool)
signal lock_target_changed(target: ActorBase)
signal echoes_changed(total: int, delta: int)
signal echo_pool_changed(exists: bool)
signal heal_charges_changed(current: int, maximum: int)
signal weapon_changed(weapon_id: StringName)
signal art_changed(art_id: StringName)
signal item_gained(item_id: StringName, count: int)
signal bell_lit(bell_id: StringName)
signal bell_rested(bell_id: StringName)
signal flag_changed(flag_id: StringName, value: bool)
signal region_entered(region_id: StringName)
signal interact_target_changed(target: Interactable)
signal ending_started(ending_id: StringName)
```

### 8.2 主な流れ

**命中**: `Hitbox` が相手を見つける → `Hurtbox.take_hit` → `ActorBase.receive_hit` が結果を決める → 攻撃側と防御側が `freeze` → `Events.hit_landed` → `FeelDirector` が効果（`Fx`）・揺れ（`CameraRig`）・振動（`InputDevice`）を出し、音は `AudioManager` が聞いて鳴らす。

**死亡**: `Player.died` → `GameState.drop_echoes`（位置は `SafeGround`）→ `request_autosave(true)` → `DEAD`、戻る区域が別なら裏で読み始める → 1.0 秒後に画面 `death`（1.9 秒。開いて 0.4 秒からは決定で飛ばせる）→ 暗転 0.5 秒 → `refill` → `LevelLoader.enter_region`（最後の灯鐘の区域。まだ打っていなければ始まりの区域の開始点。敵が戻る）→ `Player.spawn_at` → `PLAYING` → 明転 0.7 秒。操作できるまで 3.8 秒、飛ばせば最短 2.2 秒（別の区域でも同じ。上限は 8 秒）。ボスの部屋は `player_died` を自分で聞く。

**落下死**: `KillZone` → 体力を 0 にして上と同じ。響き溜まりは、最後に 0.5 秒以上立っていた安全な床に置く。

**休息**: 調べるボタン → 主人公が `strike_bell` で打つ → 0.70 秒に `RestBell.interact` → `Game.rest_at`（`set_scripted(true)`。`set_control_enabled(false)` は使わない。姿勢が待機に戻るため）→ `GameState.set_last_bell`（初回だけ `bell_lit` が出る）・`refill` → 体力・ゲージ全快（`Player.restore`）→ `reset_actors` → `request_autosave` → ひざまずいたら（`Player.is_kneeling`）画面 `rest`（`params` の `bell` に灯鐘の ID）→ 画面が全部閉じたら、`Game` が自分で `finish_rest`（`await Player.stand_up()` → `set_scripted(false)`）。打った後は、立ち終わるまで攻撃を受けない。画面 `rest` のファイルがまだ無い間は、1.2 秒ひざまずいて立つ。

**ボス**: 霧に入る → `BossArena` が霧を閉じる → 登場（2 回目からは無し）→ `start_fight` → `boss_started`（曲・体力の棒）→ 撃破なら、同じフレームで `set_flag(defeat_flag)`・残響・`boss_ended(true)`（保存が続く）→ 撃破の演出 → 4.5 秒後に霧が消える。プレイヤーが死ねば `abort_fight`・`boss_ended(false)`、復帰の `reset_actors` でボスと霧が戻る。相打ちは撃破になる（[combat.md](combat.md) 14 章）。

**ポーズ**: 止められるのは `PLAYING` の間だけ。会話・休息・死亡・暗転の間は、Start も窓から離れることも何も起こさない。止まるのは `World` と効果と世界の音、止まらないのは画面と曲・環境音（−8 dB、こもらせる）。窓から離れると画面 `pause` が開く。休息や死亡の途中で離れたら、遊びに戻った所で開く。

**切断**: `Input.joy_connection_changed` → `InputDevice.gamepad_lost` → 画面 `disconnected`（遊んでいれば止まる）。再接続か、別の機器の決定で閉じ、止めていたのがこの知らせだけなら `pause` を開いて戻る。会話・休息・死亡の間は表示だけ出し、流れは裏で進む。

## 9. データの形式（`data/`）

形式は JSON に統一する。Blender の Python と Godot が**同じファイルを読める**ので、動きの時刻と判定の時刻がずれない。読み込みは `DataDB` だけが行い、`FileAccess.get_file_as_string` と `JSON.parse` を使う（読めなかった行の番号を知らせるため）。JSON は Godot の素材ではないので、書き出しの設定の `include_filter` に入れる（14 章）。

### 9.1 ファイルと担当

| ファイル | 内容 | 担当 |
|---|---|---|
| `data/moves/<ID>.json` | クリップと技の時刻（9.2） | `player` と `risen_folk` は CORE-7。ほかはそのキャラクターのクリップを作る CHR の行が作り、行動の選び方の値は ENM・BOS の行が足す |
| `data/player.json` | 主人公の移動・回避・消費・入力・受け流し・被弾・回復の値（型 `PlayerTuning`）と、物の使い方（型 `InteractData`） | CORE-7 が作り PLY が更新 |
| `data/camera.json` | カメラとロックオンの値（型 `CameraTuning`） | CAM |
| `data/feel.json` | 手応え（停止・揺れ・振動・効果）の表（型 `FeelData`） | FX |
| `data/weapons.json`、`data/bell_arts.json`、`data/growth.json` | 武器・盾、鐘技、能力とレベルの費用 | CORE-7 |
| `data/enemies.json`、`data/bosses.json` | 敵・ボスの数値と行動 | CORE-7 が作り ENM・BOS が更新 |
| `data/regions.json` | 区域の倍率・曲・シーンのパス | CORE-7 が作り WLD が更新 |
| `data/npcs.json` | 話せる人の動き・体・会話の後に開く画面（型 `NpcData`） | NPC |
| `data/endings.json`、`data/text/ending.json` | 結末の秒の表（型 `EndingData`）、結びの文と制作の表示 | END |
| `data/items.json`、`data/shop.json` | 道具の名前・説明、売り物 | DOC-2 の内容を SAV-3 が入れる |
| `data/text/ui.json`、`dialogue.json`、`notes.json` | 文言 | DOC-2 の内容を UI・NPC が入れる |
| `data/sounds.json`、`data/music.json`、`data/audio_mix.json` | 音の ID とファイル、混ぜ方の値 | AUD |

### 9.2 技の時刻の持ち方

```json
{
  "format": 1,
  "character": "player",
  "clips": {
    "run_f": { "length": 0.70, "loop": true, "speed": 4.6, "events": [[0.0, "foot", "L"], [0.35, "foot", "R"]] },
    "sword_light_1": { "length": 0.95, "loop": false }
  },
  "moves": {
    "sword_light_1": {
      "clip": "sword_light_1",
      "active": [[0.30, 0.42]],
      "hitbox": "weapon",
      "cancel_attack": 0.52,
      "cancel_dodge": 0.55,
      "cancel_move": 0.75,
      "next": "sword_light_2",
      "track_until": 0.22,
      "lunge": [0.20, 0.42, 0.7],
      "mult": 1.0,
      "stamina": 18,
      "poise": 20,
      "guard_stamina": 0,
      "guardable": true,
      "parryable": false,
      "weight": "light",
      "hit_stop": 0.06,
      "armor": [],
      "events": [[0.27, "sfx", "swing_sword"], [0.36, "foot", "L"]]
    }
  }
}
```

- 時刻はすべてクリップの先頭からの秒。`active` は判定の `[開始, 終了]` の並び。開始と終了が同じなら「その瞬間に飛び道具や輪を出す」。
- `events` は `[秒, 名前, 値]` の並び。`moves` にも `clips` にも書ける（移動の足音などは `clips`）。ループでは 1 周ごとに出る。技では両方が出るので、同じ物を 2 か所に書かない。
- `speed` はそのクリップが滑らない移動速度（m/s）。`play_loop` の `speed_scale` = 実際の速さ ÷ `speed`。
- 溜められる技は `"hold_at"`（止める時刻）、`"hold_max"`（最長）、`"charged_mult"`、`"charged_poise"` を足す。
- 敵の技は `mult` の代わりに `damage`、行動の選び方として `"range": [最小, 最大]`、`"weight_ai"`、`"weight_guarded"`（相手が盾を構え続けているとき）、`"cooldown"`、`"angle"` を足す。盾を持つ敵は、盾が体を隠す区間 `"guard": [[開始, 終了]]`。受け流せるのが一部だけの技は `"parryable": [false, true]` のように判定の順に書く。
- 省略できるキー: `"damage_type"`（`physical`・`resonance`・`fire`。既定 `physical`）、`"evadable"`（既定 true。火だまりのような場だけ false）。`guardable` も `parryable` と同じく、判定の順の並びで書ける。`weight` は `light`・`heavy`・`knockdown`。
- `lunge` は `[開始, 終了, 進む距離 m]`、`armor` は `[[開始, 終了, 踏ん張りの量]]`、`angle` は正面からの片側の度（既定 180）。必須のキーは `clip` と `active` だけ。`MoveData` では `[a, b]` を `Vector2`、`[a, b, c]` を `Vector3`、`guardable` と `parryable` を判定と同じ数の `Array[bool]` で持つ（`is_guardable(番号)`・`is_parryable(番号)` で読む）。
- **Blender 側**は同じファイルの `length` と `active` を読み、打撃の姿勢を `active` の開始〜終了に合わせてキーを打つ。時刻を Blender のスクリプトに直接書かない。
- 数値の正本は [combat.md](combat.md)。表を変えたら JSON も同じ依頼で直す。

### 9.3 `DataDB` と型

```gdscript
# DataDB
func get_move(character: StringName, move_id: StringName) -> MoveData      # 無ければ null と push_error
func get_clips(character: StringName) -> Dictionary                        # 名前 → {"length","loop","speed","events"}
func get_sway(character: StringName) -> Array                             # 12.1 の sway。無ければ空
func get_player() -> PlayerTuning                                          # data/player.json の player
func get_interaction(id: StringName) -> InteractData                       # 同じファイルの interactions
func get_camera() -> CameraTuning                                          # data/camera.json
func get_feel(id: StringName) -> FeelData                                  # data/feel.json
func get_weapon(id: StringName) -> WeaponData
func get_shield() -> ShieldData
func get_art(id: StringName) -> BellArtData
func get_enemy(id: StringName) -> EnemyData
func get_enemy_tuning() -> EnemyTuning                                     # data/enemies.json の common
func get_boss(id: StringName) -> BossData
func get_npc(id: StringName) -> NpcData                                    # data/npcs.json
func get_region(id: StringName) -> RegionData
func get_item(id: StringName) -> ItemData
func get_growth() -> GrowthData
func get_shop() -> Array[Dictionary]
func get_text(key: StringName) -> String                                   # 無ければキーをそのまま返す
func get_dialogue(id: StringName) -> Dictionary
func get_ids(kind: StringName) -> Array[StringName]                        # weapon・art・region・item・dialogue の ID の全部
```

起動時に全部のファイルを読む。誤りは、ファイル名とキー名つきの `push_error` で知らせ、既定値のまま続ける（落ちない）。まだ作られていないファイルは誤りにせず、debug のログに `DataDB: まだ無いファイル` として並べる。無い ID を求められたら `push_error` を 1 回だけ出し、`get_move` は null、ほかは既定値を返す。ファイルの形と行の足し方は [data/README.md](../../data/README.md)。

`PlayerTuning`・`InteractData`・`CameraTuning`・`FeelData`・`MoveData`・`WeaponData`・`ShieldData`・`BellArtData`・`EnemyData`・`EnemyTuning`・`BossData`（`extends EnemyData`）・`NpcData`・`RegionData`・`ItemData`・`GrowthData` は `src/core/data/` の `RefCounted`。フィールドの名前は JSON のキーと同じにし、`static func from_dict(id: StringName, source: Dictionary)` を持つ。知らないキーと欠けた必須キーは `push_error`。`moves` 以外のキーの一覧は [data/README.md](../../data/README.md) の表（値は combat.md の表のとおり）。`MoveData` 以外は、キーとフィールドを名前で結ぶ共通の部品 `DataRow` を継ぐ。ボスの段階 1 つは `BossPhaseData`。

## 10. セーブの形式と版

`user://saves/slot_1.json`〜`slot_3.json`（英数字と記号だけの JSON。3 KB ほど）。壊れ方ごとの結果と抜け道の点検は [save.md](save.md)。

```json
{ "version": 1, "serial": 12, "saved_at": "2026-12-24T09:00:00", "checksum": "<'version|serial|saved_at|body_text' の SHA-256>", "body_text": "<下の内容を JSON 文字列にしたもの>" }
```

```json
{
  "play_seconds": 1234.5,
  "last_bell": "bell_a1",
  "bells": ["bell_a1"],
  "stats": { "vitality": 12, "endurance": 11, "strength": 13, "resonance": 10 },
  "echoes": 340,
  "echo_pool": { "region": "b_town", "position": [12.0, 3.5, -40.0], "amount": 210 },
  "items": { "bell_shard": 3, "clear_vessel": 1 },
  "shop_bought": { "bell_shard": 1 },
  "weapons": { "keeper_sword": 1 },
  "current_weapon": "keeper_sword",
  "arts": ["art_shockwave"],
  "current_art": "art_shockwave",
  "heal_charges": 2,
  "flags": ["a.boss.garum", "a.bell.rung"]
}
```

- **本文を文字列のまま持つ理由**: 検査値を、書いた文字列そのもの（`String.sha256_text()`）で比べるため。辞書に戻してから作り直すと、整数が小数になり、値が合わなくなる。`from_dict` は数を `int()` で受け直す。
- **書く順**: `slot_N.tmp` に書く → 読み直して確かめる → 今のファイルを `slot_N.bak` にする（書いて 15 秒を過ぎた物だけ。電源断で中身の消えた物を予備にしないため）→ `tmp` を本番の名前にする。どこで落ちても、無事な記録が残る。
- **読む順**: 本番・`tmp`・`bak` のうち、検査値が合い、通し番号 `serial` のいちばん大きい物。どれも駄目なら「壊れています」と表示し、消すか選べる。落ちない。ほかの枠に影響しない。
- **版**: `version` が古ければ `src/save/save_migrations.gd` の `func migrate(data: Dictionary, from_version: int) -> Dictionary` で 1 つずつ上げる。新しすぎれば壊れた扱いにせず（`newer`）「新しい版のセーブ」と表示して読まない。キーを足すだけなら版は上げない（無いキーは既定値になる）。
- **値の点検**: 範囲外の能力・知らない ID は、既定値へ直して続ける。
- **保存する時**: 休息、拾得、扉・近道、ボス撃破、死亡、レベルアップ・強化・売買、区域の移動、タイトルへ戻る・終了。
- **再開の位置**: 最後に打った灯鐘。敵は戻り、残響・所持品・響き溜まりは保たれる。初めの灯鐘の前なら区域 A の開始点。

## 11. レベルの読み込みとメモリ

対象機は内蔵 GPU で、メモリ 10 GB を Windows と分け合う。

- **区域は 1 つだけ置く。** 境の通路を通る短い間だけ 2 つになる。4 区域は同じワールド座標で作り、`LevelRoot` は全部原点に置く。だから通路の両側がぴったり重なる。
- **境（`RegionGate`）の形**: 長さ 14 m 以上の、曲がりか扉で先が見えない通路。
  1. 扉に 12 m まで近づく → `preload_region`。別のスレッドで読んで組み、出てくる敵の場面・**人と敵とボスのモデル**・遠景も読んで、クリップの足りないトラックを足しておく。使わずに 26 m 離れたら捨てる。
  2. 扉は、**今の区域の側だけ**が開く。中央を越えると後ろの扉を閉じ切り、向こうの用意ができていれば `cross_region`。まだなら密室で待つ。引き返せば後ろの扉がまた開く。
  3. 新しい区域を、見えないまま木に足す。まず物と印、次に地形の部屋と人を 1 フレーム 2 ms ずつ。全部入ったら、同じフレームで見せる側を替える。前の区域の当たりは 2 刻み後まで残す（足元の床が途切れない）。敵を 2 フレームに 1 体ずつ置き、そろったら前の扉が開く。前の区域は、1 秒待ってから 1 フレーム 1.5 ms ずつ片付ける（すぐ捨てると、裏で用意中の描き方と錠を取り合って 50 ms 止まる）。
  4. 主人公のいる側は、`Area3D` でなく通路の部屋の箱で調べる（入れ替えの瞬間に途切れない）。通路を出たときに `region_entered` を出す（同じ区域へ戻ったときも出る。区域名の表示は、前と違うときだけにする）。
- **区域が使うファイルは、全部裏で読む**（`LevelRoot.get_later_files`）。木に足してから `load` する物が残ると、その瞬間に本体のスレッドがディスクを待つ。ふだんは 10〜40 ms でも、ディスクが混んでいると 1 秒を超えた（近道 5 と G1 で 1 回ずつ出た 700 ms の原因の 1 つ。もう 1 つは、初めて描く海のシェーダー。5.11）。`_ready` で名前からモデルなどを読む部品を区域に足したら、ここにも足す。見つけ方は、`--verbose` で起動し、入れ替えの間の `Loading resource` の行を見る。
- **裏で組む区域は、いつも 1 つ**（BUG-009）。動き（`Animation`）・材質・形は区域どうしで共有で、`AnimDriver.setup` は初めて使うモデルのクリップへトラックを足す。2 つの区域を別々のスレッドで同時に組むと、同じクリップへ同時に書いて記憶が壊れ、エラーも出さずにゲームごと落ちる。`LevelLoader` が順番に始め（`LevelLoad.start`）、次へ進むのは、前の 1 つが終わって要らない分を捨てた後。要らなくなった分は、今の段が終わった所でやめる。組んでいる間、本体は区域を捨てない。`RegionGate` は、暗転の移動の途中（`is_settled` が偽）は頼まない。ほかの所で、裏のスレッドからモデルや場面を組まない。
- **1 組だけの物**: 空・霧・環境光・月は `LevelSky`、遠景は `FarScenery` が持ち、区域が替わっても作り直さない。値は 2 秒で移る。
- **倒した敵**: 歩いて行き来する間は倒れたまま。休息・死亡・灯鐘の移動で全区域が戻る。`LevelLoader` が覚え、保存はしない。
- **灯鐘の移動・死亡の復帰**は暗転の中で入れ替える。先に古い区域を外してから新しい区域を足し、メモリの山を作らない。
- **部屋の表**: 区域と通路の地形は `<ID>_rooms.json`（部屋の範囲・壁・口・天井・部品の ID と位置）から `tools/world/build_level.gd` が組む。書き方と手順は [src/world/levels/README.md](../../src/world/levels/README.md)。

  ```json
  "hall": { "x": [-8, 8], "z": [-24, -8], "y": 0, "height": 6, "ceiling": "vault_4",
    "walls": { "s": "none" }, "openings": [["n", 0, "arch_2"]],
    "parts": [["pillar_6", -4, 0, -20, 0, { "repeat": [0, 8, 2] }]], "sees": ["yard"] }
  ```

  床と壁は道具が部品で埋め、部屋ごと・形ごとに 1 つの `MultiMesh`（`PartBatch`）、部屋ごとの当たり・遮る形・ナビを作る。`LevelRoot` は、主人公とカメラのいる部屋から見える部屋（隣と `sees`）だけを描く。
- **予算**（区域 1 つ）: 見えている三角形 60 万以下、描画回数 1,200 以下、テクスチャは 1 枚 1024 px 以下で VRAM 圧縮とミップマップあり、区域の合計 300 MB 以下。ゲーム全体のメモリ 2.5 GB 以下。
- **光**: 影つきの平行光 1 + 影つきの点光源 2 まで。ほかは影なし、`distance_fade` あり。間接光は環境光と焼いた光（`LightmapGI`）か頂点色で作る。SDFGI・VoxelGI・SSR は使わない。体積霧は使わず、深さと高さの霧で作る。
- **灯鐘の影**: 灯した後に測る。6 面の影だけで、岸の拠点は三角形が 27 万増え、70 万になった。A1・B1・D1 は半球 2 枚（`omni_shadow_mode = 0`）で描く。影の形は残り、並べた静止画では見分けられない。B2・C1 は 6 面のままで 60 万以下。
- **人の影**: 影は、月で 1 回、近くの灯 1 つごとに 2〜6 回描き直す。体の細かい形のまま描くと、提灯 2 つのそばで主人公 1 人の影が 12 万三角形になった。体（骨で動くメッシュ）は影を落とさず、隣に置いた粗い写しが影だけを落とす（`CoarseShadow`）。敵の写しは `lod_bias` で早く粗くする。主人公は、**カメラが体を囲む箱の中に入り、エンジンが距離を 0 とみなしていちばん細かい形を選ぶ**ので、粗い形だけのメッシュを暗転の間に 1 度作る。同じ瞬間で入れ替えた静止画では見分けられない。ボスと NPC には使っていない。
- **束のます目**: `PartBatch` は、丸ごと描くか描かないかの 2 択。広い部屋では、カメラの後ろと灯の届かない所の分まで数える。部屋の表の `cells` で、束をます目ごとに分ける（墓所の納骨堂が 10 m）。描く回数が 1〜4 割増えるので、上限を超える部屋だけに使う。
- **間引き**: 小物は `MultiMeshInstance3D`、`visibility_range_end`、`OccluderInstance3D`。画面外で 30 m より遠い敵は思考とアニメーションを止める。
- 描画は Forward+（FSR の拡大がこの方式だけのため）。`Viewport.scaling_3d_mode` は FSR、倍率は設定の `video/render_scale`。

## 12. 骨格とアニメーションの約束

制作の手順は [characters.md](characters.md)（形・骨格・敵を足す手順）と [animation.md](animation.md)（動きの作り方）。ここは受け渡しの約束だけ。

### 12.1 骨

- 名前は Godot の `SkeletonProfileHumanoid` に合わせる: `Hips` `Spine` `Chest` `UpperChest` `Neck` `Head`、`LeftShoulder` `LeftUpperArm` `LeftLowerArm` `LeftHand`、`LeftUpperLeg` `LeftLowerLeg` `LeftFoot` `LeftToes`（右は `Right…`）。指は使うものだけ `LeftIndexProximal` などの正式な名前で足す。
- 足す骨: `WeaponR`（`RightHand` の子）、`WeaponL`（`LeftHand` の子。盾・提灯）、揺れ骨 `<列の名前><番号>`（番号は根元から 1, 2…。例 `SkirtFR_1`、`SkirtFR_2`、`ChestBell1`）。指の骨と `Root` は `tools/blender/kov/rig.py`（A0）のとおり。
- 揺れ骨の列は名前では探さず、`data/moves/<ID>.json` に `"sway": [{ "root": "SkirtFR_1", "end": "SkirtFR_2", "stiffness": 1.0, "drag": 0.4, "gravity": 1.0, "radius": 0.03 }]` の形で並べる。クリップを作る CHR の行が書く。`stiffness` は戻りの強さ、`drag` は揺れの収まりやすさ（0〜1）、`gravity` は重さ。`radius` は今は使わない（体との衝突は Blender で計算済み）。
- **武器の `.glb`**: 原点 = 握りの中心、刃先 = +Y、刃の向き（切る側）= +Z。`WeaponR` の骨の +Y が刃先、+Z が拳の先（切る側）になる。盾は原点 = 握り、上 = +Y、表 = +Z（`WeaponL` の +Z は手の甲の側）。
- 主人公の身長 1.8 m。敵の体格は [combat.md](combat.md) の表。骨の名前は全員同じ、長さは体格ごとに違ってよい。

### 12.2 共有のしかた

- **実行時のリターゲットはしない。** 動きの共有は Blender の生成関数の段階で行い（体格を引数にする）、各 `.glb` がそのキャラクターに要るクリップを全部持つ。回転の意味を取り違える不具合の元を断つため。
- 移動はその場の動き。`Hips` の水平の移動は、転がりや踏み込みの揺れ（±0.25 m）だけにし、始めと終わりは 0 に戻す。体を進めるのはコード（`lunge`・回避の距離）。
- 30 fps でキーを打ち、ループは最初と最後の姿勢を同じにする。
- 攻撃は「予備動作・打撃・余韻」の 3 段。予備動作の終わりに 0.05〜0.10 秒の溜めを置き、打撃は判定の時間に収め、余韻で重さを見せる。

### 12.3 プレイヤーのクリップ（正本。長さは目安でなく JSON の初期値）

| 分類 | クリップ（秒。`L` = ループ） | 数 |
|---|---|---|
| 移動 | `idle` 3L、`walk_f` 1.05L（1.8 m/s）、`run_f` 0.7L（4.6 m/s）、`run_b` 0.75L（ロックオン中の後退。3.4 m/s）、`run_l` 0.72L（ロックオン中の左。4.0 m/s）、`run_r` 0.72L（ロックオン中の右。4.0 m/s）、`sprint` 0.58L（6.4 m/s）、`fall` 0.8L（落下中）、`land` 0.55（5 m 以上の落下だけ） | 9 |
| 回避 | `dodge_f` 0.7（転がり）、`dodge_b` 0.7、`dodge_l` 0.7、`dodge_r` 0.7、`backstep` 0.55（入力方向なし） | 5 |
| 防御 | `guard_idle` 2L（上半身だけに重ねる）、`guard_hit` 0.4、`guard_break` 1.5、`parry` 0.75 | 4 |
| 被弾 | `hit_light` 0.45、`hit_heavy` 0.9、`knockdown` 1.8（倒れて起き上がるまで）、`death` 2.4 | 4 |
| 致命 | `crit_front` 1.9（武器共通）、`crit_back` 1.8（武器共通） | 2 |
| 道具と演出 | `drink` 1.4（澄み水）、`art_shockwave` 1.1（響撃）、`art_clear` 1.4（清鐘）、`pickup` 0.7、`push` 1.6（扉・梃子）、`strike_bell` 1.8（灯鐘を打つ）、`kneel_loop` 3L（休息中）、`kneel_up` 1、`weapon_swap` 0.45（上半身だけに重ねる）、`ring_great_bell` 5（結末「弔鐘」） | 10 |
| 攻撃: 鐘守の直剣 | `sword_light_1` 0.95、`sword_light_2` 0.95、`sword_light_3` 1.15、`sword_heavy` 1.35、`sword_run` 1.05、`sword_dodge` 0.85 | 6 |
| 攻撃: 大鉈 | `cleaver_light_1` 1.3、`cleaver_light_2` 1.35、`cleaver_heavy` 1.75、`cleaver_run` 1.4、`cleaver_dodge` 1.15 | 5 |
| 攻撃: 長槍 | `spear_light_1` 0.9、`spear_light_2` 0.95、`spear_heavy` 1.4、`spear_run` 1.1、`spear_dodge` 0.85 | 5 |
| 攻撃: 王の剣 | `royal_heavy` 1.55 | 1 |

### 12.4 敵・ボス・NPC のクリップ

| 担当 | 共通の動き（`L` = ループ、数字は秒） | 攻撃 | 数 |
|---|---|---|---|
| 潮起きの民 `risen_folk` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`hit_light` 0.5、`stagger` 2.6、`crit_victim_front` 2.4、`crit_victim_back` 2.4、`death` 2.2、`dormant` 3L、`wake` 1.4、`evade_b` 0.6 | `atk_claw` 1.35、`atk_lunge` 1.7、`atk_flail` 1.95 | 14 |
| 潮起きの兵 `risen_soldier` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`hit_light` 0.5、`stagger` 2.6、`crit_victim_front` 2.4、`crit_victim_back` 2.4、`death` 2.2、`walk_b` 1.1L、`strafe_l` 1.1L、`strafe_r` 1.1L、`guard_idle` 2L、`guard_hit` 0.4、`rise` 1.4 | `atk_slash` 1.45、`atk_double` 2、`atk_bash` 1.15 | 17 |
| 塩の槍兵 `salt_lancer` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`hit_light` 0.5、`stagger` 2.6、`crit_victim_front` 2.4、`crit_victim_back` 2.4、`death` 2.2、`walk_b` 1.1L、`strafe_l` 1.1L、`strafe_r` 1.1L、`rise` 1.4、`evade_b` 0.6 | `atk_thrust` 1.5、`atk_double_thrust` 1.95、`atk_sweep` 1.8、`atk_charge` 2.2 | 17 |
| 灯持ち `lantern_bearer` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`hit_light` 0.5、`stagger` 2.6、`crit_victim_front` 2.4、`crit_victim_back` 2.4、`death` 2.2、`walk_b` 1.1L、`rise` 1.4、`evade_b` 0.6 | `atk_throw` 1.6、`atk_pour` 1.9、`atk_swing` 1.3 | 14 |
| 鐘割り `bell_breaker` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`hit_light` 0.5、`stagger` 2.6、`crit_victim_front` 2.4、`death` 2.2 | `atk_slam` 2.5、`atk_sweep` 2.2、`atk_stomp` 1.7、`atk_toll` 2.4 | 11 |
| 渡し守ガルム `garum` | `idle` 5.6L（手を出しかけてやめる仕草つき。D-021）、`walk_f` 1.1L、`run_f` 0.75L、`stagger` 2.6、`crit_victim_front` 2.4、`death` 3.4（story.md 9.2 の身ぶり）、`strafe_l` 1.1L、`strafe_r` 1.1L、`intro` 5 | `oar_sweep` 2.05、`oar_slam` 2.4、`oar_combo` 2.75、`oar_thrust` 1.75、`row_charge` 2.9、`splash_wave` 2.1、`oar_shove` 1.3 | 16 |
| 塩の聖女イゼル `izel` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`stagger` 2.6、`crit_victim_front` 2.4、`death` 3.0（story.md 9.2 の身ぶり。2.2 秒から後は動かない）、`strafe_l` 1.1L、`strafe_r` 1.1L、`intro` 5 | `salt_dash` 1.95、`blade_triple` 2.8、`salt_spikes` 1.85、`salt_ring` 2.4、`salt_shards` 1.8、`retreat_cut` 1.25、`dash_chain` 4.2 | 16 |
| 沈王オルドレン `oldren` | `idle` 2.8L、`walk_f` 1.1L、`run_f` 0.75L、`stagger` 2.6、`crit_victim_front` 2.4、`death` 3.4（story.md 9.2 の身ぶり。3.2 秒から後は動かない）、`strafe_l` 1.1L、`strafe_r` 1.1L、`intro` 6、`phase_change` 6 | `king_double` 2.35、`king_overhead` 2.45、`king_thrust` 1.9、`king_leap` 2.7、`king_backcut` 1.55、`bell_toll` 3.6、`toll_slam` 2.9、`tide_sweep` 2.6、`king_frenzy` 4.4 | 19 |
| 岸守のエダ `eda` | `idle` 4L、`talk` 3L | — | 2 |
| 鋳掛けのトルク `tolk` | `work` 2L、`talk` 3L | — | 2 |
| 無名の巡礼 `pilgrim` | `idle` 4L、`talk` 3L、`rest` 6（柱にもたれて眠る。D-019） | — | 3 |

**クリップの総数は 182**（プレイヤー 51、通常敵 5 種 73、ボス 3 体 51、NPC 3 人 7）。

- 民から灯持ちまでの共通の動き（`idle`〜`death`、`walk_b`・`strafe_*`）は、同じ生成関数に体格・姿勢・速さを渡して作る。
- 致命に耐えた兵・槍兵・灯持ちは `rise` で起き上がる（D-016。民は `wake`）。`rise` の最初の姿勢は `crit_victim_*` の最後と同じ。
- 鐘割りとボスは倒れない（D-016）: `stagger` は武器を杖にして片膝で耐え（イゼルは両膝をつき、刃を両脇の床に寝かせる）、`crit_victim_front` は最後に構えへ戻る。
- `crit_front`・`crit_back`（プレイヤー）と `crit_victim_*`（相手）は、同じ時刻表で作る: 刺さる 0.55 秒、抜く 1.25 秒。相手の `Hips` から見たプレイヤーの位置は、正面 1.1 m、背後 0.9 m（鐘割りとボスは 1.6 m）。
- 王女の姿を出すかは物語の設計（DOC-2）で決める。出すなら止まった姿勢 1 つを足す（上の総数に含めていない）。

## 13. 約束を変えるとき

1. 署名・レイヤー・ID・クリップ名を変えたくなったら、作業を止めずに、まず自分の部品の中で吸収できないか考える。
2. できなければ `orca orchestration ask` で PL に「変えたい約束・理由・影響する部品」を送る。
3. 決まったらこの文書を先に直してから、コードを直す。変更は `docs/pm/decisions.md` に 1 行残す。

## 14. 書き出し（exe）

`python tools/release/export.py` が `build/KnellOfVelm/` に `KnellOfVelm.exe`（105 MB）、`KnellOfVelm.pck`（211 MB）、`THIRD_PARTY_LICENSES.txt`（Godot と組み込み部品の著作権表示・許諾の文）、`遊び方.html`（`docs/play-guide.md` を 1 枚に直した物）を作る。フォルダごと移せばどこでも動く。設定は `export_presets.cfg`、どの版かの記録は `build/KnellOfVelm_build.txt`。

| 決めたこと | 理由 |
|---|---|
| 入れる JSON は `data/*.json` と `assets/characters/player/player_clips.json` だけ | ゲームが読むのはこの 2 つ（`DataDB`・`SoundLibrary` と `PropTrack`）。区域の `_rooms.json`・`parts.json`・ほかの `_clips.json` は制作の道具だけが読む |
| `docs/`・`tools/`・`_tmp*`・`src/main/samples/`・`test_room`・`_sample/`・`sample_boss/`・`compile_check.gd` は入れない | 本番の区域からの参照は無い。`data/regions.json` に見本の行が残っているが、名前を引くだけで場面は開かない |
| 場面を文字（`.tscn`）のまま入れる（`project.godot` の `export/convert_text_resources_to_binary=false`） | バイナリに直すと、スクリプトの `Packed…Array` の値が消える（Godot 4.8 で確認。AGENTS.md 7 章） |
| シェーダーを先に作る（`shader_baker/enabled`） | 初めて遊ぶ PC で、題の背景が約 1.7 秒、最初の旅が約 0.4 秒早くなる。描画が要るので、書き出しの間だけエディターの窓が出る。`--headless` では黙って飛ばされる |
| exe と pck は分ける。コンソールの窓は出さない | 決定（REL-1 の依頼） |

- **リリース版で効かない物**: `--level`・`--at`（`OS.is_debug_build()` のときだけ）、`print` の記録、`Fx` などの警告。`push_error` は `%APPDATA%/KnellOfVelm/logs/godot.log` に残る。
- **exe を外から動かす**: exe の隣に `override.cfg` を置くと設定を足せる。`tools/release/check_exe.py` はこれで操作役（`pilot.gd`）を入れる。exe の中身は変えない。`--script`・`--main-pack` は、公式のテンプレートでは使えない。
- **アイコンと版の番号**: `.venv/Scripts/python tools/ui/make_icon.py` が、16・24・32・48・64・128・256 px を大きさごとに描いた `assets/ui/icon/icon.ico`（exe への埋め込み用、`export_presets.cfg` の `application/icon`）と 256×256 の `assets/ui/icon/icon.png`（ウィンドウとタスクバー用、`project.godot` の `config/icon`）を作る。確認用の一覧画像を添えるときは第 1 引数に保存先のパスを渡す。版の番号は `export_presets.cfg` の `file_version`・`product_version`（`1.0.0.0`）、製品名は `沈鐘のヴェルム`。
- **許諾の文**: `export.py` が書き出しのたびに `tools/release/write_licenses.gd` を走らせ、`Engine.get_license_text()`・`get_copyright_info()`・`get_license_info()` から `build/KnellOfVelm/THIRD_PARTY_LICENSES.txt`（UTF-8）を作る。単体で出し直すときは Godot に `--headless --quit-after 30 --script tools/release/write_licenses.gd -- --out=<保存先>` を渡す。
- **点検**（`tools/release/list_pck.py`。`export.py` が呼ぶ）: 入ってはいけない物・名前が書かれているのに入っていない物・落ちた値が、どれも 0 で合格。`export.py` は、配るフォルダに上の 4 つがそろっているかも見る。
- **遊び方**: `tools/release/guide.py` が `docs/play-guide.md` を、外の物を読まない HTML に直す。見出し・表・行・箇条書きの数が元と違えば失敗する。変換の部品は `.venv` の `markdown`（`uv pip install --python .venv/Scripts/python.exe markdown`）。
- **初回の待ち**（Radeon 760M。使ったことのない名前の exe、保存と控えは空。2026-12-25、各 2 回）: 最初の旅は、押してから操作できるまで約 7 秒（1 コマが最長 2.3 秒止まる。画面は暗いまま）。2 回目の起動からは 2.1 秒。残りの待ちはグラフィックのドライバの準備で、書き出しの設定では減らない。
- Vulkan の無い PC では D3D12 に替わる（Godot の既定）。`--rendering-driver d3d12` で題・岸・街まで動くことを確かめた。
