class_name EnemySpawn
extends Marker3D
## 敵の置き場所（architecture.md 5.2、world.md 9 章）。区域の Spawns の下に置く。向きは −Z が前。
## 同じ spawn_id なら、いつも同じ色・服・速さの癖になる。

const SCENE := "res://src/enemies/%s/%s.tscn"
const RESETTABLE := &"resettable"

@export var enemy_id: StringName
@export var spawn_id: StringName  ## 例 &"a.spawn.folk_01"
@export var start_dormant: bool = false
@export var patrol_path: NodePath  ## この目印から見たパス
@export var outfit: int = -1  ## 着せ方の番号。-1 なら種類の決まりに任せる（兵は 0 = 番兵、1 = 近衛）
@export var region_scale_id: StringName  ## 空なら、置いた区域（LevelRoot）の倍率

var _enemy: EnemyBase


func _ready() -> void:
	add_to_group(RESETTABLE)


## into の下に 1 体作る。もういれば、その 1 体を返す。
func spawn(into: Node3D) -> EnemyBase:
	if is_instance_valid(_enemy):
		return _enemy
	var path := SCENE % [enemy_id, enemy_id]
	var scene := load(path) as PackedScene if ResourceLoader.exists(path) else null
	if scene == null:
		push_error("EnemySpawn %s: シーンがない: %s" % [spawn_id, path])
		return null
	_enemy = scene.instantiate() as EnemyBase
	_enemy.name = String(spawn_id).get_slice(".", 2) if String(spawn_id).count(".") >= 2 else String(name)
	_enemy.region_scale_id = region_scale_id if region_scale_id != &"" else _find_region()
	_enemy.start_dormant = start_dormant
	_enemy.outfit = outfit
	_enemy.look_seed = String(spawn_id).hash()
	if not patrol_path.is_empty():
		_enemy.patrol_path = get_node(patrol_path).get_path()
	_enemy.transform = into.global_transform.affine_inverse() * global_transform
	into.add_child(_enemy)
	return _enemy


## 休息・死亡で、最初の場所と体力へ戻す。倒した敵も戻る。
func reset() -> void:
	if is_instance_valid(_enemy):
		_enemy.reset_to_spawn()


## まだ作っていなければ null。
func get_enemy() -> EnemyBase:
	return _enemy if is_instance_valid(_enemy) else null


func _find_region() -> StringName:
	var node := get_parent()
	while node != null:
		if node is LevelRoot:
			return (node as LevelRoot).region_id
		node = node.get_parent()
	return &""
