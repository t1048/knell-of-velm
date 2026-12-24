extends Node3D
## 仮の壊れる壁。体を押し付けて 1 秒で消え、壊した印を残す。
# STUB: WLD-4 … 響撃だけで壊れる壁ができたら入れ替える。

const RANGE := 1.1
const PUSH_SECONDS := 1.0

@export var flag_id: StringName

var _pushed: float = 0.0


func _ready() -> void:
	if GameState.has_flag(flag_id):
		queue_free()


func _physics_process(delta: float) -> void:
	var player := Game.get_player()
	var near := player != null and player.global_position.distance_to(global_position) < RANGE
	_pushed = _pushed + delta if near and player.get_wish().length() > 0.5 else 0.0
	if _pushed >= PUSH_SECONDS:
		GameState.set_flag(flag_id)
		queue_free()
