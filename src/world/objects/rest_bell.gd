class_name RestBell
extends Interactable
## 灯鐘（architecture.md 5.9）。眠り（塩が窓と口を塞ぐ）→ 初めて打つと灯る → 打つたびに休む。
## ここは見た目・音・合図だけ。回復・敵の復活・保存・立ち上がりは Game.rest_at が進める。
## 綱は、打つ間は props の表のとおり、手が離れた後は自分の重さで揺れる。軸は tools/blender/world/README.md 7 章。

const GROUP := &"rest_bell"
const WARM := Color("#FFB765")
const SPAWN := Vector3(0.0, 0.0, 2.2)  ## 復帰と移動で立つ所。鐘を向く
const RELEASE := 1.8  ## strike_bell の長さ。ここから綱は手を離れている 秒
const KICK_WAIT := 0.08  ## 鳴ってから鐘が振れ始めるまで。柄頭がまだ綱に付いている 秒
const SWING := 13.0  ## 鐘の振れ幅 度。14 度まで
const CLAPPER_LIMIT := 10.0
const LAMP_ENERGY := 2.4
const LAMP_RANGE := Vector2(3.0, 14.0)  ## 灯り始めと、灯り切ったときの距離 m
const GLOW_ENERGY := 1.6
const HALO_ENERGY := 0.9
const GREET := Vector2(5.0, -8.0)  ## 渡って着いたときの、鐘の振れ 度と、音の大きさ dB
const BREATH := Vector2(2.4, 0.08)  ## 光の息。周期 秒、弱くなる割合（kit_glow と同じ）

@export var bell_id: StringName  ## data/regions.json の bells の ID

var _bell_swing: Pendulum
var _rope_swing: Pendulum
var _clapper_swing: Pendulum
var _light: BellLight
var _held: bool = false  ## 綱が手に動かされている
var _kick_left: float = INF
var _clock: float = 0.0
var _view: RestView
var _glow_look: ShaderMaterial
var _halo_look: ShaderMaterial

@onready var _track := PropTrack.find(&"strike_bell", &"rest_bell_rope_degrees")
@onready var _bell := $Look/rest_bell_bell as MeshInstance3D
@onready var _rope := $Look/rest_bell_bell/rest_bell_rope as MeshInstance3D
@onready var _clapper := $Look/rest_bell_bell/rest_bell_clapper as MeshInstance3D
@onready var _glow := $Look/rest_bell_bell/rest_bell_glow as MeshInstance3D
@onready var _halo := $Look/rest_bell_halo as MeshInstance3D
@onready var _crust := $Look/rest_bell_crust as MeshInstance3D
@onready var _lamp := $Lamp as OmniLight3D
@onready var _wave := $Wave as BellWave


func _ready() -> void:
	add_to_group(GROUP)
	_bell_swing = Pendulum.new(2.4, 0.36)
	_rope_swing = Pendulum.new(2.0, 0.9)
	_clapper_swing = Pendulum.new(1.1, 0.8)
	if ProgressData.find_region(bell_id) == &"":
		push_error("RestBell %s: data/regions.json に無い灯鐘: %s" % [name, bell_id])
	for part: MeshInstance3D in [_bell, _rope, _clapper, _glow]:
		part.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_glow_look = _own_material(_glow)
	_halo_look = _own_material(_halo)
	var lit := GameState.is_bell_lit(bell_id)
	_light = BellLight.new(lit)
	_show_lit(lit)
	_show_light()
	set_physics_process(false)
	Events.region_entered.connect(func(_region: StringName) -> void: _hum())


## 復帰と移動で立つ所。
func get_spawn() -> Transform3D:
	return global_transform.orthonormalized() * Transform3D(Basis.IDENTITY, SPAWN)


## level の中の灯鐘。無ければ null。
static func find(level: LevelRoot, id: StringName) -> RestBell:
	if level == null:
		return null
	for node: Node in level.get_tree().get_nodes_in_group(GROUP):
		if level.is_ancestor_of(node) and (node as RestBell).bell_id == id:
			return node as RestBell
	return null


## 休んでいる間のカメラの位置。灯鐘と主人公を斜めから、画面の右寄りに映す。
func get_view() -> RestView:
	if _view == null:
		_view = RestView.new()
		add_child(_view)
	_view.aim()
	return _view


## 渡って着いた。綱に触れなくても、小さく鳴って光の輪が広がる。
func greet() -> void:
	_bell_swing.kick(GREET.x)
	_light.strike(0.5)
	_wave.play(WARM, 7.0, 1.6, 0.2)
	Fx.feel.play_refill()
	AudioManager.play_sfx_at(&"rest_bell", _bell.global_position, GREET.y)
	set_physics_process(true)


