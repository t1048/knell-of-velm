class_name TollFloor
extends MeshInstance3D
## 沈王の輪の前触れ: 床の塩が、輪の出る所を中心に赤橙の縞になる（combat.md 14 章の沈王）。当たりは無い。
## 使い方: 木に足して位置を決めてから start。輪が出るまで set_fill、出たら sweep。やめる時は fade_out（自分で消える）。

const SHADER := "res://src/bosses/oldren/toll_floor.gdshader"
const LIFT := 0.035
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


## 輪は radius m まで。everywhere なら部屋の縁まで行き、radius は色が濃くなる広さ。limit は、置いた所から描く端 m。
func start(radius: float, limit: float, everywhere: bool, tint: Color) -> void:
	var half := limit if everywhere else radius + 0.3
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(1, 1)]:
		tool.set_uv(corner * half)
		tool.add_vertex(Vector3(corner.x * half, LIFT, corner.y * half))
	mesh = tool.commit()
	_material = ShaderMaterial.new()
	_material.shader = load(SHADER)
	_material.set_shader_parameter(&"radius", radius)
	_material.set_shader_parameter(&"limit", limit)
	_material.set_shader_parameter(&"everywhere", 1.0 if everywhere else 0.0)
	_material.set_shader_parameter(&"tint", tint)
	material_override = _material
	_process(0.0)
	set_process(true)


## 輪が出るまでの進み 0〜1。技の時計に合わせる（王が打たれて止まる間は、色も止まる）。
func set_fill(share: float) -> void:
	_material.set_shader_parameter(&"fill", clampf(share, 0.0, 1.0))


## 輪が中心から出た。通った所から色が冷めていく。
func sweep(speed: float) -> void:
	_speed = speed
	_swept = 0.0


## もう 1 本出る。中心から、また染まり直す。
func rewind() -> void:
	_speed = 0.0
	_swept = -1.0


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
