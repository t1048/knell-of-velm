class_name EnemyMotor
extends Node
## 敵の移動: 道の探索、曲がり、仲間との間、落ちる縁、段差、落下。EnemyBase の子。
## 状態が physics_update の中で stand・go_to・steer・slide・lunge・shove のどれか 1 つを呼び、体が動いた後に after_move を呼ぶ。
## 重力・段差・坂・落下のダメージは主人公と同じ値（data/player.json）。

const FLOOR_MASK := 0b11  ## world と world_low
const REPATH := 0.3  ## 道を探し直す間隔 秒
const REPATH_MOVE := 0.8  ## 行き先がこれだけ動いたら、すぐ探し直す m
const CORNER := 0.35  ## 曲がり角に着いたとみなす距離 m
const BARRED := 1.5  ## 道の終わりが行き先からこれより離れていれば、届いていないとみなす m
const LEDGE_DROP := 0.9  ## 先の床がこれより低ければ、落ちる場所とみなす m
const PUSH_SPEED := 1.0  ## 仲間から離れる速さの上限 m/s
const PROBE_INSET := 0.04  ## 段の縁から、これだけ奥の高さを段の高さとする m
const SKIN := 0.02
const SMOOTH_TIME := 0.09  ## 段で跳んだ高さを、見た目だけ遅らせてならす時定数 秒
const WALK_SLACK := 0.12  ## can_walk で、歩ける面からのずれの上限 m
const WALK_RISE := 0.5  ## can_walk で、調べる 2 点の高さの差の上限 m
const STUCK_SPEED := 0.15  ## 進もうとしているのに、これより遅ければ引っかかっている m/s

var _body: EnemyBase
var _world: PlayerTuning
var _tuning: EnemyTuning
var _min_floor_y: float = 0.0
var _path := PackedVector3Array()
var _barred: bool = false  ## 道の終わりが、行き先に届いていないか
var _corner: int = 0
var _goal: Vector3 = Vector3.INF
var _repath: float = 0.0
var _stuck: float = 0.0  ## 続けて引っかかっている秒
var _pushing: bool = false  ## この刻みに、進もうとしたか
var _climbed: bool = false
var _floor_y: float = 0.0
var _top_y: float = 0.0
var _grounded: bool = true
var _offset: float = 0.0
var _last_position: Vector3
var _last_yaw: float = 0.0
var _turn_rate: float = 0.0  ## 度/秒
var _shove: Vector3
var _shove_time: float = 0.0
var _shove_length: float = 0.0


func setup(body: EnemyBase) -> void:
	_body = body
	_world = DataDB.get_player()
	_tuning = DataDB.get_enemy_tuning()
	var limit := deg_to_rad(_world.slope_angle)
	_min_floor_y = cos(limit) - 0.001
	body.floor_max_angle = limit
	body.floor_snap_length = _world.step_height
	body.floor_constant_speed = true


## 瞬間移動の後。
func reset() -> void:
	_path.clear()
	_goal = Vector3.INF
	_repath = 0.0
	_stuck = 0.0
	_shove_length = 0.0
	_grounded = true
	_offset = 0.0
	_last_position = _body.global_position
	_floor_y = _last_position.y
	_top_y = _floor_y
	_last_yaw = _body.rotation.y
	_turn_rate = 0.0
	_body.get_anim().position.y = 0.0
	_barred = false


func is_grounded() -> bool:
	return _grounded


## 向きを変えている速さ 度/秒。
func get_turn_rate() -> float:
	return _turn_rate


## 進もうとしているのに、壁や縁でしばらく進めていないか。
func is_stuck(seconds: float = 0.35) -> bool:
	return _stuck >= seconds


## 今の行き先まで、道が続いていないか（灯鐘の部屋・閉じた扉の向こうなど）。
func is_barred() -> bool:
	return _barred


## direction（長さ 1）へ distance m 先まで、床が続いているか。縁と壁からは体の半径だけ離れた所までしか、歩ける面が無い。
func can_walk(direction: Vector3, distance: float, probes: int = 2) -> bool:
	var map := _body.get_world_3d().navigation_map
	var last := _body.global_position.y
	for step: int in probes:
		var at := _body.global_position + direction * distance * (step + 1) / probes
		at.y = last
		var near := NavigationServer3D.map_get_closest_point(map, at)
		if _flat(near - at).length() > WALK_SLACK or absf(near.y - last) > WALK_RISE:
			return false
		last = near.y
	return true


# --- 状態が呼ぶ ---

## その場に立つ。face を渡すと、そちらへ向き直る。仲間と重なっていれば少しずれる。
func stand(delta: float, face: Vector3 = Vector3.ZERO) -> void:
	_body.turn_toward(face, _body.get_enemy_data().turn_speed, delta)
	var away := _get_separation()
	_drive(away if away.length() > 0.25 and _has_floor(away) else Vector3.ZERO, delta)


