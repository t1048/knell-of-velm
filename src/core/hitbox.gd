class_name Hitbox
extends Node3D
## 武器や手足に置く攻撃の判定（architecture.md 4.2）。
## 物理フレームごとに、前フレームから今フレームまでの刃の軌道を刻んで調べる（速い振りの抜けを防ぐ）。
## 当たった相手の Hurtbox.take_hit を呼ぶのはここ。touched は、呼んだ後の知らせ。

signal touched(target: Hurtbox, position: Vector3)

const STEP_LENGTH := 0.15  ## 刃のどの点も、1 刻みでこれより長く動かない（m）
const MAX_STEPS := 64  ## 瞬間移動などで刻みが増えすぎるのを止める。9.6 m／フレームまでは上の約束を守る
const PLAYER_HURT_MASK := 1 << 4  ## 物理レイヤー 5
const ENEMY_HURT_MASK := 1 << 5  ## 物理レイヤー 6
const WALL_MASK := 1  ## 物理レイヤー 1（world）。手すり（world_low）越しには当たる

@export var actor: ActorBase
@export var bone_name: StringName  ## 追従する骨。空なら親に従う
@export var shape: Shape3D  ## 刃に沿ったカプセルなど
@export var local_offset: Transform3D  ## 骨（または自分）から見た形の位置
## 壁の確認の起点。true = 攻撃側の胸（近接）。false = 判定の形の中心（弾・火だまり・床を伝う波。床に埋めない）
@export var sees_from_body: bool = true
## 刃の手前の、効きの弱い所（槍の柄）。無ければ null。1 振りで同じ相手に当たるのは、shape と合わせて 1 回
var weak_shape: Shape3D
var weak_offset: Transform3D  ## 骨（または自分）から見た、その位置
@export var ignores_walls: bool = false  ## 壁の向こうにも当たる（大鐘の衝撃波など）

var _hit: HitData
var _weak_hit: HitData  ## 効きの弱い所で当たったときの雛形。null なら調べない
var _struck: Array[Hurtbox] = []
var _skeleton: Skeleton3D
var _bone: int = -1
var _reach: float = 0.0  ## 形の中心から最も遠い点まで
var _last: Transform3D
var _fresh: bool = false  ## begin の直後。始めの姿勢そのものも調べる


func _ready() -> void:
	# 体の状態とアニメーションが今フレームの姿勢を決めた後に調べる。
	process_physics_priority = 100
	set_physics_process(false)


## 判定の開始。当てた相手の記録を消す。hit は雛形で、相手ごとに写しを渡す。weak_hit は weak_shape で当たったとき。
func begin(hit: HitData, weak_hit: HitData = null) -> void:
	if hit == null or shape == null:
		push_error("Hitbox %s: hit か shape がない" % name)
		return
	_hit = hit
	_weak_hit = weak_hit if weak_shape != null else null
	_struck.clear()
	_find_bone()
	_reach = _measure_reach(shape)
	if _weak_hit != null:
		_reach = maxf(_reach, _get_weak_place().origin.length() + _measure_reach(weak_shape))
	_last = _blade_transform()
	_fresh = true
	set_physics_process(true)


func end() -> void:
	_hit = null
	_weak_hit = null
	set_physics_process(false)


func is_active() -> bool:
	return _hit != null


func _physics_process(_delta: float) -> void:
	var from := _last
	var to := _blade_transform()
	_last = to
	# どの点の動きも「中心の移動 + 回った角度 × 中心からの距離」以下。
	var angle := from.basis.get_rotation_quaternion().angle_to(to.basis.get_rotation_quaternion())
	var travel := from.origin.distance_to(to.origin) + angle * _reach
	var steps := clampi(ceili(travel / STEP_LENGTH), 1, MAX_STEPS)
	var first := 0 if _fresh else 1
	_fresh = false
	var current := _hit
	for i: int in range(first, steps + 1):
		_check_at(from.interpolate_with(to, float(i) / steps))
		# 受け流されて end、または次の begin が呼ばれたら、この振りはここまで。
		if _hit != current:
			return


## 同じ刻みで両方に触れた相手は、shape のほうで当たる。
func _check_at(blade: Transform3D) -> void:
	var current := _hit
	_check_shape(shape, blade, _hit)
	if _weak_hit != null and _hit == current:
		_check_shape(weak_shape, blade * _get_weak_place(), _weak_hit)


## shape から見た weak_shape の位置。
func _get_weak_place() -> Transform3D:
	return local_offset.affine_inverse() * weak_offset


