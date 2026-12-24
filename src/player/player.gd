class_name Player
extends ActorBase
## 主人公（architecture.md 5.1）。シーンは src/player/player.tscn。
## 1 刻みの順番: 入力 → 状態の判断（decide）→ 状態の動き → move_and_slide → 床と着地の判定。

@warning_ignore_start("unused_parameter", "unused_signal")

signal state_changed(state: StringName)
signal resonance_changed(current: float, maximum: float)
signal action_denied(reason: StringName)  ## 押した行動が今は出せない。1 回の押しに 1 回。&"stamina" … スタミナが無い、&"heal" … 澄み水が無い、&"resonance" … 共鳴が足りない、&"art" … 替える鐘技が無い、&"weapon" … 替える武器が無い
signal charge_ready  ## 強攻撃が十分に溜まった瞬間
signal art_rung(art: StringName)  ## 鐘技が効いた瞬間（波が出る・剣が響く）

const MOVE := &"move"
const DODGE := &"dodge"
const ATTACK := &"attack"
const CRITICAL := &"critical"
const PARRY := &"parry"
const GUARD_HIT := &"guard_hit"
const GUARD_BREAK := &"guard_break"
const HURT := &"hurt"
const DEATH := &"death"
const USE_ITEM := &"use_item"
const BELL_ART := &"bell_art"
const INTERACT := &"interact"
const FALL := &"fall"
const LAND := &"land"
const SCRIPTED := &"scripted"

var _weapon := WeaponData.new()
var _state: PlayerState
var _control_enabled: bool = true
var _roll_rest: float = INF  ## 最後の転がりが終わってからの秒

@onready var _tuning := DataDB.get_player()
@onready var _input := $Input as PlayerInput
@onready var _motor := $Motor as PlayerMotor
@onready var _looks := $Looks as PlayerVisual
@onready var _combat := $Combat as PlayerCombat
@onready var _defense := $Defense as PlayerDefense
@onready var _items := $Items as PlayerItems
@onready var _arts := $Arts as PlayerArts
@onready var _reach := $Reach as PlayerReach
@onready var _ground := $SafeGround as SafeGround


func _ready() -> void:
	super()
	_looks.setup(get_anim(), actor_id)
	_motor.setup(self)
	_combat.setup(self)
	_defense.setup(self)
	_items.setup(self)
	_arts.setup(self)
	_reach.setup(self)
	_motor.landed.connect(_on_landed)
	_machine.transitioned.connect(_on_transitioned)
	died.connect(_on_died)
	Events.weapon_changed.connect(_equip)
	refresh_from_state()
	_machine.start()


func _physics_process(delta: float) -> void:
	var stopped := is_frozen()
	_input.sample(delta, stopped)
	super(delta)
	if not stopped:
		_motor.after_move(delta)
		_looks.update(delta)
		_defense.update(_state)
		_reach.update()


func _think(delta: float) -> void:
	_roll_rest += delta
	_combat.tick(delta)
	_items.tick(delta)
	_arts.tick(delta)
	if _state != null and not _try_fall():
		_state.decide()


func _is_untouchable() -> bool:
	return get_state() == SCRIPTED or is_in_critical() or _state != null and _state.is_untouchable()


func is_in_critical() -> bool:
	return get_state() == CRITICAL


func _is_invulnerable() -> bool:
	return _state != null and _state.is_invulnerable()


func _get_parry_angle() -> float:
	return _state.get_parry_angle() if _state != null else -1.0


func _get_guard() -> ShieldData:
	return DataDB.get_shield() if _state != null and _state.is_guarding() else null


## 位置・体力・状態を初期化する。倒れていたなら、演出や歩き寄りの途中で止めた操作も戻す。
func spawn_at(at: Transform3D) -> void:
	if not is_alive():
		_control_enabled = true
	global_transform = at
	_motor.reset()
	_looks.reset()
	_combat.reset()
	_items.reset()
	_arts.renew()
	_input.clear_buffer()
	refresh_from_state()
	_health.setup(_health.get_maximum())
	_poise.restore_full()
	_roll_rest = INF
	_machine.force(MOVE if _control_enabled else SCRIPTED)
	reset_physics_interpolation()
	Events.player_spawned.emit(self)


## GameState の能力・武器・回復数を読み直す。体力は今の値を保ち、スタミナと体幹は満ちる。
func refresh_from_state() -> void:
	var growth := DataDB.get_growth()
	var had_health := _health.get_maximum() > 0.0
	_health.setup(GameState.get_max_health(), _health.get_current() if had_health else -1.0)
	_stamina.regen_delay = growth.stamina_regen_delay
	_stamina.empty_delay = growth.stamina_empty_delay
	_stamina.setup(GameState.get_max_stamina(), growth.stamina_regen)
	_poise.setup(GameState.get_max_poise(), growth.poise_regen_delay, growth.poise_regen)
	_equip(GameState.get_current_weapon())