## 道に沿って point へ進む。weave は左右へのよろめき（度）。着いたかは呼ぶ側が距離で見る。
func go_to(point: Vector3, speed: float, delta: float, weave: float = 0.0) -> void:
	_update_path(point, delta)
	var next := _path[_corner] if _corner < _path.size() else point
	var last := _corner >= _path.size() - 1
	if last and _flat(next - _body.global_position).length() < CORNER:
		next = point  # 道の終わりまで来た。相手が道の外（壁ぎわなど）にいれば、直接寄る
	var way := _flat(next - _body.global_position)
	if way.length_squared() < 0.0004:
		stand(delta)
		return
	way = way.normalized()
	var swayed := way.rotated(Vector3.UP, deg_to_rad(weave))
	steer(swayed if weave != 0.0 and _has_floor(swayed) else way, speed, delta)


## 体を direction へ向けながら、向いているほうへ進む（足が横へ滑らない）。
func steer(direction: Vector3, speed: float, delta: float) -> void:
	var wish := (direction * speed + _get_separation() * PUSH_SPEED * 1.5).normalized()
	_body.turn_toward(wish, _body.get_enemy_data().turn_speed, delta)
	var facing := _body.get_facing()
	var along := maxf(facing.dot(wish), 0.0)
	_pushing = true
	_drive(facing * speed * along * along if _has_floor(facing) else Vector3.ZERO, delta)


## face を向いたまま direction へ進む。横歩き・後ろ歩きのクリップを持つ敵だけが使う。
func slide(direction: Vector3, speed: float, face: Vector3, delta: float) -> void:
	_body.turn_toward(face, _body.get_enemy_data().turn_speed, delta)
	_pushing = true
	var wanted := (direction * speed + _get_separation() * PUSH_SPEED).limit_length(speed)
	_drive(wanted if _has_floor(wanted) else Vector3.ZERO, delta)


## 技の前進。突進でなければ、落ちる縁で止まる。
func lunge(delta: float, toward: ActorBase, keep: float, charges: bool) -> void:
	_body.apply_lunge(delta, toward, keep)
	if not charges and not _has_floor(_flat(_body.velocity)):
		_body.velocity.x = 0.0
		_body.velocity.z = 0.0
	_finish(delta)


## 攻撃に押される始まり。push は x = 距離 m、y = 進み切るまでの秒。縁では止まらない（落とせる）。
func start_shove(direction: Vector3, push: Vector2) -> void:
	_shove = _flat(direction).normalized() * push.x
	_shove_time = 0.0
	_shove_length = push.y


## direction へ distance m まで押されるとき、from から reach m の中（margin だけ内側）に残れる距離 m。
## 始めから外にいれば distance のまま。margin の中にいれば、それより遠くへは押されない。
func get_push_room(from: Vector3, direction: Vector3, distance: float, reach: float, margin: float) -> float:
	var gap := _flat(_body.global_position - from)
	if gap.length() > reach:
		return distance
	reach = maxf(reach - margin, gap.length())
	var along := gap.dot(_flat(direction).normalized())
	return clampf(sqrt(maxf(along * along - gap.length_squared() + reach * reach, 0.0)) - along, 0.0, distance)


## 決まった速度で動く（致命の位置合わせ）。
func glide(velocity: Vector3, delta: float) -> void:
	_body.velocity.x = velocity.x
	_body.velocity.z = velocity.z
	_finish(delta)


## 決まった速度で跳びのく。落ちる縁の手前では進まない。
func hop(velocity: Vector3, delta: float) -> void:
	glide(velocity if _has_floor(velocity) else Vector3.ZERO, delta)


func shove(delta: float) -> void:
	if _shove_time >= _shove_length:
		_drive(Vector3.ZERO, delta)
		return
	var before := ease(_shove_time / _shove_length, 0.4)
	_shove_time = minf(_shove_time + delta, _shove_length)
	var speed := _shove * (ease(_shove_time / _shove_length, 0.4) - before) / delta
	_body.velocity.x = speed.x
	_body.velocity.z = speed.z
	_finish(delta)


# --- 体が動いた後 ---

func after_move(delta: float) -> void:
	var position := _body.global_position
	var moved := position - _last_position
	_last_position = position
	_turn_rate = rad_to_deg(angle_difference(_last_yaw, _body.rotation.y)) / delta
	_last_yaw = _body.rotation.y
	_stuck = _stuck + delta if _pushing and _flat(moved).length() / delta < STUCK_SPEED else 0.0
	_pushing = false
	var was := _grounded
	_grounded = _body.is_on_floor() or _climbed
	if not _grounded:
		_top_y = maxf(_top_y, position.y)
		if _top_y - position.y > _world.fall_height.y and _body.is_alive():
			_body.kill()  # 底の無い穴でも、残響が手に入る
		return
	if _body.is_on_floor():
		_floor_y = position.y
	var height := _top_y - position.y
	_top_y = position.y
	if was:
		_smooth(moved, delta)
	else:
		_offset = 0.0
		_body.get_anim().position.y = 0.0
		_land(height)


