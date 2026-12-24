class_name CriticalStage
extends RefCounted
## 致命と背後攻撃で、2 体が立つ所と、そこへ寄せる動き（combat.md 7 章）。
## 向きは「攻撃側 → 相手」の線に合わせ、相手はその場で向き直る。間合いは攻撃側が動いて合わせ、下がれなければ相手が動く。
## 壁・段・穴で合わせられないときは find が null を返し、致命は出ない。

const FLOOR_MASK := 0b11  ## world と world_low
const WALL_MASK := 0b100000001  ## world と arena_wall
const ACTOR_MASK := 0b1100  ## player_body と enemy_body
const SHARES: Array[float] = [0.0, 0.5, 1.0]  ## 直す間合いのうち、相手が動く割合。前から順に試す
const STILL := 0.03  ## 直す距離がこれ以下なら、足元を調べない m
const LOW_SIGHT := 0.55  ## 2 体の間に腰までの壁が無いかを調べる高さ m
const SAMPLE := 0.2  ## 通り道の床を調べる間隔 m
const RIM := 0.25  ## 立つ所のまわりの、床が要る半径 m
const SLIM := 0.04  ## 壁に触れて立っていてもよいように、体を細く見る m

var kind: Defs.CriticalKind
var axis: Vector3  ## 攻撃側から相手への水平の向き。長さ 1

var _attacker: ActorBase
var _from: Dictionary[ActorBase, Vector3] = {}
var _spots: Dictionary[ActorBase, Vector3] = {}
var _tuning: PlayerTuning


## gap は 2 体の体の中心の間 m。合わせられなければ null。
static func find(attacker: ActorBase, victim: ActorBase, critical_kind: Defs.CriticalKind, gap: float) -> CriticalStage:
	var tuning := DataDB.get_player()
	var between := victim.global_position - attacker.global_position
	if absf(between.y) > tuning.critical_height or not _is_open(attacker, victim):
		return null
	between.y = 0.0
	var line := between.normalized() if between.length_squared() > 0.0001 else attacker.get_facing()
	var excess := between.length() - gap
	for share: float in SHARES:
		var near := _find_spot(attacker, line * excess * (1.0 - share), tuning)
		var far := _find_spot(victim, -line * excess * share, tuning)
		if near.is_finite() and far.is_finite() and absf(near.y - far.y) <= tuning.critical_height:
			var stage := CriticalStage.new()
			stage.kind = critical_kind
			stage.axis = line
			stage._attacker = attacker
			stage._tuning = tuning
			stage._from = {attacker: attacker.global_position, victim: victim.global_position}
			stage._spots = {attacker: near, victim: far}
			return stage
	return null


## time 秒の所へ向き直らせ、そこへ着く水平の速度を返す。物理の刻みごとに、動かす前に呼ぶ。
func guide(body: ActorBase, time: float, delta: float) -> Vector3:
	var left := _tuning.critical_align_time - time
	var facing := -axis if body != _attacker and kind == Defs.CriticalKind.FRONT else axis
	var turn := rad_to_deg(body.get_facing().angle_to(facing))
	body.turn_toward(facing, turn / maxf(left, delta), delta)
	var share := smoothstep(0.0, _tuning.critical_align_time, time + delta)
	var velocity := (_from[body].lerp(_spots[body], share) - body.global_position) / delta
	velocity.y = 0.0
	return velocity


## 2 体の間に、壁も腰までの壁も無いか。
static func _is_open(attacker: ActorBase, victim: ActorBase) -> bool:
	var low := Vector3.UP * LOW_SIGHT
	return _cast(attacker, attacker.get_lock_point(), victim.get_lock_point(), FLOOR_MASK | WALL_MASK).is_empty() \
			and _cast(attacker, attacker.global_position + low, victim.global_position + low,
			FLOOR_MASK | WALL_MASK).is_empty()


## 体を motion だけずらした所。途中と行き先の床が続いていて、壁に当たらないときだけ。だめなら INF。
static func _find_spot(body: ActorBase, motion: Vector3, tuning: PlayerTuning) -> Vector3:
	var at := body.global_position
	var length := motion.length()
	if length <= STILL:
		return at + motion
	if not _is_clear(body, motion, tuning.step_height):
		return Vector3.INF
	var steps := ceili(length / SAMPLE)
	for step: int in range(1, steps + 1):
		at = _find_floor(body, body.global_position + motion * step / steps, at.y, tuning.step_height)
		if not at.is_finite():
			return Vector3.INF
	for side: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
		if not _find_floor(body, at + side * RIM, at.y, tuning.step_height).is_finite():
			return Vector3.INF
	return at


## height から step 以内の高さの床。無ければ INF。
static func _find_floor(body: ActorBase, at: Vector3, height: float, step: float) -> Vector3:
	var hit := _cast(body, Vector3(at.x, height + step + 0.05, at.z), Vector3(at.x, height - step - 0.05, at.z), FLOOR_MASK)
	return hit["position"] if not hit.is_empty() else Vector3.INF


## 上れる段より上の体が、壁に触れずに動けるか。ほかの敵は押しのけるので見ない。
static func _is_clear(body: ActorBase, motion: Vector3, step: float) -> bool:
	var node := body.get_node(^"Collision") as CollisionShape3D
	var capsule := node.shape as CapsuleShape3D
	if capsule == null:
		return true
	var top := node.position.y + capsule.height * 0.5
	var slim := CapsuleShape3D.new()
	slim.radius = capsule.radius - SLIM
	slim.height = maxf(top - SLIM - step, slim.radius * 2.0)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = slim
	query.transform.origin = body.global_position + Vector3.UP * (top - SLIM - slim.height * 0.5)
	query.motion = motion
	query.collision_mask = body.collision_mask & ~ACTOR_MASK
	return body.get_world_3d().direct_space_state.cast_motion(query)[0] >= 1.0


static func _cast(body: ActorBase, from: Vector3, to: Vector3, mask: int) -> Dictionary:
	return body.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, mask))
