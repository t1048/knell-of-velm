class_name LevelQuality
extends Node
## 画質 低・中・高（設定 video/quality）を、描画の値へ移す。LevelSky の子として 1 つだけあり、全区域に効く。
## 描画の細かさ（video/render_scale）・垂直同期・明るさは Settings の側が受け持つ。
## 区域のシーンには「中」の値を書く。ここは、それに掛ける割合と、入り切りを決める。

const KEY := &"video/quality"
const MEDIUM := "medium"
const KEEP := &"lamp_shadow"  ## 区域のシーンに書いてあった、灯の影の入り切り
## moon_map 月の影の地図 px、moon_reach 影を描く距離に掛ける割合（1 より短くすると、大鐘の間の奥の壁に月の光が抜ける）、splits 月の影の分け方、filter 影の縁のなめらかさ、
## lamp_map 灯の影の地図 px、lamps 灯の影、lod 形を粗くする強さ（画素。大きいほど早く粗い）、mist 地面の霧の層、ssao くぼみの陰
const ROWS: Dictionary[String, Dictionary] = {
	"low": {"moon_map": 1024, "moon_reach": 1.0, "splits": 1, "filter": RenderingServer.SHADOW_QUALITY_HARD,
		"lamp_map": 1024, "lamps": false, "lod": 4.0, "glow": false, "mist": false, "ssao": false},
	"medium": {"moon_map": 2048, "moon_reach": 1.0, "splits": 1, "filter": RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		"lamp_map": 2048, "lamps": true, "lod": 2.0, "glow": true, "mist": true, "ssao": false},
	"high": {"moon_map": 4096, "moon_reach": 1.6, "splits": 2, "filter": RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM,
		"lamp_map": 2048, "lamps": true, "lod": 1.0, "glow": true, "mist": true, "ssao": true},
}
const SSAO_RADIUS := 1.2
const SSAO_INTENSITY := 1.6

var _sky: LevelSky


func _init(sky: LevelSky) -> void:
	name = "Quality"
	_sky = sky


func _ready() -> void:
	Settings.changed.connect(func(key: StringName) -> void:
		if key == KEY:
			apply())
	apply()


static func get_row() -> Dictionary:
	return ROWS.get(str(Settings.get_value(KEY)), ROWS[MEDIUM])


## 設定が変わったときと、区域が替わったとき（LevelSky.take_from）。
func apply() -> void:
	if not is_inside_tree():
		return
	var row := get_row()
	var view := get_viewport()
	view.mesh_lod_threshold = row["lod"]
	view.positional_shadow_atlas_size = row["lamp_map"]
	RenderingServer.directional_shadow_atlas_set_size(row["moon_map"], true)
	RenderingServer.directional_soft_shadow_filter_set_quality(row["filter"])
	RenderingServer.positional_soft_shadow_filter_set_quality(row["filter"])
	_sky.apply_quality(row)
	var loader := Game.get_loader()
	if loader != null and loader.get_current() != null:
		prepare(loader.get_current())


## 区域を木に入れる前に呼ぶ。灯の影と霧の層を合わせる。
func prepare(level: Node) -> void:
	var row := get_row()
	for node: Node in level.find_children("*", "OmniLight3D", true, false):
		var lamp := node as OmniLight3D
		if not lamp.has_meta(KEEP):
			lamp.set_meta(KEEP, lamp.shadow_enabled)
		lamp.shadow_enabled = lamp.get_meta(KEEP) and row["lamps"]
	for node: Node in level.find_children("*", "MistSheet", true, false):
		(node as MistSheet).visible = row["mist"] or not (node as MistSheet).optional