# --- 使われている間 ---

## 手前から寄ると、カメラが鐘の裏に残る。背後へ戻して、鐘と体の両方を見せる。
func begin_use(_player: Player) -> void:
	Game.get_camera().recenter()
	_held = true
	set_physics_process(true)


func advance_use(time: float) -> void:
	_held = time < RELEASE
	if _held:
		_rope_swing.carry(_track.sample(time), get_physics_process_delta_time())
		_pose()


## 打つ前にやめたら、綱は自分の重さで戻る。
func end_use(_used: bool) -> void:
	_held = false


func interact(player: Player) -> void:
	super(player)
	var first := not GameState.is_bell_lit(bell_id)
	_kick_left = KICK_WAIT
	_light.strike(1.4 if first else 0.5)
	AudioManager.play_sfx_at(&"rest_bell_first" if first else &"rest_bell", _bell.global_position)
	_feel()
	if first:
		_kindle()
	else:
		_wave.play(WARM, 7.0, 1.3, 0.16)
	Game.rest_at(bell_id)


# --- 中身 ---

## 塩が割れ落ち、光が床と壁を伝って広がる。
func _kindle() -> void:
	_show_lit(true)
	for height: float in [1.35, 2.0]:
		Fx.spawn_sized(&"salt_burst", global_position + Vector3.UP * height, global_basis.z + Vector3.UP * 0.4, 2.2)
		Fx.spawn_sized(&"salt_fall", global_position + Vector3.UP * height, Vector3.UP, 1.8)
	_wave.play(WARM, 16.0, 2.4, 0.36)
	Game.get_ui().show_banner(&"bell", DataDB.get_text(&"banner_bell_lit"))
	_hum()


func _show_lit(lit: bool) -> void:
	_crust.visible = not lit
	_glow.visible = lit
	_halo.visible = lit
	_lamp.visible = lit
	prompt_key = &"prompt_rest" if lit else &"prompt_rest_first"
	set_process(lit)


## 灯鐘のそばの、火の息。区域の入れ替えで止まるので、入るたびに頼み直す（重ねて頼んでも 1 つ）。
func _hum() -> void:
	if _lamp.visible:
		AudioManager.start_loop(&"rest_hum", self)


func _feel() -> void:
	var feel := DataDB.get_feel(&"rest_bell")
	Game.get_camera().shake(feel.shake.x, feel.shake.y)
	InputDevice.vibrate(feel.rumble.x, feel.rumble.y, feel.rumble_time)


func _physics_process(delta: float) -> void:
	if _kick_left < INF:
		_kick_left -= delta
		if _kick_left <= 0.0:
			_kick_left = INF
			_bell_swing.kick(SWING)
	_bell_swing.swing_free(delta)
	# 舌は、鐘が傾いた分だけ遅れて下を向く。
	_clapper_swing.swing_free(delta, -_bell_swing.angle * 0.6)
	if not _held:
		_rope_swing.swing_free(delta)
	_pose()
	if not _held and _kick_left == INF and _bell_swing.speed == 0.0 and _rope_swing.speed == 0.0:
		set_physics_process(false)


## 綱は鐘の子なので、鐘が傾いた分を戻して、真下へ垂らす。
func _pose() -> void:
	_bell.rotation_degrees.x = _bell_swing.angle
	_rope.rotation_degrees.x = _rope_swing.angle - _bell_swing.angle
	_clapper.rotation_degrees.x = clampf(_clapper_swing.angle, -CLAPPER_LIMIT, CLAPPER_LIMIT)


func _process(delta: float) -> void:
	_clock = fmod(_clock + delta, BREATH.x)
	_light.advance(delta)
	_show_light()


func _show_light() -> void:
	var level := _light.get_level()
	var breath := 1.0 - BREATH.y * (0.5 + 0.5 * sin(TAU * _clock / BREATH.x))
	_lamp.light_energy = LAMP_ENERGY * level * breath
	_lamp.omni_range = lerpf(LAMP_RANGE.x, LAMP_RANGE.y, smoothstep(0.0, 1.0, _light.on))
	_glow_look.set_shader_parameter(&"energy", GLOW_ENERGY * level)
	_halo_look.set_shader_parameter(&"energy", HALO_ENERGY * level)


## 材質は部品どうしで共有しているので、写しを持つ。
func _own_material(mesh: MeshInstance3D) -> ShaderMaterial:
	var look := mesh.mesh.surface_get_material(0).duplicate() as ShaderMaterial
	mesh.set_surface_override_material(0, look)
	return look
