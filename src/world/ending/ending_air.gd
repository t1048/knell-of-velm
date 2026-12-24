class_name EndingAir
extends Node3D
## 結末の光と空 1 組。子に月や灯を置く。空気はカメラに付けるので、区域の空（LevelSky）とぶつからない。
## 値は画質「中」で書く。低・高への直しは LevelQuality の行に合わせる。

@export var environment: Environment


func _ready() -> void:
	var row := LevelQuality.get_row()
	environment = environment.duplicate() as Environment
	environment.glow_enabled = environment.glow_enabled and row["glow"]
	environment.ssao_enabled = row["ssao"]
	environment.ssao_radius = LevelQuality.SSAO_RADIUS
	environment.ssao_intensity = LevelQuality.SSAO_INTENSITY
	for node: Node in find_children("*", "DirectionalLight3D", true, false):
		var lamp := node as DirectionalLight3D
		lamp.directional_shadow_max_distance *= float(row["moon_reach"])


func fill(camera: Camera3D) -> void:
	camera.environment = environment
