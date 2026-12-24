extends MeshInstance3D
## 眠る人に掛けた網。体の丸み（BODIES）と砂に沿わせた 1 枚の布に、網の目を描く（ending_net.gdshader）。原点は砂の上。

const CELL := 0.07
const LIFT := 0.035  ## 体から浮かせる m
const SAND := 0.03

@export var size := Vector2(2.0, 1.7)
@export var bodies: Array[Vector4] = []  ## 丸み。x・z の中心、半径、高さ m（x, z, 半径, 高さ）
@export var look: Material


func _ready() -> void:
	var across := int(size.x / CELL)
	var down := int(size.y / CELL)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for row: int in down + 1:
		for column: int in across + 1:
			var at := Vector2(float(column) / across - 0.5, float(row) / down - 0.5) * size
			# 縁を波打たせる
			var ripple := 0.06 * sin(at.y * 9.0) * absf(at.x) / size.x + 0.05 * sin(at.x * 8.0 + 1.0) * absf(at.y) / size.y
			tool.set_uv(at)
			tool.add_vertex(Vector3(at.x + ripple, _get_height(at), at.y + ripple))
	for row: int in down:
		for column: int in across:
			var first := row * (across + 1) + column
			for step: int in [0, 1, across + 1, 1, across + 2, across + 1]:
				tool.add_index(first + step)
	tool.generate_normals()
	mesh = tool.commit()
	material_override = look


func _get_height(at: Vector2) -> float:
	var high := SAND + 0.012 * sin(at.x * 11.0) * sin(at.y * 13.0)
	for body: Vector4 in bodies:
		var away := at.distance_to(Vector2(body.x, body.y)) / body.z
		high = maxf(high, body.w * sqrt(maxf(1.0 - away * away * 0.8, 0.0)) * smoothstep(1.25, 0.8, away) + LIFT)
	return high
