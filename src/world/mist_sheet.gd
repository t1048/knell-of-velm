@tool
class_name MistSheet
extends MeshInstance3D
## 流れる霧の板 1 枚。区域の Lights の下に置く。立てた板は、海や谷など人の行けない所に。寝かせた板（flat）は、墓地や低い地面に。
## 板の大きさはノードの scale でなく size で決める。画質「低」では、寝かせた板と optional の板を出さない（LevelQuality）。

const LOOK := "res://src/world/shaders/mist.gdshader"
const CLOUDS := "res://assets/world/shared/kit_overlay.png"

@export var size := Vector2(60, 8)
@export var flat: bool = false
@export_range(0.0, 1.0) var strength: float = 0.5
@export var speed: float = 0.35  ## 流れる速さ m/秒
@export var grain: float = 26.0  ## 塊の大きさ m
@export var tint := Color(0.25, 0.337, 0.369)
@export var near := Vector2(1.5, 9.0)  ## カメラからこの距離で消え始め、元の濃さになる m
@export var soft: float = 1.6  ## 物と交わる所で薄れる長さ m
@export var moonlit: float = 0.35
@export var optional: bool = false  ## 画質「低」で消す


func _ready() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.orientation = PlaneMesh.FACE_Y if flat else PlaneMesh.FACE_Z
	mesh = quad
	scale = Vector3(size.x, 1.0, size.y) if flat else Vector3(size.x, size.y, 1.0)
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var look := ShaderMaterial.new()
	look.shader = load(LOOK)
	look.set_shader_parameter(&"clouds", load(CLOUDS))
	look.set_shader_parameter(&"color", tint)
	look.set_shader_parameter(&"strength", strength)
	look.set_shader_parameter(&"speed", speed)
	look.set_shader_parameter(&"grain", grain)
	look.set_shader_parameter(&"flat_sheet", 1.0 if flat else 0.0)
	look.set_shader_parameter(&"near_begin", near.x)
	look.set_shader_parameter(&"near_end", near.y)
	look.set_shader_parameter(&"soft", soft)
	look.set_shader_parameter(&"moonlit", moonlit)
	look.set_shader_parameter(&"seed", fposmod(position.x * 0.137 + position.z * 0.071, 1.0))
	material_override = look


func _validate_property(property: Dictionary) -> void:
	if property["name"] in ["mesh", "material_override"]:
		property["usage"] = PROPERTY_USAGE_NONE
