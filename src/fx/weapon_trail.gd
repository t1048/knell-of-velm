class_name WeaponTrail
extends MeshInstance3D
## 武器の振りの薄い軌跡。Hitbox の子に置く（Fx.add_trails）。判定の間だけ刃の通った所を覚え、すぐ薄れる。
## 命中の停止の間は、軌跡も止まって残る。

const MATERIAL_PATH := "res://assets/fx/trail.tres"
const SECONDS := 0.13  ## 1 点が消えるまで
const STEPS := 4  ## 物理の 1 刻みの間を分ける数。速い振りでも角ばらない
const ROOT := 0.35  ## 刃の根もとから、これより先だけに出す（刃の長さの割合）

var _hitbox: Hitbox
var _roots := PackedVector3Array()
var _tips := PackedVector3Array()
var _ages := PackedFloat32Array()
var _last: Transform3D
var _swinging: bool = false
var _swing: Vector3  ## 刃先の、最後の 1 刻みの動き
var _strip := ImmediateMesh.new()


## 無ければ null。
static func find_on(hitbox: Hitbox) -> WeaponTrail:
	for child: Node in hitbox.get_children():
		if child is WeaponTrail:
			return child
	return null


## 今振っている刃先の向き（長さ 1）。振っていなければ ZERO。
static func get_swing(actor: ActorBase) -> Vector3:
	var hitboxes := actor.get_node_or_null(^"Hitboxes")
	if hitboxes != null:
		for node: Node in hitboxes.get_children():
			var trail := find_on(node as Hitbox) if node is Hitbox else null
			if trail != null and trail._swinging:
				return trail._swing.normalized()
	return Vector3.ZERO


func _ready() -> void:
	_hitbox = get_parent() as Hitbox
	process_physics_priority = 110  # Hitbox（100）が調べた後
	top_level = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	global_transform = Transform3D.IDENTITY
	material_override = load(MATERIAL_PATH) as Material
	mesh = _strip


func _physics_process(_delta: float) -> void:
	var length := _get_length(_hitbox.shape)
	if not _hitbox.is_active() or length <= 0.0:
		_swinging = false
		return
	var now := _blade_transform()
	if _swinging and _is_frozen() and now.is_equal_approx(_last):
		return  # 命中した刻みの動きは入れ、その後の止まっている間だけ飛ばす
	if not _swinging:
		_swinging = true
		_clear()
		_swing = Vector3.ZERO
		_add_point(now, length, 0.0)
	else:
		_swing = now * _tip(length) - _last * _tip(length)
		for step: int in range(1, STEPS + 1):
			var share := float(step) / STEPS
			_add_point(_last.interpolate_with(now, share), length,
					(1.0 - share) * get_physics_process_delta_time())
	_last = now


func _process(delta: float) -> void:
	if _ages.is_empty():
		return
	if not _is_frozen():
		for index: int in _ages.size():
			_ages[index] += delta
	while not _ages.is_empty() and _ages[0] >= SECONDS:
		_ages.remove_at(0)
		_roots.remove_at(0)
		_tips.remove_at(0)
	_strip.clear_surfaces()
	if _ages.size() < 2:
		return
	_strip.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for index: int in _ages.size():
		var old := clampf(_ages[index] / SECONDS, 0.0, 1.0)
		_strip.surface_set_uv(Vector2(old, 0.0))
		_strip.surface_add_vertex(_roots[index])
		_strip.surface_set_uv(Vector2(old, 1.0))
		_strip.surface_add_vertex(_tips[index])
	_strip.surface_end()


func _add_point(blade: Transform3D, length: float, age: float) -> void:
	_roots.append(blade * Vector3(0.0, (ROOT - 0.5) * length, 0.0))
	_tips.append(blade * _tip(length))
	_ages.append(age)


## 刃の長さ。+Y に沿った棒と、主人公の幅のある刃だけに出す。盾や体の当たりには出さない。
func _get_length(form: Shape3D) -> float:
	if form is CapsuleShape3D:
		return (form as CapsuleShape3D).height
	if form is BoxShape3D and _hitbox.actor is Player:
		return (form as BoxShape3D).size.y
	return 0.0


func _tip(length: float) -> Vector3:
	return Vector3(0.0, length * 0.5, 0.0)


func _clear() -> void:
	_roots.clear()
	_tips.clear()
	_ages.clear()


func _is_frozen() -> bool:
	return _hitbox.actor != null and _hitbox.actor.is_frozen()


## Hitbox が調べる刃と同じ場所（骨があれば骨に、無ければ親に従う）。
func _blade_transform() -> Transform3D:
	var base := _hitbox.global_transform
	var anim := _hitbox.actor.get_anim() if _hitbox.actor != null else null
	var skeleton := anim.get_skeleton() if anim != null else null
	if skeleton != null and not _hitbox.bone_name.is_empty():
		var bone := skeleton.find_bone(_hitbox.bone_name)
		if bone >= 0:
			base = skeleton.global_transform * skeleton.get_bone_global_pose(bone)
	return (base * _hitbox.local_offset).orthonormalized()