## 体力・スタミナ・体幹・共鳴を満たす（灯鐘の休息）。
func restore() -> void:
	refresh_from_state()
	_health.setup(_health.get_maximum())
	_arts.renew()


## false の間は scripted。会話・休息・演出で使う。
func set_control_enabled(enabled: bool) -> void:
	_control_enabled = enabled
	_input.clear_buffer()
	if not is_alive():
		return  # 倒れたまま残る。復帰は spawn_at
	if not enabled:
		_machine.force(SCRIPTED)
	else:
		_leave_scripted()


## 終わるまで await できる。ループのクリップは、始めたらすぐ戻る。
func play_scripted(clip: StringName) -> void:
	if not is_alive():
		return
	_machine.force(SCRIPTED, {"clip": clip})
	if _looks.is_loop(clip):
		return
	var left := _looks.get_length(clip)
	while left > 0.0001 and is_inside_tree() and get_state() == SCRIPTED:
		await get_tree().physics_frame
		if not is_frozen() and can_process():
			left -= get_physics_process_delta_time()
	if _control_enabled:
		_leave_scripted()


## 演出で、to へ歩いて行き、その向き（−Z）へ向いて待つ。操作を戻すのは set_control_enabled(true)。
func walk_scripted(to: Transform3D) -> void:
	if is_alive():
		_control_enabled = false
		_input.clear_buffer()
		_machine.force(SCRIPTED, {"to": to})


## 灯鐘で、ひざまずいて待っているか。
func is_kneeling() -> bool:
	return _state != null and _state.is_kneeling()


## ひざまずくのをやめて立つ。立ち終わるまで await できる。
func stand_up() -> void:
	_state.stand_up()
	while is_inside_tree() and get_state() == INTERACT:
		await get_tree().physics_frame


## 落下死など、命中でない死。
func kill() -> void:
	_health.damage(_health.get_maximum())


func get_weapon() -> WeaponData:
	return _weapon


## 鐘技に使うゲージ 0〜100。
func get_resonance() -> float:
	return _arts.get_gauge()


func add_resonance(amount: float) -> void:
	_arts.add(amount)


## 清鐘の残り 秒。効いていなければ 0。全体の長さは BellArtData の duration。
func get_clear_left() -> float:
	return _arts.get_clear_left()


## 今、調べるボタンで使える物。無ければ null。
func get_nearest_interactable() -> Interactable:
	return _reach.get_target()


## 最後に立っていた安全な床。響き溜まりを置く所。
func get_safe_ground() -> SafeGround:
	return _ground


func get_state() -> StringName:
	return _machine.get_current()


## 水平の速さ m/s。
func get_move_speed() -> float:
	return Vector2(velocity.x, velocity.z).length()


# --- 状態が使う ---

func get_input() -> PlayerInput:
	return _input


func get_motor() -> PlayerMotor:
	return _motor


func get_looks() -> PlayerVisual:
	return _looks


func get_combat() -> PlayerCombat:
	return _combat


func get_defense() -> PlayerDefense:
	return _defense


func get_items() -> PlayerItems:
	return _items


func get_arts() -> PlayerArts:
	return _arts


func get_stamina() -> Stamina:
	return _stamina


func get_current_state() -> PlayerState:
	return _state


## 移動の入力を、カメラから見たワールドの向きへ直したもの。長さは傾き（0〜1）。
func get_wish() -> Vector3:
	var move := _input.get_move()
	var wish := Vector3(move.x, 0.0, move.y)
	var camera := Game.get_camera()
	return camera.get_flat_basis() * wish if camera != null else wish


## ロックオン中の相手。無ければ null。
func get_lock_target() -> ActorBase:
	var camera := Game.get_camera()
	if camera == null:
		return null
	var target := camera.get_lock_on().get_target()
	return target if is_instance_valid(target) and target.is_alive() else null


## ロックオン中の相手がいれば、そちらへ向き直る。
func turn_to_lock(degrees_per_sec: float, delta: float) -> void:
	var target := get_lock_target()
	if target != null:
		turn_toward(target.global_position - global_position, degrees_per_sec, delta)


## 先行入力に回避があり、今の状態が許し、スタミナが 1 以上あれば回避へ移る。
func try_dodge() -> bool:
	if _input.peek_intent() != PlayerInput.Intent.DODGE or not _can_begin(DODGE):
		return false
	_input.consume_intent()
	return _machine.request(DODGE, {"direction": get_wish().normalized()})


## 同じ条件で受け流しへ移る。
func try_parry() -> bool:
	if _input.peek_intent() != PlayerInput.Intent.PARRY or not _can_begin(PARRY):
		return false
	_input.consume_intent()
	return _machine.request(PARRY)


## 澄み水を飲み始める。残りが 0 でも始まり、空だと分かってやめる。
func try_heal() -> bool:
	return _input.peek_intent() == PlayerInput.Intent.HEAL and _try_free(USE_ITEM)


