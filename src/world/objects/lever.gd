class_name Lever
extends Interactable
## 梃子。押し切った時に pulled を 1 回出す（architecture.md 4.7 の lever）。昇降機（Lift）が自分で置いて使う。
## 物が動いている間は is_ready を false にする。戻るまで使えず、案内も出ない。

signal pulled(player: Player)

const ARM := 1.075  ## 軸から、拳が押す所まで m（characters.md 5.2i）
const REST := 28.0  ## 始めの角度 度
const BACK_SPEED := 40.0

@export var part: PackedScene  ## lift_6 の .glb

var is_ready: bool = true

var _arm: MeshInstance3D
var _held: bool = false
var _down: bool = false  ## 押し切って、まだ戻していない

@onready var _fist := PropTrack.find(&"push", &"fist_forward")


func _init() -> void:
	super()
	action = &"lever"
	prompt_key = &"prompt_lever"


func _ready() -> void:
	var look := WorldPart.place(self, part, ["lift_6_lever_base", "lift_6_lever"])
	_arm = WorldPart.find_moving(look, "lift_6_lever")
	_arm.rotation_degrees.x = REST
	set_physics_process(false)


func can_interact(player: Player) -> bool:
	return _held or is_ready and not _down and not is_behind(player)


## 押し切った梃子を、始めの角度へ戻す。
func release() -> void:
	_down = false
	set_physics_process(true)


func begin_use(_player: Player) -> void:
	_held = true
	set_physics_process(false)


func advance_use(time: float) -> void:
	_arm.rotation.x = asin(clampf(sin(deg_to_rad(REST)) - _fist.sample(time) / ARM, -1.0, 1.0))


func interact(player: Player) -> void:
	super(player)
	_down = true
	AudioManager.play_sfx_at(&"lever", global_position + Vector3.UP * 0.6)
	pulled.emit(player)


func end_use(used: bool) -> void:
	_held = false
	if not used:
		release()


func _physics_process(delta: float) -> void:
	_arm.rotation_degrees.x = move_toward(_arm.rotation_degrees.x, REST, BACK_SPEED * delta)
	if _arm.rotation_degrees.x == REST:
		set_physics_process(false)
