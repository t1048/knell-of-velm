extends MeshInstance3D
## 結びの文の後ろの、広い水面 1 枚。深さは頂点の UV2.x（water.gdshaderinc の決まり）。

const REACH := 3500.0
const DEPTH := 6.0

@export var look: Material


func _ready() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		tool.set_normal(Vector3.UP)
		tool.set_uv2(Vector2(DEPTH, 0.0))
		tool.add_vertex(Vector3(corner.x, 0.0, corner.y) * REACH)
	mesh = tool.commit()
	material_override = look
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
