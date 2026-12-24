extends RegionGateDoor
## 見本の扉（後で消す。本番は WLD-4 の Door）。近づくと開き、開いた印を残す。
## 区域の物は毎回作り直されるので、_ready で印を読んで形を合わせる。

const RANGE := 2.5

@export var flag_id: StringName


func _ready() -> void:
	super()
	if GameState.has_flag(flag_id):
		snap(true)


func _process(_delta: float) -> void:
	var player := Game.get_player()
	if player != null and is_shut() and player.global_position.distance_to(global_position) < RANGE:
		open(player.global_position)
		GameState.set_flag(flag_id)
