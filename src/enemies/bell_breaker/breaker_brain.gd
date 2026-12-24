class_name BreakerBrain
extends EnemyBrain
## 鐘割りの判断（combat.md 13 章）: 張り付いた相手には踏み鳴らし、槌を振れない狭い所では別の技を選ぶ。
## 間合いは data/moves/bell_breaker.json の range。どの間合いにも、届く技が 1 つはあるように決めてある。

const SLAM := &"atk_slam"
const SWEEP := &"atk_sweep"
const STOMP := &"atk_stomp"
const TOLL := &"atk_toll"
const HEADROOM := 4.3  ## 叩きつけの槌が通る高さ m
const AHEAD := 1.2  ## 天井は、体の上と、これだけ前で調べる m
const SIDE_ROOM := 2.2  ## 薙ぎの槌が、斜め前の左右へ届く長さ m
const SIDE_ANGLE := 60.0  ## その向き。正面からの片側の度
const SIDE_HEIGHT := 1.0
const CRAMPED := 0.001  ## 槌が壁か天井に当たる技の重みに掛ける。ほかに届く技が無いときだけ使う
const FLANKED := 0.7  ## 順番を取ってこれだけたっても相手が技の角度の外（横か背中）なら、出せる技に替える 秒
const WALL_MASK := 1


func try_attack() -> bool:
	if _plan != null and _unseen <= 0.0 and (not _has_room(_plan.id) or _is_flanked()):
		var other := choose_move(get_distance(), get_angle())
		if other != &"":
			_plan = DataDB.get_move(_enemy.actor_id, other)
	return super()


## 技は届くのに、相手が横か背中へ回り続けているか。
func _is_flanked() -> bool:
	return _plan_time > FLANKED and get_distance() <= _plan.range.y * REACH_SHARE and get_angle() > _plan.angle


func _get_weight(move: MoveData) -> float:
	var weight := super(move)
	if move.id == STOMP:
		var special := _enemy.get_enemy_data().special
		weight *= special[&"stomp_near"] if get_distance() <= special[&"stomp_hug"] else special[&"stomp_far"]
	return weight if _has_room(move.id) else weight * CRAMPED


## 槌を振る場所があるか。床に立てたままの技は、いつもできる。
func _has_room(id: StringName) -> bool:
	var base := _enemy.global_position
	var facing := _enemy.get_facing()
	match id:
		SLAM:
			return _is_clear(base + Vector3.UP, base + Vector3.UP * HEADROOM) \
					and _is_clear(base + facing * AHEAD + Vector3.UP, base + facing * AHEAD + Vector3.UP * HEADROOM)
		SWEEP:
			var from := base + Vector3.UP * SIDE_HEIGHT
			var turn := deg_to_rad(SIDE_ANGLE)
			return _is_clear(from, from + facing.rotated(Vector3.UP, turn) * SIDE_ROOM) \
					and _is_clear(from, from + facing.rotated(Vector3.UP, -turn) * SIDE_ROOM)
	return true


func _is_clear(from: Vector3, to: Vector3) -> bool:
	return _enemy.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, WALL_MASK)).is_empty()
