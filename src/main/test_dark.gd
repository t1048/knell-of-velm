extends Area3D
## 検証用の部屋の、暗い広間。主人公が入ると、空気を塩の墓所の暗さ（art.md 4 章の区域 C）に変え、出ると戻す。

const SECONDS := 1.0

var _dark: float = 0.0
var _wanted: float = 0.0
var _outside: Environment
var _plain: Dictionary[DirectionalLight3D, float] = {}


func _ready() -> void:
	process_priority = 10  # LevelSky が光を決めた後
	body_entered.connect(_change.bind(1.0))
	body_exited.connect(_change.bind(0.0))
	set_process(false)


func _change(_body: Node3D, wanted: float) -> void:
	var loader := Game.get_loader()
	if loader == null or wanted == _wanted:
		return
	var sky := get_tree().root.find_child("Sky", true, false) as LevelSky
	if sky == null:
		return
	if _outside == null:
		_outside = get_world_3d().environment.duplicate()
		for node: Node in sky.get_children():
			if node is DirectionalLight3D:
				_plain[node as DirectionalLight3D] = (node as DirectionalLight3D).light_energy
	_wanted = wanted
	sky.blend_to(_make_crypt() if wanted > 0.0 else _outside, SECONDS)
	set_process(true)


func _process(delta: float) -> void:
	_dark = move_toward(_dark, _wanted, delta / SECONDS)
	for light: DirectionalLight3D in _plain:
		light.light_energy = _plain[light] * (1.0 - _dark)
		light.visible = _dark < 1.0
	if _dark == 0.0 and _wanted == 0.0:
		set_process(false)


func _make_crypt() -> Environment:
	var air := _outside.duplicate() as Environment
	air.background_color = Color("#0A1014")
	air.ambient_light_color = Color("#86969B")
	air.ambient_light_energy = 0.30
	air.tonemap_exposure = 1.25
	air.fog_mode = Environment.FOG_MODE_DEPTH
	air.fog_light_color = Color("#0D151A")
	air.fog_density = 1.0
	air.fog_depth_begin = 8.0
	air.fog_depth_end = 40.0
	air.fog_depth_curve = 1.0
	air.glow_enabled = true
	air.glow_intensity = 0.35
	air.glow_hdr_threshold = 1.0
	return air
