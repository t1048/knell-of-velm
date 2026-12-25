extends MeshInstance3D
## 止まった時計の文字盤（B-m の壁）。kit_marks.png の「時計」の絵を貼った板と、止まった針 2 本。+Z が表。

const CELL := Vector2(3, 1)  ## kit_marks.png の 4 × 4 の中の場所（tools/blender/world/marks.py の MARKS の 8 番目）
const INK := Color(0.62, 0.66, 0.64)
const IRON_KIT := "res://src/world/levels/b_town/b_town_kit.tres"  ## preload にしない（区域は裏で読む）
const IRON_LAYER := Vector2(7.0, 0.0)  ## kit.gdshader の層 7 = 鉄、貼り方 0 = UV
const IRON_COLOR := Color(0.85, 0.05, 0.05, 0.25)

@export var size: float = 2.2
@export var marks: Material
@export var time: Vector2 = Vector2(4, 44)  ## 止まった時刻（時、分）

var _iron: Material


func _ready() -> void:
	_iron = load(IRON_KIT) as Material
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_normal(Vector3.BACK)
	tool.set_tangent(Plane(1, 0, 0, 1))
	tool.set_color(INK)
	tool.set_uv2(Vector2.ZERO)  # 使わないが、ほかの印の板と頂点の形をそろえる。違うと、街へ初めて入る時に描き方を 1 つ作り、30〜130 ms 止まる
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
		tool.set_uv((CELL + corner) / 4.0)
		tool.add_vertex(Vector3((corner.x - 0.5) * size, (0.5 - corner.y) * size, 0.0))
	tool.set_material(marks)
	mesh = tool.commit()
	_add_hand(0.25, 0.07, (time.x + time.y / 60.0) / 12.0)
	_add_hand(0.38, 0.045, time.y / 60.0)


func _add_hand(length: float, width: float, turn: float) -> void:
	var h := length * size
	var box := _build_iron_box(Vector3(width, h, 0.03))
	var pivot := Node3D.new()
	pivot.position.z = 0.04
	pivot.rotation.z = -turn * TAU
	var hand := MeshInstance3D.new()
	hand.mesh = box
	hand.position.y = h * 0.42
	pivot.add_child(hand)
	add_child(pivot)


func _build_iron_box(dim: Vector3) -> ArrayMesh:
	var half := dim * 0.5
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_color(IRON_COLOR)
	tool.set_uv2(IRON_LAYER)
	# +Z, -Z, +X, -X, +Y, -Y の 6 面
	var faces: Array[Array] = [
		[Vector3.BACK, Vector3.RIGHT, Vector3.UP, Vector3(0, 0, half.z), half.x, half.y],
		[Vector3.FORWARD, Vector3.LEFT, Vector3.UP, Vector3(0, 0, -half.z), half.x, half.y],
		[Vector3.RIGHT, Vector3.FORWARD, Vector3.UP, Vector3(half.x, 0, 0), half.z, half.y],
		[Vector3.LEFT, Vector3.BACK, Vector3.UP, Vector3(-half.x, 0, 0), half.z, half.y],
		[Vector3.UP, Vector3.RIGHT, Vector3.FORWARD, Vector3(0, half.y, 0), half.x, half.z],
		[Vector3.DOWN, Vector3.RIGHT, Vector3.BACK, Vector3(0, -half.y, 0), half.x, half.z],
	]
	for face: Array in faces:
		var n: Vector3 = face[0]
		var u_ax: Vector3 = face[1]
		var v_ax: Vector3 = face[2]
		var center: Vector3 = face[3]
		var rx: float = face[4]
		var ry: float = face[5]
		var c0 := center - u_ax * rx - v_ax * ry
		var c1 := center + u_ax * rx - v_ax * ry
		var c2 := center + u_ax * rx + v_ax * ry
		var c3 := center - u_ax * rx + v_ax * ry
		var u_len := rx * 0.5
		var v_len := ry * 0.5
		tool.set_normal(n)
		for pt: Array in [
			[c0, Vector2(0.0, 0.0)], [c1, Vector2(u_len, 0.0)], [c2, Vector2(u_len, v_len)],
			[c0, Vector2(0.0, 0.0)], [c2, Vector2(u_len, v_len)], [c3, Vector2(0.0, v_len)],
		]:
			tool.set_uv(pt[1] as Vector2)
			tool.add_vertex(pt[0] as Vector3)
	tool.generate_tangents()
	tool.set_material(_iron)
	return tool.commit()
