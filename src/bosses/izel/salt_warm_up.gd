class_name SaltWarmUp
extends Node3D
## 塩の技の描き方を、区域に入った時に 1 度だけ使っておく。初めて技が出た瞬間に、描き方の用意で画面が止まらないように。
## カメラの前に、点より小さくして数フレーム置き、自分で消える。画面には見えない。

const FRAMES := 4
const AHEAD := 3.0
const TINY := 0.0004

var _left: int = FRAMES
var _things: Array[Node3D] = []
var _ring: RingWave


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	process_mode = Node.PROCESS_MODE_ALWAYS  # 遠くのボスは処理が止まっている
	top_level = true


func _ready() -> void:
	var births := PackedFloat32Array([0.0])
	var salt := SaltSpikes.make_salt([Transform3D.IDENTITY], births)
	(salt.material_override as ShaderMaterial).set_shader_parameter(&"age", 0.2)
	_things.append(salt)
	_things.append(SaltShard.make_look())
	_things.append(SaltLook.make_trail())
	var crack := SaltLook.make_crack([Vector3.FORWARD], PackedFloat32Array([1.0]), 0.3)
	(crack.material_override as ShaderMaterial).set_shader_parameter(&"reach", 2.0)
	_things.append(crack)
	var chips := SaltChips.new()
	chips.add(Vector3.ZERO, Vector3.FORWARD, 0.0, 10.0, 1.0)
	chips.process_mode = Node.PROCESS_MODE_DISABLED
	_things.append(chips)
	var glow := SaltFloor.new()
	glow.process_mode = Node.PROCESS_MODE_DISABLED
	_things.append(glow)
	for thing: Node3D in _things:
		add_child(thing)
		(thing as GeometryInstance3D).extra_cull_margin = 1.0
	chips.play(Vector2.ONE, 0.0, 0.0)
	glow.start(1.0, RingWave.DANGER)
	(glow.material_override as ShaderMaterial).set_shader_parameter(&"life", 1.0)


## 輪の光は、強さ 0 で 1 度だけ広げる。
func _physics_process(_delta: float) -> void:
	var camera := _get_camera()
	if camera == null:
		return
	set_physics_process(false)
	_ring = RingWave.new()
	_ring.glow = 0.0
	_ring.flash = 0.0
	_ring.ignores_walls = true
	_ring.top_level = true
	add_child(_ring)
	_ring.global_position = camera.global_position - camera.global_basis.z * AHEAD
	_ring.start(null, 1.0, 6.0, 0.5, 0.4)


func _process(_delta: float) -> void:
	var camera := _get_camera()
	if camera == null:
		return
	global_transform = Transform3D(camera.global_basis.scaled(Vector3.ONE * TINY), camera.global_position - camera.global_basis.z * AHEAD)
	_left -= 1
	if _left < 0 and not is_physics_processing() and not is_instance_valid(_ring):
		queue_free()


## 読み込みの間は、まだ描かれないので待つ。
func _get_camera() -> Camera3D:
	return get_viewport().get_camera_3d() if Game.get_mode() != Game.Mode.LOADING else null
