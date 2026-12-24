class_name TollBell
extends Interactable
## 打ち直す三つの鐘（architecture.md 5.9、world.md 7 章）。丸太を引いて打つと、鳴って印が立ち、胴の印と割れ目が青白く光る。
## 2 度目からは、鳴って揺れるだけ（印・知らせ・保存は初めの 1 回）。敵は眠りもひるみもしない。
## 一つだけでは誰も眠らないため（story.md 1.1）。軸は tools/blender/world/README.md 7 章。
## 案内は、台の正面の側（+Z の 180 度）ならどこでも出る。打つ所から離れているか、脚や丸太の陰にいれば、正面へ歩いて回ってから打つ。

const PALE := Color("#A9E4F0")
const RELEASE := 1.8  ## strike_bell の長さ。ここから丸太は自分の重さで揺れる 秒
const SWING := 5.0  ## 鐘の振れ幅 度。7 度で脚に当たる
const MARKS: Array[String] = ["a", "b", "c"]
const OPENED: Dictionary[String, StringName] = {"a": &"toast_tide_gate", "b": &"toast_water_gate", "c": &"toast_great_gate"}
const OPENED_WAIT := 3.8  ## 大きな知らせが消えてから、門の開いた知らせを出す 秒
const LAMP_ENERGY := 1.2
const MARK_GLOW := 1.6
const CONTACT := Vector3(0.0, 1.75, 1.0)  ## 丸太が胴に当たる所
const LIP := Vector3(0.0, 1.25, 0.0)  ## 裾
const BEHIND := 0.45  ## 台の真横から、これだけ裏でも正面の側とみなす m
const SIDE := Vector2(2.3, 0.3)  ## 脚の外を回る点（横・手前）m
const FRONT := Vector2(0.9, 2.75)  ## 丸太の先を回る点
const LEG_IN := 0.52  ## これより中にいれば、脚の間から前へ出られる m
const ARRIVED := 0.15  ## 歩いて着いたとみなす距離 m
const WALK_LIMIT := 3.0  ## 1 つの点へ着けなければ、やめる 秒

@export var flag_id: StringName  ## 鳴らした印。&"a.bell.rung" など。頭の a・b・c で、胴の印・音・知らせが決まる

var _bell_swing: Pendulum
var _striker_swing: Pendulum
var _light: BellLight
var _held: bool = false
var _walking: bool = false
var _mark_look: ShaderMaterial
var _comes_round: bool = false  ## 使う人が打つ所の近くにいない。使うと、まず正面へ回る
var _approach := InteractData.new()  ## その間の使い方。体の動きは無く、その場で鐘を向く

@onready var _track := PropTrack.find(&"strike_bell", &"toll_bell_striker_degrees")
@onready var _bell := $Look/toll_bell_bell as MeshInstance3D
@onready var _striker := $Look/toll_bell_striker as MeshInstance3D
@onready var _lamp := $Lamp as OmniLight3D
@onready var _wave := $Wave as BellWave


func _ready() -> void:
	_bell_swing = Pendulum.new(2.8, 0.22)
	_striker_swing = Pendulum.new(3.0, 0.35)
	if not MARKS.has(_get_letter()) or not ProgressData.is_flag(flag_id):
		push_error("TollBell %s: flag_id は a.bell.… か b.bell.… か c.bell.…: %s" % [name, flag_id])
	var crack := _bell.get_node(^"toll_bell_crack") as MeshInstance3D
	_mark_look = crack.mesh.surface_get_material(0).duplicate() as ShaderMaterial
	crack.set_surface_override_material(0, _mark_look)
	for letter: String in MARKS:
		var mark := _bell.get_node("toll_bell_mark_" + letter) as MeshInstance3D
		mark.visible = letter == _get_letter()
		mark.set_surface_override_material(0, _mark_look)
		mark.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for part: MeshInstance3D in [_bell, _striker, crack]:
		part.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_light = BellLight.new(is_rung())
	_show_light()
	set_process(false)
	set_physics_process(false)


func is_rung() -> bool:
	return GameState.has_flag(flag_id)


# --- 選ばれる ---

## 主人公の側は、これを呼んだ後で get_action を見る。
func can_interact(player: Player) -> bool:
	var at := to_local(player.global_position)
	var data := DataDB.get_interaction(action)
	_comes_round = Vector2(at.x, at.z).distance_to(data.stand) > data.reach
	return at.z > -BEHIND and not _walking


func get_action() -> InteractData:
	return _approach if _comes_round else super()


