class_name EnemyBase
extends ActorBase
## 敵の基礎（architecture.md 5.2、combat.md 12 章）。種類の違いは data/enemies.json と data/moves/<ID>.json で表す。
## シーンは src/enemies/enemy.tscn を継ぎ、判定の部位と服の組だけを足す。
## 1 刻みの順番: 判断（EnemyBrain → 状態の decide）→ 状態の動き → move_and_slide → 床の判定 → 足の運び。

signal aggro_changed(active: bool)

const DORMANT := &"dormant"
const WAKE := &"wake"
const IDLE := &"idle"
const PATROL := &"patrol"
const PLACE_TICKS := 3  ## 置き直してからこの刻みまでは、落下死の知らせを信じない。物理は、置き直す前の場所で 1 度数える
const ALERT := &"alert"
const CHASE := &"chase"
const CIRCLE := &"circle"
const ATTACK := &"attack"
const RECOVER := &"recover"
const GUARD_HIT := &"guard_hit"  ## 盾で防いだ反動
const HURT := &"hurt"
const STAGGER := &"stagger"  ## 体幹の崩れと、受け流された後
const CRITICAL := &"critical"  ## 致命を受けている
const DOWN := &"down"  ## 致命に耐えて倒れている・起き上がる
const SEARCH := &"search"
const RETURN := &"return"
const DEATH := &"death"

const LOCKABLE := &"lockable"
const CORPSE_MASK := 0b11  ## 倒れた体が触れるのは床だけ: world と world_low
const BACK_ANGLE := 60.0  ## 攻撃の向きと自分の前の差がこれ以内なら、背後から受けた。度
const NO_BACKSTAB: Array[StringName] = [ATTACK, ALERT, HURT, DORMANT, WAKE, DOWN]  ## 背後攻撃が出ない状態
const CUE_UNGUARDABLE := &"cue_unguardable"

@export var region_scale_id: StringName  ## data/regions.json の倍率。空なら等倍
@export var patrol_path: NodePath  ## Path3D か、Marker3D を子に並べたノード
@export var start_dormant: bool = false  ## 伏せて待ち、近づくと起きる
@export var look_seed: int = 0  ## 色・服・速さの癖を決める。同じ値なら同じ姿
@export var outfit: int = -1  ## 着せ方の番号（EnemyLook.outfits の順）。-1 なら種類の決まりに任せる

var _data := EnemyData.new()
var _region := RegionData.new()
var _target: ActorBase
var _aggro: bool = false
var _home: Transform3D
var _placed: int = -PLACE_TICKS  ## 最後に置き直した刻み
var _layer: int = 0
var _mask: int = 0
var _hurt_layer: int = 0
var _state: EnemyState
var _shield: ShieldData  ## 今受けている攻撃を防ぐ盾。receive_hit の間だけ
var _director: EnemyDirector
var _stage: CriticalStage  ## 最後に調べた、致命で立つ所。_stage_key が同じ間だけ使う
var _stage_key: Array = []
var _flinch_count: int = 0  ## 軽い攻撃で続けてひるんだ回数
var _flinch_idle: float = 0.0  ## 最後に当たってからの秒
var _counter_wait: float = -1.0  ## ひるみ上限後の打ち返しを始めるまでの残り 秒。負なら予定なし

@onready var _brain := $Brain as EnemyBrain
@onready var _senses := $Senses as EnemySenses
@onready var _motor := $Motor as EnemyMotor
@onready var _combat := $Combat as EnemyCombat
@onready var _looks := $Looks as EnemyLook
@onready var _guard := $Guard as EnemyGuard
@onready var _hurtbox := $Hurtbox as Hurtbox


