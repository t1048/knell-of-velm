class_name SaltChips
extends MultiMeshInstance3D
## 飛び散る塩のかけら。粒の処理は使わず、時刻だけからシェーダーが動かす（描画 1 回、1 個 4 面）。
## 使い方: add で並べ、木に足して位置を決めてから play。終わると自分で消える。位置は、このノードから見た m。

const SHADER := "res://src/fx/salt_chips.gdshader"
const RAW := 0.72  ## 形の大きさ。四面体の角までの長さ

static var _form: ArrayMesh

var _rows: Array[Transform3D] = []
var _customs: Array[Color] = []
var _age: float = 0.0
var _end: float = 0.0
var _material: ShaderMaterial


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _ready() -> void:
	set_process(false)


## way は押し出される向き（水平）。birth は play から出るまでの秒。
func add(at: Vector3, way: Vector3, birth: float, life: float, size: float) -> void:
	way.y = 0.0
	var turn := Basis.looking_at(way.normalized()) if way.length_squared() > 0.0001 else Basis(Vector3.UP, randf() * TAU)
	_rows.append(Transform3D(turn, at))
	_customs.append(Color(birth, life, size, randf()))
	_end = maxf(_end, birth + life)


## lift は上への速さの最小と最大、push は押し出される速さ、scatter は横へ散る速さ（m/s）。drop は、このノードの原点から床までの深さ m。
func play(lift: Vector2, push: float, scatter: float, drop: float = 0.0) -> void:
	_material = ShaderMaterial.new()
	_material.shader = load(SHADER)
	_material.set_shader_parameter(&"lift", lift)
	_material.set_shader_parameter(&"push", push)
	_material.set_shader_parameter(&"scatter", scatter)
	_material.set_shader_parameter(&"ground", global_position.y + 0.02 - drop)
	material_override = _material
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = _get_form()
	multi.instance_count = _rows.size()
	var box := AABB()
	for index: int in _rows.size():
		multi.set_instance_transform(index, _rows[index])
		multi.set_instance_custom_data(index, _customs[index])
		box = box.expand(_rows[index].origin)
	multimesh = multi
	custom_aabb = box.grow(3.0 + drop)
	set_process(true)


func _process(delta: float) -> void:
	_age += delta
	_material.set_shader_parameter(&"age", _age)
	if _age > _end:
		queue_free()


static func _get_form() -> ArrayMesh:
	if _form == null:
		var corners: Array[Vector3] = [Vector3(1, 0.6, 1), Vector3(-1, -0.6, 1), Vector3(-1, 0.6, -1), Vector3(1, -0.6, -1)]
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		for skipped: int in 4:
			var face: Array[Vector3] = []
			for index: int in 4:
				if index != skipped:
					face.append(corners[index] * RAW * 0.5)
			var normal := (face[1] - face[0]).cross(face[2] - face[0]).normalized()
			for point: Vector3 in face:
				tool.set_normal(normal if normal.dot(corners[skipped]) < 0.0 else -normal)
				tool.add_vertex(point)
		_form = tool.commit()
	return _form
