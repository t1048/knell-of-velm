extends SamplePart
## 押して開ける扉の見本。小扉（door_2。表からも裏からも）と、大扉（door_4。表からだけ）。
## 手が触れている間は props の表のとおりに回し、いちばん速い所から先は、扉が自分の勢いで開く。
## 確かめやすいように、しばらくすると閉まる。

const HINGE := 1.08  ## 押す拳から、小扉の軸まで m（characters.md 5.2i）
const HINGE_BEHIND := 0.78  ## 裏から押すとき
const HINGE_RIGHT := 1.71  ## 大扉の右の葉（拳）
const HINGE_LEFT := 1.645  ## 大扉の左の葉（盾）
const RELEASE := 0.86  ## 手の動きがいちばん速い時刻
const OPEN := 95.0
const PUSH := 45.0  ## 手を離れた扉の速さ 度/秒
const CLOSE_AFTER := 6.0

@export var double: bool = false

@onready var _fist := PropTrack.find(&"push", &"fist_forward")
@onready var _shield := PropTrack.find(&"push", &"shield_forward")
var _leaves: Array[Node3D] = []
var _solids: Array[CollisionShape3D] = []
var _angles: Array[float] = [0.0, 0.0]  ## 葉ごとの開いた角度
var _way: float = 1.0  ## 開く側。1 なら −Z へ
var _held: bool = false  ## 手が触れている
var _open: bool = false
var _rest: float = 0.0


func _ready() -> void:
	if double:
		_place("arch_4", ["arch_4_a"])
		_add_solid(self, Vector3(1.0, 4.6, 0.5), Vector3(-2.36, 2.3, 0))
		_add_solid(self, Vector3(1.0, 4.6, 0.5), Vector3(2.36, 2.3, 0))
		var look := _place("door_4")
		_leaves = [_find_moving(look, "door_4_door_l"), _find_moving(look, "door_4_door_r")]
		_solids = [_add_solid(_leaves[0], Vector3(1.94, 4.4, 0.24), Vector3(0.9, 2.2, 0)),
				_add_solid(_leaves[1], Vector3(1.94, 4.4, 0.24), Vector3(-0.9, 2.2, 0))]
	else:
		_place("arch_2", ["arch_2_a"])
		_add_solid(self, Vector3(1.08, 3.0, 0.5), Vector3(-1.46, 1.5, 0))
		_add_solid(self, Vector3(1.08, 3.0, 0.5), Vector3(1.46, 1.5, 0))
		_leaves = [_find_moving(_place("door_2", ["door_2_door"]), "door_2_door")]
		_solids = [_add_solid(_leaves[0], Vector3(1.86, 2.55, 0.15), Vector3(0.93, 1.275, 0))]


func can_interact(_player: Player) -> bool:
	return not _open and _angles[0] == 0.0 or _held


func begin_use(player: Player) -> void:
	_held = true
	_way = -1.0 if is_behind(player) else 1.0


func advance_use(time: float) -> void:
	if not _held:
		return
	if double:
		_angles = [rad_to_deg(atan(_shield.sample(time) / HINGE_LEFT)), rad_to_deg(atan(_fist.sample(time) / HINGE_RIGHT))]
	else:
		_angles[0] = rad_to_deg(atan(_fist.sample(time) / (HINGE if _way > 0.0 else HINGE_BEHIND)))
	_held = time < RELEASE
	_pose()


## 開いた。ここから先は、体が離れても開き切る。
func interact(player: Player) -> void:
	super(player)
	_open = true
	_rest = CLOSE_AFTER
	for solid: CollisionShape3D in _solids:
		solid.set_deferred(&"disabled", true)


func end_use(_used: bool) -> void:
	_held = false


func _physics_process(delta: float) -> void:
	if _held or not _open and _angles == [0.0, 0.0]:
		return
	if _open:
		_rest -= delta
		_open = _rest > 0.0
	for index: int in _leaves.size():
		_angles[index] = move_toward(_angles[index], OPEN if _open else 0.0, PUSH * delta)
	if not _open and _angles == [0.0, 0.0]:
		for solid: CollisionShape3D in _solids:
			solid.disabled = false
	_pose()


func _pose() -> void:
	_leaves[0].rotation.y = deg_to_rad(_angles[0]) * _way
	if double:
		_leaves[1].rotation.y = -deg_to_rad(_angles[1]) * _way