func _ready() -> void:
	super()
	_home = global_transform
	_layer = collision_layer
	_mask = collision_mask
	_hurt_layer = _hurtbox.collision_layer
	_director = _find_director()
	_looks.setup(self)
	_motor.setup(self)
	_senses.setup(self)
	_combat.setup(self)
	_guard.setup(self)
	_brain.setup(self)
	get_anim().action_event.connect(_on_action_event)
	hit_received.connect(_on_hit_received)
	died.connect(_on_died)
	_machine.transitioned.connect(_on_transitioned)
	if _data.id == &"":
		setup(_find_data(), DataDB.get_region(region_scale_id) if region_scale_id != &"" else RegionData.new())
	Fx.add_trails(self)
	reset_to_spawn()
	if _director != null:
		_director.register(self)


func _exit_tree() -> void:
	if _director != null:
		_director.unregister(self)


func _physics_process(delta: float) -> void:
	var stopped := is_frozen()
	super(delta)
	if not stopped:
		_motor.after_move(delta)
		if _state.uses_gait():
			_looks.show_gait()
		_guard.tick(delta)
		_tick_flinch(delta)


func _think(delta: float) -> void:
	_brain.think(delta)
	_state.decide()


## 種類の値。ボスは別の表から読む。
func _find_data() -> EnemyData:
	return DataDB.get_enemy(actor_id)


func setup(data: EnemyData, region: RegionData) -> void:
	_data = data
	_region = region
	if is_node_ready():
		reset_to_spawn()


## 休息・死亡で最初の状態へ。倒れていても、休んでいても、置いた場所・満タンの体力で戻る。
func reset_to_spawn() -> void:
	set_resting(false)
	show()
	global_transform = _home
	_placed = Engine.get_physics_frames()
	velocity = Vector3.ZERO
	collision_layer = _layer
	collision_mask = _mask
	_hurtbox.collision_layer = _hurt_layer
	_freeze_ticks = 0
	_set_anim_frozen(false)
	_health.setup(ceilf(_data.health * _region.health_mult))
	_poise.setup(_data.poise, _data.poise_regen_delay, _data.poise_regen)
	_combat.finish()
	_motor.reset()
	_senses.reset()
	_brain.reset()
	set_target(null)
	_machine.force(get_rest_state())
	_looks.reset()
	_guard.reset()
	_flinch_count = 0
	_flinch_idle = 0.0
	_counter_wait = -1.0
	get_anim().clear_hit_twitch()
	reset_physics_interpolation()


# --- 相手 ---

## null で忘れる。
func set_target(target: ActorBase) -> void:
	_target = target
	var active := target != null
	if not active:
		_brain.drop_turn()
	if active != _aggro:
		_aggro = active
		aggro_changed.emit(active)


## 無ければ null。
func get_target() -> ActorBase:
	return _target if is_instance_valid(_target) else null


func is_aggro() -> bool:
	return _aggro and is_alive()


## 技を 1 つ始める。始められなければ false。
func start_move(move_id: StringName) -> bool:
	var move := DataDB.get_move(actor_id, move_id)
	return move != null and is_alive() and _machine.request(ATTACK, {"move": move})


func get_enemy_data() -> EnemyData:
	return _data


func get_echo_reward() -> int:
	return roundi(_data.echoes * _region.echo_mult)


## 区域の倍率を掛けた、技の攻撃力。
func get_damage(move: MoveData) -> float:
	return move.damage * _region.attack_mult


func get_state() -> StringName:
	return _machine.get_current()


## STAGGER 状態か（体幹の崩れ・受け流された後）。正面の致命を受けられるかは shows_break_ring() を見る。
func is_staggered() -> bool:
	return get_state() == STAGGER


## 体幹の崩れで正面の致命を受ける種類か（鐘割り・ボスは true、雑魚は false）。
func breaks_for_critical() -> bool:
	return _data.break_time < 0.0


## ロックオンの輪を割って開くか（正面の致命を入れられる間だけ）。
func shows_break_ring() -> bool:
	return _state != null and _state.accepts_front_critical()


## 雑魚が体幹の崩れで大よろけしている間か（受け流し・鐘割り・ボスの崩れは false）。
func is_mob_broken() -> bool:
	return get_state() == STAGGER and _state != null and not _state.accepts_front_critical()


