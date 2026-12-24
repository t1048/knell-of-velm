class_name SaltFloor
extends MeshInstance3D
## 塩の輪の前触れ: 輪の届く床の塩だけが、危険の赤橙に染まる（combat.md 14 章のイゼル）。当たりは無い。
## 端の線は始めから出て、中の色が中心から広がり、端へ着いた時が判定の始まり。柱と壁の陰は、輪と同じに染まらない。
## 使い方: 木に足して位置を決めてから start。予備動作の間は set_fill、輪が出たら sweep。やめる時は fade_out（自分で消える）。

const WAYS := 72  ## 陰を調べる向きの数。シェーダーの WAYS と同じ
const LIFT := 0.035
const EYE := 0.5  ## 陰を調べる高さ m。RingWave が壁とみなす高さと同じ
const SHOW := 0.12  ## 濃くなる 秒
const FADE := 0.22

var _material: ShaderMaterial
var _speed: float = 0.0  ## 通っていく輪の速さ。0 ならまだ出ていない
var _swept: float = -1.0
var _life: float = 0.0
var _fading: bool = false


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _ready() -> void:
	set_process(false)


## radius は輪の届く端 m。
func start(radius: float, tint: Color) -> void:
	var half := radius + 0.3
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(1, 1)]:
		tool.set_uv(corner * half)
		tool.add_vertex(Vector3(corner.x * half, LIFT, corner.y * half))
	mesh = tool.commit()
	_material = SaltLook.make_material(SaltLook.FLOOR)
	_material.set_shader_parameter(&"radius", radius)
	_material.set_shader_parameter(&"tint", tint)
	_material.set_shader_parameter(&"reach", _find_reach(half))
	material_override = _material
	_process(0.0)
	set_process(true)


## 予備動作の進み 0〜1。技の時計に合わせる（ボスが打たれて止まる間は、色も止まる）。
func set_fill(share: float) -> void:
	_material.set_shader_parameter(&"fill", clampf(share, 0.0, 1.0))


## 輪が中心から出た。通った所から色が冷めていく。
func sweep(speed: float) -> void:
	_speed = speed
	_swept = 0.0


func fade_out() -> void:
	_fading = true


func _process(delta: float) -> void:
	_life = maxf(_life - delta / FADE, 0.0) if _fading else minf(_life + delta / SHOW, 1.0)
	if _speed > 0.0:
		_swept += _speed * delta
	_material.set_shader_parameter(&"life", _life)
	_material.set_shader_parameter(&"swept", _swept)
	if _fading and _life <= 0.0:
		queue_free()


## 向きごとに、柱か壁までの m。並びはシェーダーの atan(z, x) と同じ。
func _find_reach(limit: float) -> PackedFloat32Array:
	var reaches := PackedFloat32Array()
	var from := global_position + Vector3.UP * EYE
	for index: int in WAYS:
		var angle := ((index + 0.5) / WAYS - 0.5) * TAU
		var wall := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(
				from, from + Vector3(cos(angle), 0.0, sin(angle)) * limit, Hitbox.WALL_MASK))
		reaches.append(from.distance_to(wall["position"]) + 0.1 if not wall.is_empty() else limit + 1.0)
	return reaches
