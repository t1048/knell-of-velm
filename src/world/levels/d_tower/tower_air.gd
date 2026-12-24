extends Node
## 大鐘楼の空気。外の回廊と張り出しに居る間だけ、霧の色と見える距離を外の値へ 2 秒で移す（art.md 4 章）。
## 区域のシーンの WorldEnvironment には屋内の値を書き、同じ物を inside にも入れる。

const SECONDS := 2.0

@export var inside: Environment
@export var outside: Environment
@export var open_rooms: Array[StringName] = []  ## 外の空気の部屋

var _is_out: bool = false
var _level: LevelRoot
var _geometry: LevelGeometry


func _ready() -> void:
	_level = owner as LevelRoot
	_geometry = _level.get_node(^"Geometry") as LevelGeometry


func _physics_process(_delta: float) -> void:
	var player := Game.get_player()
	var loader := Game.get_loader()
	if player == null or loader == null or loader.get_current() != _level:
		return
	var room := _geometry.find_room(player.global_position + Vector3.UP * 0.5)
	if room == &"" or open_rooms.has(room) == _is_out:  # 部屋の外（境の通路・落ちた先）では、前のまま
		return
	_is_out = not _is_out
	var sky := loader.get_sky()
	sky.blend_to(outside if _is_out else inside, SECONDS)
	sky.apply_quality(LevelQuality.get_row())
