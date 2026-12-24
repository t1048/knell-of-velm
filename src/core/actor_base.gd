class_name ActorBase
extends CharacterBody3D
## プレイヤー・敵・ボスの体の土台（architecture.md 4.4）。前は −Z。
## 子ノードの名前は固定: Health、Stamina、Poise、Hurtbox、Hitboxes、StateMachine、Visual、Collision。無い物は飛ばす。
## 子クラスは _think（入力か思考）と、下の「子クラスが答える」関数を上書きする。
## _ready と _physics_process を上書きするときは super を呼ぶ。

signal died(actor: ActorBase)  ## 体力が 0 になった瞬間の 1 回。命中が原因なら hit_received の後
signal hit_received(hit: HitData, result: HitResult)  ## NONE 以外の全部の結果で出る

@export var actor_id: StringName  ## assets と data の名前。例 &"risen_folk"
@export var faction: Defs.Faction = Defs.Faction.NEUTRAL
@export var lock_height: float = 1.2

var _freeze_ticks: int = 0  ## 残りの、止まる刻みの数
var _anim_frozen: bool = false
var _receiving: bool = false  ## receive_hit の途中。死亡の知らせを命中の知らせの後にする

@onready var _health := get_node_or_null(^"Health") as Health
@onready var _stamina := get_node_or_null(^"Stamina") as Stamina
@onready var _poise := get_node_or_null(^"Poise") as Poise
@onready var _machine := get_node_or_null(^"StateMachine") as StateMachine
@onready var _hitboxes := get_node_or_null(^"Hitboxes")


func _ready() -> void:
	if _health != null:
		_health.depleted.connect(_on_health_depleted)


func _physics_process(delta: float) -> void:
	if _freeze_ticks > 0:
		_freeze_ticks -= 1
		return
	if _anim_frozen:
		_set_anim_frozen(false)
	_think(delta)
	if _machine != null:
		_machine.physics_update(delta)
	move_and_slide()


# --- 子クラスが答える ---

## 入力または思考。状態機械の前に、物理の刻みごとに 1 回。
func _think(_delta: float) -> void:
	pass


## 演出・致命の間など、攻撃が何も起こさないか。
func _is_untouchable() -> bool:
	return false


## 回避などの無敵時間の中か。
func _is_invulnerable() -> bool:
	return false


## 受け流しの受付中なら、受け流せる角度（正面からの片側の度）。受付の外なら負。
func _get_parry_angle() -> float:
	return -1.0


## 構えている盾。構えていなければ null。
func _get_guard() -> ShieldData:
	return null


## 自分の軽減（弱点・背後の倍率を含む）を掛けたダメージ。小数はそのまま返してよい。
func _mitigate(hit: HitData) -> float:
	return hit.damage


# --- 命中 ---

func is_alive() -> bool:
	return _health == null or _health.get_maximum() <= 0.0 or _health.get_current() > 0.0


## 処理順は combat.md 2 章。停止の秒は、当たったときは技の hit_stop、ほかは data/feel.json。
func receive_hit(hit: HitData) -> HitResult:
	var result := HitResult.new()
	result.target = self
	if not is_alive() or _is_untouchable():
		return result
	_receiving = true
	var stop := 0.0
	if hit.evadable and _is_invulnerable():
		result.outcome = Defs.Outcome.EVADED
	elif hit.parryable and _is_facing(hit, _get_parry_angle()):
		result.outcome = Defs.Outcome.PARRIED
		stop = DataDB.get_feel(&"parried").stop
	elif hit.guardable and _get_guard() != null and _is_facing(hit, _get_guard().guard_angle):
		stop = _take_on_guard(hit, _get_guard(), result)
	else:
		stop = _take_direct(hit, result)
	if not is_alive():
		result.outcome = Defs.Outcome.KILLED
		stop = maxf(stop, DataDB.get_feel(&"death" if faction == Defs.Faction.PLAYER else &"kill").stop)
	if is_instance_valid(hit.attacker):
		if result.outcome == Defs.Outcome.PARRIED:
			hit.attacker.on_parried(self)
		if hit.stops_attacker:
			hit.attacker.freeze(stop)
	freeze(stop)
	hit_received.emit(hit, result)
	Events.hit_landed.emit(hit, result)
	_receiving = false
	if result.outcome == Defs.Outcome.KILLED:
		died.emit(self)
	return result


