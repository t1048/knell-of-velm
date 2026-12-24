class_name BearerBrain
extends EnemyBrain
## 灯持ちの判断（combat.md 13 章）: 今の間合いで出せる技だけを選ぶ。投げるのは、玉の道に壁も仲間も無いときだけ。

const THROW := &"atk_throw"
const POUR := &"atk_pour"
const SWING := &"atk_swing"
const THROW_LEVEL := 6.0  ## 投げるときの、相手との高さの差の上限 m
const LANE_TIME := 8  ## 玉の道を調べ直す間隔 刻み
const LANE_STEPS := 5
const LANE_WIDTH := 0.6  ## 仲間がこれより近くを塞いでいれば投げない m
const LANE_END := 0.5  ## 相手の手前は調べない m
const HAND_HEIGHT := 1.78
const CORNERED_REACH := 3.4  ## 下がれないとき、これより近い相手には、踏み込んで提灯を振る m
const OFF_MESH := 1.5  ## 相手がナビの面からこれより離れていれば、灯鐘の部屋などにいる m

var _lane_open: bool = true
var _lane_tick: int = -LANE_TIME
var _cornered: bool = false


## 下がる先が無い（BearerChase が決める）。
func set_cornered(cornered: bool) -> void:
	_cornered = cornered


## 続けて見えていない秒。
func get_unseen() -> float:
	return _unseen


## 今、手から相手の胸までの玉の道に、壁も仲間も無いか。
func is_lane_open() -> bool:
	var now := Engine.get_physics_frames()
	if now - _lane_tick >= LANE_TIME:
		_lane_tick = now
		_lane_open = _check_lane()
	return _lane_open


## 決めた技が、もう出せない間合いになったか。
func is_plan_spoiled() -> bool:
	if _plan == null:
		return false
	if _plan.id == SWING:
		return get_distance() > CORNERED_REACH + 0.4
	return not _is_in_reach(_plan, get_distance()) or _plan.id == THROW and not is_lane_open()


## 間合いを問わない抽選はしない。遠くで提灯を振ると決めて、走り寄らないように。
func _draw(distance: float, angle_deg: float) -> MoveData:
	if distance == INF:
		distance = get_distance()
		angle_deg = get_angle()
	var ready: Array[MoveData] = []
	for id: StringName in _enemy.get_enemy_data().moves:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move == null or _cooldowns.get(id, 0.0) > 0.0 or angle_deg > move.angle:
			continue
		var reach := CORNERED_REACH if id == SWING and _cornered else move.range.y
		if distance >= move.range.x and distance <= reach * REACH_SHARE and _suits(id):
			ready.append(move)
	return _pick(ready)


func _suits(id: StringName) -> bool:
	match id:
		THROW:
			return absf(_known.y - _enemy.global_position.y) <= THROW_LEVEL and is_lane_open()
		POUR:
			return not FirePool.is_wet(_enemy.get_world_3d().direct_space_state, _enemy.global_position)
	return true


func _is_in_reach(move: MoveData, distance: float) -> bool:
	if move.id == THROW:
		return distance >= move.range.x and distance <= move.range.y * REACH_SHARE and get_angle() <= move.angle \
				and absf(_known.y - _enemy.global_position.y) <= THROW_LEVEL
	return super(move, distance)


## 道をたどって寄らないので、相手が敵の入れない部屋にいるかを、ナビの面からの離れで見る。
func _is_barred() -> bool:
	var target := _enemy.get_target()
	if target == null:
		return false
	var near := NavigationServer3D.map_get_closest_point(_enemy.get_world_3d().navigation_map, target.global_position)
	return Vector2(near.x - target.global_position.x, near.z - target.global_position.z).length() > OFF_MESH


func _check_lane() -> bool:
	var target := _enemy.get_target()
	if target == null:
		return false
	var special := _enemy.get_enemy_data().special
	var from := _enemy.global_position + Vector3.UP * HAND_HEIGHT
	var to := target.get_lock_point()
	var speed: float = special[&"fire_speed"]
	var fall: float = special[&"fire_gravity"]
	var velocity := Projectile.solve_arc(from, to, speed, fall)
	var seconds := maxf(Vector2(to.x - from.x, to.z - from.z).length() - LANE_END, 0.0) / speed
	var space := _enemy.get_world_3d().direct_space_state
	var last := from
	for step: int in range(1, LANE_STEPS + 1):
		var time := seconds * step / LANE_STEPS
		var at := from + velocity * time + Vector3.DOWN * 0.5 * fall * time * time
		if not space.intersect_ray(PhysicsRayQueryParameters3D.create(last, at, Projectile.WALL)).is_empty():
			return false
		last = at
	var director := _enemy.get_director()
	return director == null or not director.blocks_lane(_enemy, target.global_position, LANE_WIDTH)
