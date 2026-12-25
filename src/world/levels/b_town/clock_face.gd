extends MeshInstance3D
## 止まった時計の文字盤（B-m の壁）。kit_marks.png の「時計」の絵を貼った板と、止まった針 2 本。+Z が表。

const CELL := Vector2(3, 1)  ## kit_marks.png の 4 × 4 の中の場所（tools/blender/world/marks.py の MARKS の 8 番目）
const INK := Color(0.62, 0.66, 0.64)
const HAND := Color(0.045, 0.04, 0.03)

@export var size: float = 2.2
@export var marks: Material
@export var time: Vector2 = Vector2(4, 44)  ## 止まった時刻（時、分）


func _ready() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_normal(Vector3.BACK)
	tool.set_tangent(Plane(1, 0, 0, 1))
	tool.set_color(INK)
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
		tool.set_uv((CELL + corner) / 4.0)
		tool.add_vertex(Vector3((corner.x - 0.5) * size, (0.5 - corner.y) * size, 0.0))
	tool.set_material(marks)
	mesh = tool.commit()
	_add_hand(0.25, 0.07, (time.x + time.y / 60.0) / 12.0)
	_add_hand(0.38, 0.045, time.y / 60.0)


func _add_hand(length: float, width: float, turn: float) -> void:
	var box := BoxMesh.new()
	box.size = Vector3(width, length * size, 0.03)
	var iron := StandardMaterial3D.new()
	iron.albedo_color = HAND
	iron.roughness = 0.6
	box.material = iron
	Fx.keep_look("clock", iron)
	var pivot := Node3D.new()
	pivot.position.z = 0.04
	pivot.rotation.z = -turn * TAU
	var hand := MeshInstance3D.new()
	hand.mesh = box
	hand.position.y = length * size * 0.42
	pivot.add_child(hand)
	add_child(pivot)