## 受け流された側。判定を止める。よろけや体幹の減りは子クラスが super の後に足す。
func on_parried(_by: ActorBase) -> void:
	end_hitboxes()


## 出している判定を全部止める。
func end_hitboxes() -> void:
	if _hitboxes == null:
		return
	for child: Node in _hitboxes.get_children():
		if child is Hitbox:
			(child as Hitbox).end()


# --- 致命と背後攻撃（combat.md 7 章）。条件は受ける側が答える ---

## 今 attacker が軽攻撃を押せば出る致命。位置を合わせられない場所なら NONE。
func get_critical_kind(_attacker: ActorBase) -> Defs.CriticalKind:
	return Defs.CriticalKind.NONE


## 2 体が立つ所。合わせられなければ null。
func find_critical_stage(_attacker: ActorBase, _kind: Defs.CriticalKind) -> CriticalStage:
	return null


## 致命を受け始める。刺さる・抜ける・倒れる・起きるは、受けた側が自分で進める。
func begin_critical(_attacker: ActorBase, _kind: Defs.CriticalKind, _damage: float) -> void:
	pass


## 致命を入れている、または受けている間か。この間は双方とも攻撃を受けない。
func is_in_critical() -> bool:
	return false


## 刃が刺さり切った瞬間に 1 回。双方を止めて知らせる。倒れても died は出さない（刃が抜けたときに、呼んだ側が出す）。
func _take_critical(attacker: ActorBase, kind: Defs.CriticalKind, damage: float) -> void:
	var hit := HitData.new()
	hit.attacker = attacker
	hit.damage = damage
	hit.direction = attacker.get_facing()
	_receiving = true
	_lose_health(_mitigate(hit), HitResult.new())
	_receiving = false
	_stop_both(attacker, DataDB.get_feel(&"critical").stop)
	Events.critical_landed.emit(attacker, self, kind)


## 刃が抜けた瞬間に 1 回。
func _release_critical(attacker: ActorBase, kind: Defs.CriticalKind) -> void:
	_stop_both(attacker, DataDB.get_feel(&"critical_pull").stop)
	Events.critical_pulled.emit(attacker, self, kind)


## 刻みの終わりに、同時に止める。処理の順が違う 2 体で、止まる刻みの数がずれないようにする。
func _stop_both(attacker: ActorBase, seconds: float) -> void:
	attacker.freeze.call_deferred(seconds)
	freeze.call_deferred(seconds)


# --- 向きと移動。状態が physics_update の中で呼ぶ（move_and_slide は土台が後で 1 回だけ呼ぶ） ---

func get_lock_point() -> Vector3:
	return global_position + Vector3.UP * lock_height


## 水平。長さ 1。
func get_facing() -> Vector3:
	var forward := -global_basis.z
	forward.y = 0.0
	return forward.normalized() if forward.length_squared() > 0.0001 else Vector3.FORWARD


func turn_toward(direction: Vector3, degrees_per_sec: float, delta: float) -> void:
	direction.y = 0.0
	if direction.length_squared() < 0.0001:
		return
	var limit := deg_to_rad(degrees_per_sec) * delta
	rotate_y(clampf(get_facing().signed_angle_to(direction, Vector3.UP), -limit, limit))


## 水平の速度を wanted（m/s）へ近づける。遅くなる向きのときは減速の値を使う。
func move_toward_velocity(wanted: Vector3, acceleration: float, deceleration: float, delta: float) -> void:
	var current := Vector3(velocity.x, 0.0, velocity.z)
	wanted.y = 0.0
	var rate := acceleration if wanted.length_squared() >= current.length_squared() else deceleration
	current = current.move_toward(wanted, rate * delta)
	velocity.x = current.x
	velocity.z = current.z


