class_name PlayerCombat
extends Node
## 主人公の攻撃: 技を選び、スタミナを使い、向きの相手を決め、判定と踏ん張りを出し入れする。Player の子。
## いつ何へ移れるかは states/attack.gd。時刻と値は data/（moves/player.json・weapons.json・growth.json）。

const LOCKABLE := &"lockable"
const RUN_MARGIN := 0.5  ## 走りとダッシュの速さの、この割合より速ければダッシュ中とみなす
const STICK_SHARE := 0.5  ## 移動の入力があるときは、寄せる相手をこの割合まで入力の向きに絞る
const WAVE_SOUND := &"royal_wave"
const LINK_BLEND := 0.08  ## 続きとして作ったクリップどうし・立ちや回避からのつなぎ 秒
const SHIFT_BLEND := 0.14  ## 振り抜いた姿勢から、構えで始まる技へ移るとき

var _player: Player
var _anim: AnimDriver
var _stamina: Stamina
var _poise: Poise
var _hitboxes: Node
var _weapon := WeaponData.new()

var _move: MoveData  ## 今の技。攻撃していなければ null
var _charged: bool = false
var _next: StringName  ## 次に軽攻撃で出る技
var _rest: float = INF  ## 攻撃を離れてからの秒
var _armor: int = -1  ## 今効いている踏ん張りの区間の番号
var _hitbox: Hitbox

@onready var _tuning := DataDB.get_player()


func setup(player: Player) -> void:
	_player = player
	_anim = player.get_anim()
	_stamina = player.get_node(^"Stamina")
	_poise = player.get_node(^"Poise")
	_hitboxes = player.get_node(^"Hitboxes")
	_anim.active_started.connect(_on_active_started)
	_anim.active_ended.connect(_on_active_ended)


func set_weapon(weapon: WeaponData) -> void:
	_weapon = weapon
	_next = &""
	var blade := _hitboxes.get_node(^"weapon") as Hitbox
	# 武器の原点は握り、+Y が刃先、+Z が切る側（architecture.md 12.1）。柄のある武器は、柄と穂に分ける。
	blade.shape = _make_blade(weapon)
	blade.local_offset = Transform3D(Basis.IDENTITY, Vector3(0.0,
			(weapon.shaft_length + weapon.blade_length) * 0.5, (weapon.blade_edge.y - weapon.blade_edge.x) * 0.5))
	blade.weak_shape = _make_rod(weapon.shaft_length, weapon.blade_radius) if weapon.shaft_length > 0.0 else null
	blade.weak_offset = Transform3D(Basis.IDENTITY, Vector3.UP * weapon.shaft_length * 0.5)


## 幅のある刃は板、ほかは丸い棒。
func _make_blade(weapon: WeaponData) -> Shape3D:
	var length := weapon.blade_length - weapon.shaft_length
	if weapon.blade_edge == Vector2.ZERO:
		return _make_rod(length, weapon.blade_radius)
	var slab := BoxShape3D.new()
	slab.size = Vector3(weapon.blade_radius * 2.0, length, weapon.blade_edge.x + weapon.blade_edge.y)
	return slab


func _make_rod(length: float, radius: float) -> CapsuleShape3D:
	var rod := CapsuleShape3D.new()
	rod.radius = radius
	rod.height = length
	return rod


## 今の技。攻撃していなければ null。敵が、振り始めと隙を読むのに使う。
func get_move() -> MoveData:
	return _move


## 瞬間移動・復帰の後。
func reset() -> void:
	_next = &""
	_rest = INF


## 物理の刻みごとに 1 回。
func tick(delta: float) -> void:
	if _move == null:
		_rest += delta


## 今の状況で intent（軽か強）が出す技。
func choose(intent: PlayerInput.Intent) -> MoveData:
	var id := _weapon.heavy
	if _player.get_state() == Player.DODGE:
		id = _weapon.dodge
	elif _player.get_state() == Player.MOVE \
			and _player.get_move_speed() > lerpf(_tuning.run_speed, _tuning.sprint_speed, RUN_MARGIN):
		id = _weapon.run
	elif intent == PlayerInput.Intent.LIGHT:
		var linked := _next != &"" and _rest < _tuning.combo_reset
		id = _next if linked else _weapon.light[0]
	return DataDB.get_move(_player.actor_id, id)


func begin(move: MoveData) -> void:
	var linked := _rest > 0.0 or move.id == _next and move.id != _weapon.light[0]
	_move = move
	_next = move.next
	_rest = 0.0
	_charged = false
	_armor = -1
	_stamina.spend(move.stamina)
	_anim.play_action(move, LINK_BLEND if linked else SHIFT_BLEND)


## 攻撃の状態を抜けるとき。途中で中断されたときも通る。
func finish() -> void:
	_player.end_hitboxes()
	_poise.set_armor(0.0)
	_player.get_looks().set_blade_glow(false)
	_move = null


## 十分に溜めた。この一振りの威力と体幹が上がる。波を出す武器は、放つまで刃が光る。
func charge() -> void:
	_charged = true
	_player.get_looks().set_blade_glow(_sends_wave())
	_player.charge_ready.emit()


## 踏ん張りを技の区間に合わせる。入った瞬間に 1 回だけ入れる（受けて減った分を戻さない）。
func update_armor(time: float) -> void:
	var current := -1
	for index: int in _move.armor.size():
		if time >= _move.armor[index].x and time < _move.armor[index].y:
			current = index
	if current != _armor:
		_armor = current
		_poise.set_armor(_move.armor[current].z if current >= 0 else 0.0)