## 今の鐘技を出す。共鳴が足りなければ知らせ、先行入力は残す（スタミナと同じ）。
func try_art() -> bool:
	if _input.peek_intent() != PlayerInput.Intent.ART or _motor.is_airborne() or not _state.allows(BELL_ART):
		return false
	if _arts.can_ring():
		return _try_free(BELL_ART)
	if _input.mark_denied():
		action_denied.emit(&"resonance")
	return false


## 手の届く物を使い始める。無ければ何も起きない。
func try_interact() -> bool:
	var target := _reach.get_target()
	return target != null and _input.peek_intent() == PlayerInput.Intent.INTERACT \
			and _try_free(INTERACT, {"target": target, "stand": _reach.get_stand()})


## 移動しながら、次か前の武器に持ち替える。
func try_swap() -> bool:
	var next := _input.peek_intent() == PlayerInput.Intent.WEAPON_NEXT
	if not next and _input.peek_intent() != PlayerInput.Intent.WEAPON_PREV or _motor.is_airborne():
		return false
	return _items.begin_swap(1 if next else -1) and _input.consume_intent() != PlayerInput.Intent.NONE


## スタミナの要らない行動へ移る。
func _try_free(to: StringName, params: Dictionary = {}) -> bool:
	if _motor.is_airborne() or not _state.allows(to):
		return false
	_input.consume_intent()
	return _machine.request(to, params)


## 今 target に致命か背後攻撃を出せるか。ロックオンの印の絵と、軽攻撃を押したときの判断が、同じ答えを使う。
func can_critical(target: ActorBase) -> bool:
	return is_alive() and not is_in_critical() and _motor.is_grounded() \
			and target.get_critical_kind(self) != Defs.CriticalKind.NONE


## 先行入力に軽・強攻撃があれば、同じ条件で攻撃へ移る。どの技になるかは PlayerCombat が決める。
## 軽攻撃は、致命を出せる相手がいれば致命になる。致命はスタミナを使わない。
func try_attack() -> bool:
	var intent := _input.peek_intent()
	if intent == PlayerInput.Intent.LIGHT and _state.allows(ATTACK) and _try_critical():
		return true
	if intent != PlayerInput.Intent.LIGHT and intent != PlayerInput.Intent.HEAVY or not _can_begin(ATTACK):
		return false
	_input.consume_intent()
	var move := _combat.choose(intent)
	var hold := intent == PlayerInput.Intent.HEAVY and _input.is_heavy_held()
	return move != null and _machine.request(ATTACK, {"move": move, "hold": hold})


func _try_critical() -> bool:
	var target := _combat.find_critical()
	if target == null:
		return false
	var stage := target.find_critical_stage(self, target.get_critical_kind(self))
	if stage == null:
		return false  # 立つ所がない。普通の攻撃になる
	_input.consume_intent()
	_machine.force(CRITICAL, {"target": target, "stage": stage})
	return true


## 続けて転がったか（無敵が縮む）。
func is_roll_repeated() -> bool:
	return _roll_rest < _tuning.dodge_repeat_time


func note_roll_end() -> void:
	_roll_rest = 0.0


# --- 中身 ---

## 足場がなくなっていて、今の動きを打ち消せる時刻なら、落下へ移る。それまでは動きを続けながら落ちる。
func _try_fall() -> bool:
	return _motor.is_airborne() and get_state() != FALL and _machine.request(FALL)


## 回避・攻撃・受け流しへ移れるか。空中では移れない。先行入力は残すので、着地してすぐなら出る。
## スタミナだけが足りないときは知らせ、先行入力は残す（戻ればすぐ出る）。
func _can_begin(to: StringName) -> bool:
	if _motor.is_airborne() or not _state.allows(to):
		return false
	if _stamina.can_start():
		return true
	if _input.mark_denied():
		action_denied.emit(&"stamina")
	return false


func _equip(id: StringName) -> void:
	_weapon = DataDB.get_weapon(id)
	_combat.set_weapon(_weapon)
	_looks.show_weapon(id)


func _leave_scripted() -> void:
	if get_state() == SCRIPTED and is_alive():
		_machine.force(MOVE)


func _on_transitioned(_from: StringName, to: StringName) -> void:
	_state = _machine.get_node(NodePath(String(to))) as PlayerState
	state_changed.emit(to)


## 高さが fall_height.x 未満なら何も起きない（fall が自分で move へ戻る）。
func _on_landed(height: float) -> void:
	var limits := _tuning.fall_height
	if height < limits.x or not is_alive():
		return
	if height > limits.y:
		kill()
		return
	var ratio := remap(height, limits.x, limits.y, _tuning.fall_damage.x, _tuning.fall_damage.y)
	_health.damage(ceilf(_health.get_maximum() * ratio))
	if is_alive():
		_machine.force(LAND)


## 体力切れと落下死の両方。復帰は Game が spawn_at で行う。
func _on_died(_actor: ActorBase) -> void:
	_input.clear_buffer()
	end_hitboxes()
	_arts.end_clear()
	_machine.force(DEATH)
	Events.player_died.emit(global_position)