func is_dormant() -> bool:
	return get_state() == DORMANT


## 落下など、命中でない死。
func kill() -> void:
	if Engine.get_physics_frames() - _placed < PLACE_TICKS:
		return
	_health.damage(_health.get_maximum())


# --- 休む（遠い敵の処理を止める。EnemyDirector が決める） ---

## 気づいていない間と、倒れ切った後だけ休める。
func can_rest() -> bool:
	return not _aggro and _state != null and _state.can_rest()


func set_resting(resting: bool) -> void:
	if resting == is_resting():
		return
	# 止まっている間は、体も当たりも物理から外れる（CollisionObject3D の disable_mode の既定）。
	process_mode = Node.PROCESS_MODE_DISABLED if resting else Node.PROCESS_MODE_INHERIT
	if not resting:
		reset_physics_interpolation()


func is_resting() -> bool:
	return process_mode == Node.PROCESS_MODE_DISABLED


# --- 状態と部品が使う ---

func get_brain() -> EnemyBrain:
	return _brain


func get_senses() -> EnemySenses:
	return _senses


func get_motor() -> EnemyMotor:
	return _motor


func get_combat() -> EnemyCombat:
	return _combat


func get_looks() -> EnemyLook:
	return _looks


func get_poise() -> Poise:
	return _poise


func get_current_state() -> EnemyState:
	return _state


## 区域に 1 つ。無ければ null（同時に攻める数を絞らない）。
func get_director() -> EnemyDirector:
	return _director


func get_home() -> Transform3D:
	return _home


## 何も起きていないときの状態。
func get_rest_state() -> StringName:
	if start_dormant:
		return DORMANT
	return PATROL if not patrol_path.is_empty() else IDLE


func heal_full() -> void:
	_health.heal(_health.get_maximum())
	_poise.restore_full()


## 声。<voice>_<kind> の音 ID を鳴らす。
func speak(kind: String) -> void:
	if _data.voice != &"":
		AudioManager.play_sfx_at(StringName("%s_%s" % [_data.voice, kind]), get_lock_point())


## 技の予備動作が始まった。防げない技なら、赤橙の光と合図の音を出す。
func warn(move: MoveData) -> void:
	if not move.active.is_empty() and not move.is_guardable(0):
		Fx.warn_flash(self, move.active[0].x)
		AudioManager.play_sfx_at(CUE_UNGUARDABLE, get_lock_point())


# --- 命中 ---

func receive_hit(hit: HitData) -> HitResult:
	_shield = _guard.answer(hit)
	var result := super(hit)
	_shield = null
	return result


func _get_guard() -> ShieldData:
	return _shield


## 通常敵は、受け流されると崩れと同じ姿勢で止まる。体幹を 0 にするので、HUD の印も崩れになる。
func on_parried(by: ActorBase) -> void:
	super(by)
	if is_alive():
		_poise.set_armor(0.0)
		_poise.damage(_poise.get_current())
		_machine.force(STAGGER, {"by": by})


func _mitigate(hit: HitData) -> float:
	var cut := _data.cut_physical
	if hit.damage_type == Defs.DamageType.RESONANCE:
		cut = _data.cut_resonance
	elif hit.damage_type == Defs.DamageType.FIRE:
		cut = _data.cut_fire
	var from_back := not is_in_critical() and rad_to_deg(get_facing().angle_to(hit.direction)) <= BACK_ANGLE
	var bonus := _data.back_mult if from_back else 1.0
	if is_mob_broken():
		bonus = maxf(bonus, DataDB.get_enemy_tuning().break_mult)
	return hit.damage * (1.0 - cut) * bonus


# --- 致命と背後攻撃（combat.md 7 章） ---

func is_in_critical() -> bool:
	return get_state() == CRITICAL


func _is_untouchable() -> bool:
	return is_in_critical()