func _check_shape(form: Shape3D, blade: Transform3D, source: HitData) -> void:
	var space := get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = form
	query.transform = blade
	query.collision_mask = get_target_mask(_attacker())
	query.collide_with_areas = true
	query.collide_with_bodies = false
	var found := space.intersect_shape(query)
	var current := _hit
	for entry: Dictionary in found:
		var target := entry["collider"] as Hurtbox
		if target == null or _struck.has(target) or target.receiver == _attacker():
			continue
		var others: Array[RID] = []
		for other: Dictionary in found:
			if other["rid"] != entry["rid"]:
				others.append(other["rid"])
		query.exclude = others
		var point := _contact_point(space.collide_shape(query, 4), blade.origin)
		if _is_behind_wall(target, point, blade.origin):
			continue  # 記録しない。同じ振りの後の刻みで壁から出れば当たる
		_struck.append(target)
		target.take_hit(_make_hit(source, target, point))
		touched.emit(target, point)
		if _hit != current:
			return


## 当たった点と相手の体の中心の、どちらへも壁に遮られるか。
func _is_behind_wall(target: Hurtbox, point: Vector3, center: Vector3) -> bool:
	if ignores_walls:
		return false
	var attacker := _attacker()
	var from := attacker.get_lock_point() if sees_from_body and attacker != null else center
	var space := get_world_3d().direct_space_state
	if not is_blocked(space, from, point, target):
		return false
	var body := target.receiver as ActorBase
	return is_blocked(space, from, body.get_lock_point() if body != null else target.global_position, target)


## from から to までの間に、target 自身でない壁があるか。輪（RingWave）も使う。
static func is_blocked(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3, target: Hurtbox) -> bool:
	var seen := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, WALL_MASK))
	if seen.is_empty():
		return false
	# 壊れる壁は、それ自身が壁でもある。
	var wall := seen["collider"] as Node
	return wall != target.receiver and not wall.is_ancestor_of(target)


func _make_hit(source: HitData, target: Hurtbox, point: Vector3) -> HitData:
	var hit := source.copy()
	var attacker := _attacker()
	hit.attacker = attacker
	hit.position = point
	if attacker != null:
		var receiver := target.receiver as Node3D
		var to := receiver if receiver != null else target as Node3D
		var direction := to.global_position - attacker.global_position
		direction.y = 0.0
		hit.direction = direction.normalized() if direction.length_squared() > 0.0001 \
				else attacker.get_facing()
	return hit


func _attacker() -> ActorBase:
	return actor if actor != null else _hit.attacker


## attacker の攻撃が調べる層。いなければ、どちらの側にも当たる。
static func get_target_mask(attacker: ActorBase) -> int:
	if attacker == null or attacker.faction == Defs.Faction.NEUTRAL:
		return PLAYER_HURT_MASK | ENEMY_HURT_MASK
	return ENEMY_HURT_MASK if attacker.faction == Defs.Faction.PLAYER else PLAYER_HURT_MASK


## 触れた点の平均。取れなければ刃の中心。
func _contact_point(points: Array[Vector3], fallback: Vector3) -> Vector3:
	if points.is_empty():
		return fallback
	var sum := Vector3.ZERO
	for point: Vector3 in points:
		sum += point
	return sum / points.size()


func _blade_transform() -> Transform3D:
	var base := global_transform
	if is_instance_valid(_skeleton) and _bone >= 0:
		base = _skeleton.global_transform * _skeleton.get_bone_global_pose(_bone)
	return (base * local_offset).orthonormalized()


func _find_bone() -> void:
	_skeleton = null
	_bone = -1
	if bone_name.is_empty():
		return
	var anim := actor.get_anim() if actor != null else null
	_skeleton = anim.get_skeleton() if anim != null else null
	if _skeleton != null:
		_bone = _skeleton.find_bone(bone_name)
	if _bone < 0:
		push_error("Hitbox %s: 骨 %s がない。親に従う" % [name, bone_name])


## 形を囲む箱の、いちばん遠い角まで。get_debug_mesh は描画のメッシュを作るので 1 回に 15〜26 ms 掛かる。使わない。
func _measure_reach(form: Shape3D) -> float:
	if form is CapsuleShape3D:
		var capsule := form as CapsuleShape3D
		return Vector3(capsule.radius, capsule.height * 0.5, capsule.radius).length()
	if form is CylinderShape3D:
		var cylinder := form as CylinderShape3D
		return Vector3(cylinder.radius, cylinder.height * 0.5, cylinder.radius).length()
	if form is SphereShape3D:
		return (form as SphereShape3D).radius * sqrt(3.0)
	if form is BoxShape3D:
		return (form as BoxShape3D).size.length() * 0.5
	var box := form.get_debug_mesh().get_aabb()
	var farthest := 0.0
	for i: int in 8:
		farthest = maxf(farthest, box.get_endpoint(i).length())
	return farthest
