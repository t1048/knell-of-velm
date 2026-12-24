extends Node3D
## 大鐘楼から見下ろす岸（前室の窓と外壁の東の端から見える）。FarScenery の岸は街から見た向きなので、塔から見る向きをここに置く。
## 影も当たりも無い。灯は、岸の灯鐘を灯した後だけ見える。

const PART := "res://assets/world/common/far_town.glb"
const LOOK := "res://assets/world/shared/kit_far.tres"
const LAND := "far_town_b"
const LIGHT := "far_town_b_light"
const SHORE_BELL := &"bell_a1"

@export var haze := Color(0.2, 0.275, 0.31)  ## 外の霧の色


func _ready() -> void:
	var part := load(PART) as PackedScene
	var look := (load(LOOK) as ShaderMaterial).duplicate() as ShaderMaterial
	look.set_shader_parameter(&"haze", haze)
	look.set_shader_parameter(&"lit", Color(haze.r * 1.12, haze.g * 1.12, haze.b * 1.12))
	look.set_shader_parameter(&"shade", Color(haze.r * 0.36, haze.g * 0.38, haze.b * 0.42))
	var land := WorldPart.copy_mesh(self, part, LAND)
	land.material_override = look
	land.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var light := WorldPart.copy_mesh(self, part, LIGHT)
	light.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	light.visible = GameState.is_bell_lit(SHORE_BELL)