## 距離と角度だけで決まる分を先に見て、当てはまるときだけ、2 体が立つ所を調べる。
func get_critical_kind(attacker: ActorBase) -> Defs.CriticalKind:
	if not is_alive() or is_in_critical() or is_resting() or not _motor.is_grounded():
		return Defs.CriticalKind.NONE
	var tuning := DataDB.get_player()
	var gap := attacker.global_position - global_position
	gap.y = 0.0
	var angle := rad_to_deg(get_facing().angle_to(gap)) if gap.length_squared() > 0.0001 else 0.0
	var kind := Defs.CriticalKind.NONE
	if _state != null and _state.accepts_front_critical() and gap.length() <= _data.critical_range and angle <= tuning.critical_angle:
		kind = Defs.CriticalKind.FRONT
	elif _data.can_backstab and not is_aggro() and gap.length() <= tuning.backstab_range and 180.0 - angle <= tuning.backstab_angle \
			and not NO_BACKSTAB.has(get_state()):
		kind = Defs.CriticalKind.BACK
	if kind != Defs.CriticalKind.NONE and find_critical_stage(attacker, kind) == null:
		return Defs.CriticalKind.NONE
	return kind


## 押せるかの判断・印の絵・始まりが続けて聞く。同じ刻みで 2 体が動いていなければ、前の答えを返す。
func find_critical_stage(attacker: ActorBase, kind: Defs.CriticalKind) -> CriticalStage:
	var key := [Engine.get_physics_frames(), attacker.get_instance_id(), kind, attacker.global_position, global_position]
	if key != _stage_key:
		_stage_key = key
		_stage = CriticalStage.find(attacker, self, kind,
				_data.critical_gap.x if kind == Defs.CriticalKind.FRONT else _data.critical_gap.y)
	return _stage


func begin_critical(attacker: ActorBase, kind: Defs.CriticalKind, damage: float) -> void:
	var stage := find_critical_stage(attacker, kind)
	if stage != null and is_alive():
		_machine.force(CRITICAL, {"attacker": attacker, "kind": kind, "damage": damage, "stage": stage})


## 刃が刺さり切った。
func take_critical(attacker: ActorBase, kind: Defs.CriticalKind, damage: float) -> void:
	_take_critical(attacker, kind, damage)
	if is_alive():
		_brain.notice(attacker, &"hit")


## 刃が抜けた。attacker は、もういなければ null。体力が尽きていれば、ここで倒れる。
func release_critical(attacker: ActorBase, kind: Defs.CriticalKind) -> void:
	if attacker != null:
		_release_critical(attacker, kind)
	if not is_alive():
		_motor.start_shove(Vector3.ZERO, Vector2.ZERO)
		died.emit(self)


func restore_collision() -> void:
	collision_mask = _mask


func _on_hit_received(hit: HitData, result: HitResult) -> void:
	if result.outcome == Defs.Outcome.KILLED:
		_motor.start_shove(hit.direction, DataDB.get_enemy_tuning().push_heavy)
	if result.outcome == Defs.Outcome.BLOCKED and get_state() != ATTACK:
		_machine.force(GUARD_HIT, {"hit": hit})
	if result.outcome != Defs.Outcome.HIT:
		return
	if is_instance_valid(hit.attacker):
		_brain.notice(hit.attacker, &"hit")
	_flinch_idle = 0.0
	if result.just_broken:
		_flinch_count = 0
		_counter_wait = -1.0
		_machine.force(STAGGER, {"hit": hit})
	elif _state.resists_hurt() or hit.poise_damage <= 0.0 or _poise.get_armor() > 0.0:
		if hit.poise_damage > 0.0 and not _data.flinches and get_state() == ATTACK:
			_play_hit_twitch(hit.direction, 0.5)
		return
	elif hit.weight != Defs.HitWeight.LIGHT:
		_counter_wait = -1.0
		_machine.force(HURT, {"hit": hit})
	elif _data.flinches:
		if not is_flinch_limited():
			_counter_wait = -1.0
			_machine.force(HURT, {"hit": hit})
		elif get_state() in [DOWN, WAKE] or _flinch_count < _data.flinch_limit:
			_flinch_count += 1
			_machine.force(HURT, {"hit": hit})
		else:
			_play_hit_twitch(hit.direction, 1.0)
			if get_state() != ATTACK and _counter_wait < 0.0:
				queue_flinch_counter()
	else:
		_play_hit_twitch(hit.direction, 0.5)


