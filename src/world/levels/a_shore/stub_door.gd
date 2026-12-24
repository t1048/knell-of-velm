extends RegionGateDoor
## 仮の扉。近づくと開き、開いた印を残す。one_side なら、閂のある側（+Z）からだけ開く。
# STUB: WLD-4 … 押して開ける Door ができたら入れ替える。

const RANGE := 2.2

@export var flag_id: StringName
@export var one_side: bool = false


func _ready() -> void:
	super()
	if GameState.has_flag(flag_id):
		snap(true)
	_match_bar()


func _process(_delta: float) -> void:
	var player := Game.get_player()
	if player == null or not is_shut() or player.global_position.distance_to(global_position) > RANGE:
		return
	if one_side and to_local(player.global_position).z < 0.0:
		return
	open(player.global_position)
	GameState.set_flag(flag_id)
	_match_bar()


## 閂は、閉じている間だけ見せる。
func _match_bar() -> void:
	for bar: Node in find_children("*_bar", "MeshInstance3D", true, false):
		(bar as Node3D).visible = is_shut()
