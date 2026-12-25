extends Node3D
## 高い所から見る、街の提灯や窓の火。体は遠くて見えないので、灯の点と、まわりを照らす光だけを置く。並びは消える順。

const GLOW := 0.75  ## 暈の濃さ
const FLICKER := 0.12

@export var places: PackedVector3Array = []
@export var color := BearerLamp.SKIN
@export var halo: float = 6.5  ## 暈の大きさ m
@export var core: float = 1.3  ## 灯の点の大きさ m
@export var energy: float = 5.0  ## まわりを照らす光。0 なら点だけ
@export var reach: float = 11.0

var _halos: Array[StandardMaterial3D] = []
var _cores: Array[StandardMaterial3D] = []
var _lights: Array[OmniLight3D] = []
var _levels := PackedFloat32Array()
var _goals := PackedFloat32Array()
var _steps := PackedFloat32Array()
var _time: float = 0.0


func _ready() -> void:
	for at: Vector3 in places:
		for size: float in [halo, core]:
			var glow := BearerLamp.make_halo(size, GLOW if size == halo else 1.0)
			glow.position = at
			add_child(glow)
			var look := glow.material_override as StandardMaterial3D
			look.albedo_color = Color(color, look.albedo_color.a)
			look.no_depth_test = true  # 通りに立つ灯も、屋根の向こうの明るみとして見せる
			(_halos if size == halo else _cores).append(look)
		var light := OmniLight3D.new()
		light.light_color = FireLight.FIRE
		light.omni_range = reach
		light.position = at
		add_child(light)
		_lights.append(light)
	_levels.resize(places.size())
	_goals.resize(places.size())
	_steps.resize(places.size())
	light_all()


func light_all() -> void:
	_levels.fill(1.0)
	_goals.fill(1.0)
	_steps.fill(1.0)


## index 番目（0 から）の火が、seconds 秒で消える。
func douse(index: float, seconds: float) -> void:
	_goals[int(index)] = 0.0
	_steps[int(index)] = 1.0 / maxf(seconds, 0.01)


func _process(delta: float) -> void:
	_time += delta
	for index: int in places.size():
		_levels[index] = move_toward(_levels[index], _goals[index], _steps[index] * delta)
		var level := _levels[index] * (1.0 - FLICKER * (0.5 + 0.5 * sin(_time * 7.3 + index * 2.1) * sin(_time * 4.1 + index)))
		_halos[index].albedo_color.a = GLOW * level
		_cores[index].albedo_color.a = level
		_lights[index].light_energy = energy * level
		_lights[index].visible = energy * level > 0.01