## 脚と丸太をよけて正面へ歩き、そのまま打つ。着けなければ、操作を返すだけ。
func _come_round(player: Player) -> void:
	_walking = true
	Game.set_scripted(true)
	var there := true
	for point: Vector2 in _get_way(to_local(player.global_position)):
		there = there and await _walk_to(player, point)
	_walking = false
	if not is_instance_valid(player) or not player.is_alive():
		return
	Game.set_scripted(false)
	player.set_control_enabled(true)
	_comes_round = false
	if there:
		player.get_current_state().machine.force(Player.INTERACT, {"target": self, "stand": get_stands(player)[0]})


## 打つ所までに通る点（この物の x・z）。
func _get_way(from: Vector3) -> Array[Vector2]:
	var way: Array[Vector2] = []
	var side := signf(from.x) if from.x != 0.0 else 1.0
	if from.z < 1.0 and absf(from.x) > LEG_IN and absf(from.x) < SIDE.x:
		way.append(Vector2(SIDE.x * side, maxf(SIDE.y, from.z)))
	if from.z < FRONT.y:
		way.append(Vector2(FRONT.x * side, FRONT.y))
	way.append(DataDB.get_interaction(action).stand)
	return way


func _walk_to(player: Player, point: Vector2) -> bool:
	var goal := to_global(Vector3(point.x, 0.0, point.y))
	player.walk_scripted(Transform3D(global_basis.orthonormalized(), goal))
	var left := WALK_LIMIT
	while left > 0.0 and is_instance_valid(player) and player.get_state() == Player.SCRIPTED:
		var gap := goal - player.global_position
		if Vector2(gap.x, gap.z).length() <= ARRIVED:
			return true
		await get_tree().physics_frame
		left -= get_physics_process_delta_time()
	return false


# --- 使われている間 ---

## 手前から寄ると、カメラが鐘の裏に残る。背後へ戻して、鐘と体の両方を見せる。
func begin_use(_player: Player) -> void:
	if _comes_round:
		return
	Game.get_camera().recenter()
	_held = true
	set_physics_process(true)


func advance_use(time: float) -> void:
	_held = time < RELEASE
	if _held:
		_striker_swing.carry(_track.sample(time), get_physics_process_delta_time())
		_pose()


## 打つ前にやめたら、丸太は自分の重さで戻る。
func end_use(_used: bool) -> void:
	_held = false


func interact(player: Player) -> void:
	if _comes_round:
		_come_round.call_deferred(player)  # 主人公の状態の途中で、状態を替えない
		return
	super(player)
	var first := not is_rung()
	_bell_swing.kick(SWING)
	_light.strike(1.6 if first else 0.7)
	set_process(true)
	AudioManager.play_sfx_at(StringName("toll_" + _get_letter()), _bell.global_position)
	_wave.play(PALE, 34.0 if first else 22.0, 3.6 if first else 2.4, 0.26 if first else 0.17)
	Fx.spawn_sized(&"salt_burst", to_global(CONTACT), global_basis.z + Vector3.UP * 0.5, 2.0)
	_feel()
	if first:
		Fx.spawn_sized(&"salt_burst", to_global(LIP), Vector3.DOWN, 2.6)
		GameState.set_flag(flag_id)
		SaveManager.request_autosave()
		Game.get_ui().show_banner(&"bell", DataDB.get_text(StringName("banner_toll_" + _get_letter())))
		get_tree().create_timer(OPENED_WAIT, false, true).timeout.connect(_tell_opened)


# --- 中身 ---

## 鐘で開く門の知らせ（story.md 8.3）。門が別の区域にあることもあるので、鐘の側が出す。
func _tell_opened() -> void:
	if _get_letter() == "a":  # 水門と大扉は、開くところを見せる側が鳴らす
		AudioManager.play_sfx(&"gate_water")
	Game.get_ui().show_toast(DataDB.get_text(OPENED[_get_letter()]))


func _get_letter() -> String:
	return String(flag_id).left(1)


func _feel() -> void:
	var feel := DataDB.get_feel(&"toll_bell")
	Game.get_camera().shake(feel.shake.x, feel.shake.y)
	InputDevice.vibrate(feel.rumble.x, feel.rumble.y, feel.rumble_time)


func _physics_process(delta: float) -> void:
	_bell_swing.swing_free(delta)
	if not _held:
		_striker_swing.swing_free(delta)
	_pose()
	if not _held and _bell_swing.speed == 0.0 and _striker_swing.speed == 0.0:
		set_physics_process(false)


func _pose() -> void:
	_bell.rotation_degrees.x = _bell_swing.angle
	_striker.rotation_degrees.x = _striker_swing.angle


func _process(delta: float) -> void:
	_light.advance(delta)
	_show_light()
	if _light.is_settled():
		set_process(false)


func _show_light() -> void:
	var level := _light.get_level()
	_mark_look.set_shader_parameter(&"glow", MARK_GLOW * level)
	_lamp.light_energy = LAMP_ENERGY * level
	_lamp.visible = level > 0.0