func apply_gravity(gravity: float, max_fall_speed: float, delta: float) -> void:
	if is_on_floor():
		velocity.y = minf(velocity.y, 0.0)
	else:
		velocity.y = maxf(velocity.y - gravity * delta, -max_fall_speed)


## 技の前進（9.2 の lunge）。水平の速度を、この刻みで進む分に置き換える。前進の外では止まる。
## toward を渡すと、その相手の keep メートル手前で止まる。
func apply_lunge(delta: float, toward: ActorBase = null, keep: float = 0.0) -> void:
	var anim := get_anim()
	var step := anim.get_lunge_step(delta) if anim != null else 0.0
	if toward != null:
		var gap := toward.global_position - global_position
		gap.y = 0.0
		step = minf(step, maxf(gap.length() - keep, 0.0))
	var speed := get_facing() * step / delta
	velocity.x = speed.x
	velocity.z = speed.z


# --- 停止 ---

## 動きとアニメーションだけを止める。Engine.time_scale は使わない。重なったら長いほうが残る。
## 秒は、いちばん近い物理の刻みに丸める。
func freeze(seconds: float) -> void:
	_freeze_ticks = maxi(_freeze_ticks, roundi(seconds * Engine.physics_ticks_per_second))
	if _freeze_ticks > 0:
		_set_anim_frozen(true)


func is_frozen() -> bool:
	return _freeze_ticks > 0


## Visual が無ければ null。
func get_anim() -> AnimDriver:
	return get_node_or_null(^"Visual") as AnimDriver


func _set_anim_frozen(frozen: bool) -> void:
	_anim_frozen = frozen
	var anim := get_anim()
	if anim != null:
		anim.set_frozen(frozen)


# --- 命中の中身 ---

## 盾で受けた。体幹は減らない。止める秒を返す。
func _take_on_guard(hit: HitData, guard: ShieldData, result: HitResult) -> float:
	result.outcome = Defs.Outcome.BLOCKED
	var cut := guard.cut_physical
	if hit.damage_type == Defs.DamageType.RESONANCE:
		cut = guard.cut_resonance
	elif hit.damage_type == Defs.DamageType.FIRE:
		cut = guard.cut_fire
	_lose_health(hit.damage * (1.0 - cut), result)
	var cost := hit.guard_stamina * (1.0 - guard.stability)
	if _stamina != null and cost > 0.0:
		_stamina.spend(cost)
		if _stamina.get_current() <= 0.0:
			result.outcome = Defs.Outcome.GUARD_BROKEN
			return DataDB.get_feel(&"guard_broken").stop
	return DataDB.get_feel(&"blocked").stop


func _take_direct(hit: HitData, result: HitResult) -> float:
	result.outcome = Defs.Outcome.HIT
	_lose_health(_mitigate(hit), result)
	if _poise == null:
		return hit.hit_stop
	var was_up := _poise.get_current() > 0.0
	result.poise_broken = _poise.damage(hit.poise_damage)
	result.just_broken = result.poise_broken and was_up
	return maxf(hit.hit_stop, DataDB.get_feel(&"poise_broken").stop) if result.just_broken else hit.hit_stop


## 小数は切り上げ。掛け算の誤差（110.00000001 など）で 1 増えないようにする。
func _lose_health(amount: float, result: HitResult) -> void:
	if _health != null:
		result.damage_dealt = _health.damage(ceilf(amount - 0.001))


## 攻撃が、正面から片側 angle 度以内で来たか。angle が負なら受けられない。
func _is_facing(hit: HitData, angle: float) -> bool:
	if angle < 0.0:
		return false
	var from := -hit.direction
	from.y = 0.0
	return from.length_squared() < 0.0001 or rad_to_deg(get_facing().angle_to(from)) <= angle


func _on_health_depleted() -> void:
	# 落下など、命中でない死。
	if not _receiving:
		died.emit(self)
