class_name LevelSky
extends Node3D
## 空・霧・環境光・月を 1 組だけ持ち、区域が替わるときに前の値から滑らかに移す。LevelLoader が作る。
## 区域のシーンは、Lights の下に WorldEnvironment と DirectionalLight3D を普通に置く。読み込むときに、ここが引き取る。
## （2 つの区域が同時にある間に、空が 2 つ・月が 2 つにならないため）

## 混ぜながら移す値。ほかの値（空の絵・方式・入り切り）は一度に替わる。
const BLENDED: Array[StringName] = [
	&"background_energy_multiplier", &"ambient_light_color", &"ambient_light_energy", &"tonemap_exposure",
	&"fog_light_color", &"fog_light_energy", &"fog_density", &"fog_depth_begin", &"fog_depth_end", &"fog_depth_curve",
	&"fog_height", &"fog_height_density", &"fog_sky_affect", &"fog_sun_scatter", &"fog_aerial_perspective", &"glow_intensity",
]

## 空・水・霧のシェーダー。起動のときに本体のスレッドで読んでおく。区域と一緒に裏で初めて読むと、
## 終了時に「ObjectDB instance was leaked」が時々 1 個出る。
const SHADERS: Array[Shader] = [
	preload("res://src/world/shaders/sky.gdshader"), preload("res://src/world/shaders/sea.gdshader"),
	preload("res://src/world/shaders/shallow.gdshader"), preload("res://src/world/shaders/mist.gdshader"),
	preload("res://src/world/shaders/canal.gdshader"),
]


class Lamp:
	var light: DirectionalLight3D
	var color_from: Color
	var color_to: Color
	var energy_from: float
	var energy_to: float
	var reach: float  ## 区域のシーンに書いた、影を描く距離 m（画質「中」の値）


## 区域から外した空と月。
class Air:
	var lights: Array[DirectionalLight3D] = []
	var environment: Environment
	var far: Array[StringName] = []


var far := FarScenery.new()
var quality := LevelQuality.new(self)

var _world := WorldEnvironment.new()
var _from: Dictionary[StringName, Variant] = {}
var _to: Dictionary[StringName, Variant] = {}
var _lamps: Array[Lamp] = []
var _time: float = 0.0
var _seconds: float = 0.0


func _ready() -> void:
	name = "Sky"
	far.name = "Far"
	add_child(far)
	add_child(_world)
	add_child(quality)
	set_process(false)


## 区域を木に入れる前に呼ぶ。Lights から空と月を外して引き取り、seconds かけて移る。
func take_from(level: LevelRoot, seconds: float) -> void:
	use(collect(level), seconds)


## 区域を木に入れる前に呼ぶ。空と月を外すだけで、今の空はまだ替えない。後で use か discard に渡す。
func collect(level: LevelRoot) -> Air:
	var air := Air.new()
	air.far = level.far
	for node: Node in level.find_children("*", "DirectionalLight3D", true, false):
		node.owner = null
		node.get_parent().remove_child(node)
		air.lights.append(node as DirectionalLight3D)
	for node: Node in level.find_children("*", "WorldEnvironment", true, false):
		air.environment = (node as WorldEnvironment).environment
		node.get_parent().remove_child(node)
		node.free()
	quality.prepare(level)
	return air


## 外しておいた空と月へ、seconds かけて移る。
func use(air: Air, seconds: float) -> void:
	if air.environment != null:
		blend_to(air.environment, seconds)
	_swap_lights(air.lights, seconds)
	far.show_pieces(air.far)
	apply_quality(LevelQuality.get_row())


## 使わないことになった。
func discard(air: Air) -> void:
	for light: DirectionalLight3D in air.lights:
		light.free()
	air.lights.clear()


## 区域の中で空気を変えるとき（大鐘楼の屋内と外など）にも使える。
func blend_to(environment: Environment, seconds: float) -> void:
	var old := _world.environment
	var next := environment.duplicate() as Environment
	_from.clear()
	_to.clear()
	for key: StringName in BLENDED:
		_to[key] = environment.get(key)
		_from[key] = old.get(key) if old != null else _to[key]
	if old != null and old.fog_enabled != environment.fog_enabled:
		if environment.fog_enabled:
			_from[&"fog_density"] = 0.0
		else:
			_from[&"fog_density"] = 0.0
			_to[&"fog_density"] = 0.0
	if old != null and old.fog_mode != environment.fog_mode:
		_from[&"fog_density"] = _to[&"fog_density"]  # 同じ数でも濃さの意味が違う
	_world.environment = next
	_start(seconds)


## 画質の行（LevelQuality.ROWS）を、今の月と空気へ入れる。
func apply_quality(row: Dictionary) -> void:
	for lamp: Lamp in _lamps:
		lamp.light.directional_shadow_max_distance = lamp.reach * float(row["moon_reach"])
		lamp.light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if row["splits"] == 1 \
				else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	var air := _world.environment
	if air != null:
		air.glow_enabled = row["glow"]
		air.ssao_enabled = row["ssao"]
		air.ssao_radius = LevelQuality.SSAO_RADIUS
		air.ssao_intensity = LevelQuality.SSAO_INTENSITY


func _swap_lights(next: Array[DirectionalLight3D], seconds: float) -> void:
	var before: Array[DirectionalLight3D] = []
	for lamp: Lamp in _lamps:
		before.append(lamp.light)
	_lamps.clear()
	for index: int in next.size():
		var lamp := Lamp.new()
		lamp.light = next[index]
		lamp.color_to = lamp.light.light_color
		lamp.energy_to = lamp.light.light_energy
		lamp.reach = lamp.light.directional_shadow_max_distance
		lamp.color_from = before[index].light_color if index < before.size() else lamp.color_to
		lamp.energy_from = before[index].light_energy if index < before.size() else 0.0
		_lamps.append(lamp)
		add_child(lamp.light)
	for light: DirectionalLight3D in before:
		light.free()
	_start(seconds)


func _start(seconds: float) -> void:
	_time = 0.0
	_seconds = seconds
	_apply(0.0 if seconds > 0.0 else 1.0)
	set_process(seconds > 0.0)


func _process(delta: float) -> void:
	_time += delta
	var done := clampf(_time / _seconds, 0.0, 1.0)
	_apply(smoothstep(0.0, 1.0, done))
	if done >= 1.0:
		set_process(false)


func _apply(done: float) -> void:
	for key: StringName in _to:
		_world.environment.set(key, lerp(_from[key], _to[key], done))
	for lamp: Lamp in _lamps:
		lamp.light.light_color = lamp.color_from.lerp(lamp.color_to, done)
		lamp.light.light_energy = lerpf(lamp.energy_from, lamp.energy_to, done)
		lamp.light.visible = lamp.light.light_energy > 0.0
	if _world.environment != null:
		far.set_haze(_world.environment.fog_light_color)