func _on_died(_actor: ActorBase) -> void:
	set_resting(false)
	set_target(null)
	# 体は床に残し、ほかの体と攻撃には触れなくする。ロックオンは is_alive を見て外れる。
	collision_layer = 0
	collision_mask = CORPSE_MASK
	_hurtbox.collision_layer = 0
	_machine.force(DEATH)
	Events.enemy_died.emit(self, get_echo_reward())


func _on_transitioned(from: StringName, to: StringName) -> void:
	_state = _machine.get_node(NodePath(String(to))) as EnemyState
	if from == ATTACK and to != ATTACK or to in [STAGGER, CRITICAL, DEATH]:
		_flinch_count = 0
		_counter_wait = -1.0
	if to in [STAGGER, CRITICAL, DEATH]:
		get_anim().clear_hit_twitch()


func _play_hit_twitch(direction: Vector3, scale: float) -> void:
	var tuning := DataDB.get_enemy_tuning()
	get_anim().play_hit_twitch(direction, tuning.hit_twitch_angle * scale, tuning.hit_twitch_times)


func _tick_flinch(delta: float) -> void:
	if not is_alive():
		return
	if _flinch_count > 0:
		_flinch_idle += delta
		if _flinch_idle >= DataDB.get_enemy_tuning().flinch_reset:
			_flinch_count = 0
			_flinch_idle = 0.0
	if _counter_wait >= 0.0:
		_counter_wait -= delta
		if _counter_wait < 0.0:
			_start_flinch_counter()


## 今、軽い攻撃のひるみ上限と打ち返しが効くか。counter_alone が true かつ複数戦の時は false（上限なし）。
func is_flinch_limited() -> bool:
	if _data.flinch_limit < 0:
		return false
	var tuning := DataDB.get_enemy_tuning()
	if tuning.counter_alone and _director != null and _director.has_ally_near(self, get_target(), tuning.counter_alone_range):
		return false
	return true


## 軽い攻撃で続けてひるめる上限に達しているか。
func is_flinch_capped() -> bool:
	return is_flinch_limited() and _flinch_count >= _data.flinch_limit


## ひるみ上限後の打ち返しを予約（または即開始）する。
func queue_flinch_counter() -> void:
	if not is_flinch_limited():
		_counter_wait = -1.0
		return
	if get_state() == ATTACK or _counter_wait >= 0.0 or (_state != null and _state.blocks_flinch_counter()):
		return
	var delay := DataDB.get_enemy_tuning().flinch_counter_delay
	if delay <= 0.0:
		_start_flinch_counter()
	else:
		_counter_wait = delay


## ひるみ上限に達した後の打ち返し。今ある効果と音（spark と alert の声）で知らせる。
func _start_flinch_counter() -> void:
	if not is_flinch_limited():
		_counter_wait = -1.0
		return
	if not is_alive() or get_state() == ATTACK or not _motor.is_grounded():
		return
	var target := get_target()
	if target == null or not target.is_alive():
		return
	if _state != null and _state.blocks_flinch_counter():
		return
	if _director != null and not _director.may_start():
		_counter_wait = maxf(_director.get_start_wait(), 0.02)
		return
	if _brain.flinch_counter():
		Fx.spawn_sized(&"spark", get_lock_point(), get_facing() + Vector3.UP * 0.4, 0.9)
		speak("alert")


func _on_action_event(event_name: StringName, value: String) -> void:
	if event_name == &"sfx":
		AudioManager.play_sfx_at(StringName(value), get_lock_point())


func _find_director() -> EnemyDirector:
	var node := get_parent()
	while node != null:
		if node is LevelRoot:
			return (node as LevelRoot).get_director()
		node = node.get_parent()
	return null
