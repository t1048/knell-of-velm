extends "res://src/enemies/states/attack.gd"
## ボスの技。敵の技に、events の 2 つを足す（data/README.md）:
##   dash … 技の途中の前進。"距離 m,秒"。1 回目の前進は lunge に書く。
##   aim … 技の途中で向き直ってよい間。on から off まで。速さは special の aim_turn 度/秒。
## 前進が長い技（突進）は、進む線の上に前からいる相手の、手前 special の charge_keep m で止まる。脇へ避けた相手の横は走り抜ける。
## どれも書いていない技は、敵の技とまったく同じに動く。

const DASH := &"dash"
const AIM := &"aim"
const LANE := 0.75  ## 相手が進む線からこれより横へ外れていれば、体が当たらずに走り抜ける m

var _dashes: Array[Vector3] = []  ## 前進。lunge と同じ x = 開始、y = 終了、z = 距離 m
var _aims: Array[Vector2] = []  ## 向き直ってよい間
var _keep: float = KEEP
var _aim_turn: float = 0.0
var _rushing: bool = false


func enter(from: StringName, params: Dictionary) -> void:
	super(from, params)
	_keep = data.special.get(&"charge_keep", KEEP)
	_aim_turn = data.special.get(&"aim_turn", data.turn_speed)
	_rushing = false
	_dashes.clear()
	_aims.clear()
	for event: Dictionary in _move.events:
		_read_event(event["time"], event["name"], event["value"])
	if not _dashes.is_empty() or _move.lunge.z >= tuning.charge_distance and data.special.has(&"charge_keep"):
		_dashes.push_front(_move.lunge)


func _read_event(time: float, event_name: StringName, value: String) -> void:
	if event_name == DASH:
		var parts := value.split_floats(",")
		_dashes.append(Vector3(time, time + parts[1], parts[0]))
	elif event_name == AIM and value == "on":
		_aims.append(Vector2(time, INF))
	elif event_name == AIM and not _aims.is_empty():
		_aims[-1].y = time


func physics_update(delta: float) -> void:
	if _dashes.is_empty() and _aims.is_empty():
		super(delta)
		return
	var time := enemy.get_anim().get_time()
	enemy.get_combat().update_armor(time)
	if enemy.get_target() != null:
		_turn(time, delta)
	if _dashes.is_empty():
		motor.lunge(delta, enemy.get_target(), KEEP, false)
		return
	var wanted := _get_step(time, minf(time + delta, _length))
	_rushing = wanted > 0.0
	var step := minf(wanted, _get_room())
	motor.glide(enemy.get_facing() * step / delta, delta)


## この刻みに、突進で進んでいるか（相手の手前で止まっている間も含む）。
func is_rushing() -> bool:
	return _rushing


func _turn(time: float, delta: float) -> void:
	if time < _move.track_until:
		enemy.turn_toward(brain.get_direction(),
				data.attack_turn_speed if data.attack_turn_speed >= 0.0 else data.turn_speed, delta)
		return
	for span: Vector2 in _aims:
		if time >= span.x and time < span.y:
			enemy.turn_toward(brain.get_direction(), _aim_turn, delta)


## from 秒から to 秒までに進む距離 m。
func _get_step(from: float, to: float) -> float:
	var step := 0.0
	for span: Vector3 in _dashes:
		if span.y > span.x:
			step += span.z * (clampf(inverse_lerp(span.x, span.y, to), 0.0, 1.0)
					- clampf(inverse_lerp(span.x, span.y, from), 0.0, 1.0))
	return step


## 進む線の上の相手まで、あと何 m 進めるか。いなければ（避けた・通り過ぎた）限りなし。
func _get_room() -> float:
	var target := enemy.get_target()
	if target == null or not target.is_alive():
		return INF
	var gap := target.global_position - enemy.global_position
	gap.y = 0.0
	var along := gap.dot(enemy.get_facing())
	if along <= 0.0 or (gap - enemy.get_facing() * along).length() >= LANE:
		return INF
	return maxf(along - _keep, 0.0)
