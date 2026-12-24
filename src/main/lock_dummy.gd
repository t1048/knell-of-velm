extends ActorBase
## 検証用の部屋に置く、仮の相手。ロックオンの確認用で、攻撃はしない。
# STUB: ENM-1 … 民が置けるようになったら、lock_dummy.gd・lock_dummy.tscn と test_room.tscn の LockDummies を消す。

const HEALTH := 200.0
const REVIVE_SECONDS := 4.0
const GRAVITY := 22.0
const MAX_FALL := 30.0

@export var stroll: float = 0.0  ## 左右へ歩く幅 m。0 なら動かない
@export var stroll_speed: float = 1.2

var _home: Vector3
var _side: float = 1.0

@onready var _mark := $Mark as Node3D


func _ready() -> void:
	super()
	_home = global_position
	_health.setup(HEALTH)
	died.connect(_on_died)
	Events.lock_target_changed.connect(_on_lock_target_changed)
	_mark.hide()


func _think(delta: float) -> void:
	var across := global_position.x - _home.x
	if absf(across) > stroll * 0.5:
		_side = -signf(across)
	velocity.x = _side * stroll_speed if stroll > 0.0 and is_alive() else 0.0
	velocity.z = 0.0
	apply_gravity(GRAVITY, MAX_FALL, delta)


## 印の絵は UI-1 が作る。それまで、狙われている相手の頭の上に青白い石を出す。
func _on_lock_target_changed(target: ActorBase) -> void:
	_mark.visible = target == self


## 倒れたら消え、しばらくして元の場所へ戻る。
func _on_died(_actor: ActorBase) -> void:
	hide()
	($Collision as CollisionShape3D).set_deferred(&"disabled", true)
	await get_tree().create_timer(REVIVE_SECONDS, false, true).timeout
	if not is_inside_tree():
		return
	global_position = _home
	velocity = Vector3.ZERO
	reset_physics_interpolation()
	_health.setup(HEALTH)
	($Collision as CollisionShape3D).disabled = false
	show()