func _land(height: float) -> void:
	var limits := _world.fall_height
	if height < limits.x or not _body.is_alive():
		return
	var ratio := remap(height, limits.x, limits.y, _world.fall_damage.x, _world.fall_damage.y)
	var health := _body.get_node(^"Health") as Health
	health.damage(ceilf(health.get_maximum() * ratio))


## 坂では説明できない高さの変化（段）だけを、見た目で遅らせてならす。
func _smooth(moved: Vector3, delta: float) -> void:
	var slope := Vector2(moved.x, moved.z).length() * tan(_body.floor_max_angle) + 0.002
	_offset -= moved.y - clampf(moved.y, -slope, slope)
	_offset = clampf(_offset * exp(-delta / SMOOTH_TIME), -_world.step_height, _world.step_height)
	_body.get_anim().position.y = _offset


# --- 中身 ---

func _drive(wanted: Vector3, delta: float) -> void:
	_body.move_toward_velocity(wanted, _tuning.acceleration, _tuning.deceleration, delta)
	_finish(delta)


func _finish(delta: float) -> void:
	_climbed = false
	_body.apply_gravity(_world.gravity, _world.max_fall_speed, delta)
	if _grounded:
		_climb(delta)


func _update_path(point: Vector3, delta: float) -> void:
	_repath -= delta
	if _repath <= 0.0 or point.distance_to(_goal) > REPATH_MOVE:
		_repath = REPATH * randf_range(0.8, 1.2)
		_goal = point
		_path = NavigationServer3D.map_get_path(
				_body.get_world_3d().navigation_map, _body.global_position, point, true)
		_corner = mini(1, _path.size() - 1) if not _path.is_empty() else 0
		_barred = not _path.is_empty() and _flat(_path[-1] - point).length() > BARRED
	while _corner < _path.size() - 1 and _flat(_path[_corner] - _body.global_position).length() < CORNER:
		_corner += 1


## その向きの少し先に、降りられる高さの床があるか。空中と、止まっているときは true。
func _has_floor(direction: Vector3) -> bool:
	if not _grounded or direction.length_squared() < 0.0001:
		return true
	var at := _body.global_position + _flat(direction).normalized() * _tuning.ledge_distance
	return not _cast(at + Vector3.UP * (_world.step_height + 0.4), at + Vector3.DOWN * LEDGE_DROP).is_empty()


func _get_separation() -> Vector3:
	var director := _body.get_director()
	return director.get_separation(_body) if director != null else Vector3.ZERO


## 進む先に step_height 以下の段があれば、縁をまたげる高さまで体を上げる（PlayerMotor と同じ考え方）。
func _climb(delta: float) -> void:
	var motion := _flat(_body.velocity) * delta
	if motion.length_squared() < 0.000001:
		return
	var hit := _body.move_and_collide(motion, true, 0.001, false, 4)
	if hit == null:
		return
	for index: int in hit.get_collision_count():
		var normal := hit.get_normal(index)
		if normal.y >= _min_floor_y or normal.y < -0.1 or hit.get_collider(index) is ActorBase:
			continue
		var top := _find_step_top(hit.get_position(index) - _flat(normal).normalized() * PROBE_INSET)
		if top > _body.global_position.y and _try_lift(top - _body.global_position.y + SKIN, motion):
			return


## 上れる段の上面の高さ。無ければ -INF。
func _find_step_top(at: Vector3) -> float:
	var highest := _floor_y + _world.step_height + SKIN
	var hit := _cast(Vector3(at.x, highest, at.z), Vector3(at.x, _floor_y, at.z))
	if hit.is_empty() or (hit["normal"] as Vector3).y < _min_floor_y:
		return -INF
	return (hit["position"] as Vector3).y


func _try_lift(lift: float, motion: Vector3) -> bool:
	var from := _body.global_transform
	var raised := from.translated(Vector3.UP * lift)
	if _body.test_move(from, Vector3.UP * lift) or _body.test_move(raised, motion):
		return false
	var drop := KinematicCollision3D.new()
	var rise := lift
	if _body.test_move(raised.translated(motion), Vector3.DOWN * lift, drop):
		rise -= drop.get_travel().length()
	if rise > 0.0:
		_body.global_position.y += rise + 0.002
		_body.velocity.y = 0.0
		_climbed = true
	return true


func _cast(from: Vector3, to: Vector3) -> Dictionary:
	return _body.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, FLOOR_MASK))


func _flat(vector: Vector3) -> Vector3:
	return Vector3(vector.x, 0.0, vector.z)
