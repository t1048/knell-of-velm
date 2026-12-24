class_name BrightnessSample
extends Control
## 明るさを合わせる見本（docs/design/ui.md 6.4）。左の鐘は暗い所の床、右の鐘は区域 C の「いちばん暗くてよい床」（L* 12。art.md 2 章）。
## 遊びと同じ仕組み（Environment の明るさ）を通すため、小さな 3D の絵として描く。色の数を画面の側で掛けると、実際とずれる。

const BACK := Color("0a1218")  ## 影の底
const CLEAR := Color("394043")
const FAINT := Color("1c2023")
const HIGH := 100.0  ## 絵の縦に入る大きさ。鐘の元の高さは 86

var _view := SubViewport.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.size = Vector2i(size)
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(_view)
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = BACK
	var world := WorldEnvironment.new()
	world.environment = air
	_view.add_child(world)
	Settings.follow_air(air)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = HIGH * 1.5
	camera.position.z = 10.0
	_view.add_child(camera)
	var apart := size.x / size.y * HIGH * 0.36
	_add_bell(-apart, CLEAR)
	_add_bell(apart, FAINT)
	var picture := TextureRect.new()
	picture.texture = _view.get_texture()
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(picture)


func _add_bell(x: float, color: Color) -> void:
	var points := PackedVector3Array()
	for index: int in Geometry2D.triangulate_polygon(HudBell.BELL):
		var point := HudBell.BELL[index] - UiShapes.BELL_SIZE * 0.5
		points.append(Vector3(point.x, -point.y, 0.0))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	paint.albedo_color = color
	mesh.surface_set_material(0, paint)
	var bell := MeshInstance3D.new()
	bell.mesh = mesh
	bell.position.x = x
	_view.add_child(bell)
