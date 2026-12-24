extends SamplePart
## 梃子の見本。押し切った時に 1 回知らせる。確かめやすいように、しばらくすると元へ戻る。

const ARM := 1.075  ## 軸から、拳が押す所まで m（characters.md 5.2i）
const START := 28.0
const BACK_AFTER := 3.0
const BACK_SPEED := 40.0

@onready var _fist := PropTrack.find(&"push", &"fist_forward")
var _arm: Node3D
var _held: bool = false
var _pulled: bool = false
var _rest: float = 0.0


func _ready() -> void:
	var look := _place("lift_6", ["lift_6_lever_base", "lift_6_lever"])
	_arm = _find_moving(look, "lift_6_lever")
	_arm.rotation_degrees.x = START
	_add_solid(self, Vector3(0.44, 0.42, 0.7), Vector3(0, 0.21, 0), 2)


func can_interact(_player: Player) -> bool:
	return _held or not _pulled and is_equal_approx(_arm.rotation_degrees.x, START)


func begin_use(_player: Player) -> void:
	_held = true


func advance_use(time: float) -> void:
	_arm.rotation.x = asin(sin(deg_to_rad(START)) - _fist.sample(time) / ARM)


func interact(player: Player) -> void:
	super(player)
	_pulled = true
	_rest = BACK_AFTER


func end_use(_used: bool) -> void:
	_held = false


func _physics_process(delta: float) -> void:
	if _held:
		return
	_rest -= delta
	if _rest <= 0.0:
		_pulled = false
		_arm.rotation_degrees.x = move_toward(_arm.rotation_degrees.x, START, BACK_SPEED * delta)
