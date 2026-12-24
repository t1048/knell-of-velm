extends Node
## 大鐘楼の空気。主人公のいる部屋に合わせて、環境光・霧・空の明るさを 2 秒で移す。上の階ほど夜明けに近い（art.md 4 章）。
## 区域のシーンの WorldEnvironment と first には、入口の部屋（参道）の同じ値を入れる。

const SECONDS := 2.0

@export var first: Environment
@export var airs: Dictionary[StringName, Environment] = {}  ## 部屋 → 空気。同じ空気の部屋の間では、何も移らない

var _air: Environment
var _level: LevelRoot
var _geometry: LevelGeometry


func _ready() -> void:
	_level = owner as LevelRoot
	_geometry = _level.get_node(^"Geometry") as LevelGeometry
	_air = first


func _physics_process(_delta: float) -> void:
	var player := Game.get_player()
	var loader := Game.get_loader()
	if player == null or loader == null or loader.get_current() != _level:
		return
	var room := _geometry.find_room(player.global_position + Vector3.UP * 0.5)
	if not airs.has(room) or airs[room] == _air:  # 部屋の外（境の通路・落ちた先）では、前のまま
		return
	_air = airs[room]
	var sky := loader.get_sky()
	sky.blend_to(_air, SECONDS)
	sky.apply_quality(LevelQuality.get_row())