## 攻撃を向ける相手。ロックオン中はその相手。していなければ、届く距離にいて、振る前に向き直れる角度の、
## いちばん正面に近い相手。wish は移動の入力の向き（無ければ ZERO）。いなければ null。
func find_target(wish: Vector3) -> ActorBase:
	return find_ahead(wish, _weapon.blade_length + _move.lunge.z + _tuning.aim_margin, _move.track_until)


## 同じ選び方で、reach m 以内・seconds 秒で向き直れる相手。鐘技も使う。
func find_ahead(wish: Vector3, reach: float, seconds: float) -> ActorBase:
	var locked := _player.get_lock_target()
	if locked != null:
		return locked
	var ahead := wish if wish != Vector3.ZERO else _player.get_facing()
	var best_angle := deg_to_rad(_tuning.attack_turn_speed * seconds)
	if wish != Vector3.ZERO:
		best_angle *= STICK_SHARE
	var best: ActorBase = null
	for node: Node in get_tree().get_nodes_in_group(LOCKABLE):
		var other := node as ActorBase
		if other == null or not other.is_alive():
			continue
		var gap := other.global_position - _player.global_position
		if absf(gap.y) > other.lock_height:
			continue  # 段の上や下の相手には寄せない
		gap.y = 0.0
		if gap.length() <= reach and ahead.angle_to(gap) < best_angle:
			best = other
			best_angle = ahead.angle_to(gap)
	return best


## 致命か背後攻撃を出せる相手。ロックオン中の相手が先。その相手に出せなければ、いちばん正面に近い相手。
func find_critical() -> ActorBase:
	var locked := _player.get_lock_target()
	if locked != null and _player.can_critical(locked):
		return locked
	var best: ActorBase = null
	var best_angle := deg_to_rad(_tuning.critical_face_angle)
	for node: Node in get_tree().get_nodes_in_group(LOCKABLE):
		var other := node as ActorBase
		if other == null or other == locked:
			continue
		var gap := other.global_position - _player.global_position
		gap.y = 0.0
		if _player.get_facing().angle_to(gap) <= best_angle and _player.can_critical(other):
			best = other
			best_angle = _player.get_facing().angle_to(gap)
	return best


## 相手の軽減の前。
func get_critical_damage(kind: Defs.CriticalKind) -> float:
	var share := DataDB.get_growth().backstab_mult if kind == Defs.CriticalKind.BACK else 1.0
	return get_power() * _weapon.critical * share


## 武器の攻撃力（combat.md 1 章）。清鐘の間は上がる。
func get_power() -> float:
	return GameState.get_attack_power(_weapon.id) * _player.get_arts().get_attack_mult()


func _make_hit(index: int) -> HitData:
	var hit := HitData.new()
	hit.attacker = _player
	hit.move_id = _move.id
	hit.damage = get_power() * _move.mult * (_move.charged_mult if _charged else 1.0)
	hit.damage_type = _move.damage_type
	hit.poise_damage = _move.poise * (_move.charged_poise if _charged else 1.0)
	hit.guard_stamina = _move.guard_stamina
	hit.weight = _move.weight
	hit.guardable = _move.is_guardable(index)
	hit.parryable = _move.is_parryable(index)
	hit.evadable = _move.evadable
	hit.hit_stop = _move.hit_stop
	return hit


## 柄で当たったとき（懐に入られた長槍）。
func _weaken(hit: HitData) -> HitData:
	if _weapon.shaft_length <= 0.0:
		return null
	var weak := hit.copy()
	weak.damage *= _weapon.shaft_mult
	weak.poise_damage *= _weapon.shaft_mult
	weak.hit_stop *= _weapon.shaft_mult
	weak.weight = Defs.HitWeight.LIGHT
	weak.glancing = true
	return weak


# --- 王の剣の波（combat.md 8 章） ---

func _sends_wave() -> bool:
	return _charged and _move != null and _move.id == _weapon.heavy and _weapon.wave_range > 0.0


## 足もとから前へ、床を伝う響きの波。刃とは別に当たり、壁で止まる。
func _send_wave() -> void:
	_player.get_looks().set_blade_glow(false)
	var hit := HitData.new()
	hit.attacker = _player
	hit.move_id = _move.id
	hit.damage = get_power() * _weapon.wave_mult
	hit.damage_type = Defs.DamageType.RESONANCE
	hit.poise_damage = _weapon.wave_poise
	var wave := _player.get_arts().add_ring()
	wave.arc = _weapon.wave_angle
	wave.glow = PlayerArts.WAVE_GLOW
	wave.start(hit, _weapon.wave_range, _weapon.wave_speed, _weapon.wave_height, _weapon.wave_thickness)
	AudioManager.play_sfx_at(WAVE_SOUND, _player.get_lock_point())


func _on_active_started(index: int) -> void:
	if _move == null or _move.hitbox == &"":
		return
	_hitbox = _hitboxes.get_node_or_null(NodePath(String(_move.hitbox))) as Hitbox
	if _hitbox != null:
		var hit := _make_hit(index)
		_hitbox.begin(hit, _weaken(hit))
	else:
		push_error("PlayerCombat: 判定 %s がない（%s）" % [_move.hitbox, _move.id])
	if _sends_wave():
		_send_wave()


func _on_active_ended(_index: int) -> void:
	if _hitbox != null:
		_hitbox.end()
