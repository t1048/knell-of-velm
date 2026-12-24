class_name BodyProbe
extends RefCounted
## 体が今の所から別の所へ歩けるかを、動かさずに調べる（致命の位置合わせ、物を使う位置への寄り）。

const FLOOR_MASK := 0b11  ## world と world_low
const ACTOR_MASK := 0b1100  ## player_body と enemy_body
const SAMPLE := 0.2  ## 通り道の床を調べる間隔 m
const SLIM := 0.04  ## 壁に触れて立っていてもよいように、体を細く見る m


## 体を motion だけ動かしたとき、壁に触れずに進める割合 0〜1。上れる段（step）より下と、ほかの体は見ない。
static func get_free_share(body: ActorBase, motion: Vector3, step: float) -> float:
	var node := body.get_node(^"Collision") as CollisionShape3D
	var capsule := node.shape as CapsuleShape3D
	if capsule == null:
		return 1.0
	var top := node.position.y + capsule.height * 0.5
	var slim := CapsuleShape3D.new()
	slim.radius = capsule.radius - SLIM
	slim.height = maxf(top - SLIM - step, slim.radius * 2.0)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = slim
	query.transform.origin = body.global_position + Vector3.UP * (top - SLIM - slim.height * 0.5)
	query.motion = motion
	query.collision_mask = body.collision_mask & ~ACTOR_MASK
	return body.get_world_3d().direct_space_state.cast_motion(query)[0]


## 今の足元から motion の先まで、step 以内の上り下りで床が続くときの、着く所。途切れていれば INF。
static func follow_floor(body: ActorBase, motion: Vector3, step: float) -> Vector3:
	var at := body.global_position
	var steps := maxi(ceili(motion.length() / SAMPLE), 1)
	for index: int in range(1, steps + 1):
		at = find_floor(body, body.global_position + motion * index / steps, at.y, step)
		if not at.is_finite():
			return Vector3.INF
	return at


## height から step 以内の高さの床。無ければ INF。
static func find_floor(body: ActorBase, at: Vector3, height: float, step: float) -> Vector3:
	var hit := cast(body, Vector3(at.x, height + step + 0.05, at.z), Vector3(at.x, height - step - 0.05, at.z), FLOOR_MASK)
	return hit["position"] if not hit.is_empty() else Vector3.INF


static func cast(body: ActorBase, from: Vector3, to: Vector3, mask: int) -> Dictionary:
	return body.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, mask))
