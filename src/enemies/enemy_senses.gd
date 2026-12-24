class_name EnemySenses
extends Node
## 感知（combat.md 12 章）: 視界・足音・近さ。EnemyBase の子。値は data/enemies.json。
## 気づきは一瞬でなく、感じ続けている間に溜まる。気づいた後は、見えているかだけを調べる。

const WALL_MASK := 1  ## world。手すりや瓦礫（world_low）は視線を遮らない
const EYE := 0.88  ## 目の高さ。身長に対する割合
const HEAD := 0.45  ## 相手の頭。胸（get_lock_point）からの高さ m
const LEVEL := 2.5  ## 伏せた敵が起きるのは、高さの差がこれ以内のとき m
const FORGET := 0.5  ## 溜まった気づきが減る速さ 毎秒

var _enemy: EnemyBase
var _notice: float = 0.0  ## 0〜1。1 で気づく
var _reason: StringName
var _wait: float = 0.0
var _rate: float = 0.0  ## 今、毎秒どれだけ溜まるか
var _clear: bool = false  ## 視線が通っているか（see_interval ごとの結果）

@onready var _tuning := DataDB.get_enemy_tuning()


func setup(enemy: EnemyBase) -> void:
	_enemy = enemy


func reset() -> void:
	_notice = 0.0
	_rate = 0.0
	_clear = false
	_reason = &""
	_wait = randf() * _tuning.see_interval  # 群れの視線の計算を、同じ刻みに集めない


## 視界の中にいて、壁に遮られていないか。
func can_see(target: ActorBase) -> bool:
	var data := _enemy.get_enemy_data()
	var gap := target.global_position - _enemy.global_position
	if gap.length() > data.sight_range:
		return false
	gap.y = 0.0
	return rad_to_deg(_enemy.get_facing().angle_to(gap)) <= data.sight_angle and has_line(target)


## 向きによらず、目から相手の胸か頭が見えるか。
func has_line(target: ActorBase) -> bool:
	var space := _enemy.get_world_3d().direct_space_state
	var eye := _enemy.global_position + Vector3.UP * _enemy.get_enemy_data().height * EYE
	var chest := target.get_lock_point()
	for point: Vector3 in [chest, chest + Vector3.UP * HEAD]:
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, point, WALL_MASK)).is_empty():
			return true
	return false


## 走りの足音が聴こえるか。壁越しは半分の距離。歩きと立っている相手は、ごく近くでだけ気づく（is_close）。
func can_hear(target: ActorBase) -> bool:
	var player := DataDB.get_player()
	var speed := Vector2(target.velocity.x, target.velocity.z).length()
	if speed < lerpf(player.walk_speed, player.run_speed, 0.5):
		return false
	var reach := _enemy.get_enemy_data().hear_run
	var distance := _enemy.global_position.distance_to(target.global_position)
	return distance <= reach * 0.5 or distance <= reach and has_line(target)


## 歩きが聴こえる近さに、壁を挟まずにいるか。
func is_close(target: ActorBase, distance: float) -> bool:
	var gap := target.global_position - _enemy.global_position
	return absf(gap.y) <= LEVEL and gap.length() <= distance and has_line(target)


## 気づいていない間、物理の刻みごとに 1 回。気づいたら true。
func watch(target: ActorBase, delta: float) -> bool:
	_wait -= delta
	if _wait <= 0.0:
		_wait += _tuning.see_interval
		_measure(target)
	_notice = clampf(_notice + (_rate if _rate > 0.0 else -FORGET) * delta, 0.0, 1.0)
	return _notice >= 1.0


## 気づいた後、物理の刻みごとに 1 回。見えていれば true。
func track(target: ActorBase, delta: float) -> bool:
	_wait -= delta
	if _wait <= 0.0:
		_wait += _tuning.see_interval
		_clear = _enemy.global_position.distance_to(target.global_position) \
				<= _enemy.get_enemy_data().leash_range and has_line(target)
	return _clear


## 気づいた直後。次に調べるまで、見えていることにする。
func mark_seen() -> void:
	_notice = 0.0
	_clear = true
	_wait = _tuning.see_interval


## 何で気づきかけているか: sight・run・close（確認用）。
func get_reason() -> StringName:
	return _reason


func _measure(target: ActorBase) -> void:
	var data := _enemy.get_enemy_data()
	var seconds := INF
	if can_see(target):
		var far := _enemy.global_position.distance_to(target.global_position) / data.sight_range
		seconds = lerpf(_tuning.notice_sight.x, _tuning.notice_sight.y, far)
		_reason = &"sight"
	elif can_hear(target):
		seconds = _tuning.notice_hear
		_reason = &"run"
	elif is_close(target, data.hear_walk):
		seconds = _tuning.notice_close
		_reason = &"close"
	_rate = 1.0 / seconds
