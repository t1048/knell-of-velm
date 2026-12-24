class_name EnemyBase
extends ActorBase
## 敵の基礎（architecture.md 5.2）。種類の違いは data/enemies.json と data/moves/<ID>.json で表す。
# STUB: ENM-1 … 今は動かず、安全な既定値を返す。

@warning_ignore_start("unused_parameter", "unused_signal")

signal aggro_changed(active: bool)

@export var region_scale_id: StringName  ## data/regions.json の倍率
@export var patrol_path: NodePath
@export var start_dormant: bool = false  ## 伏せて待ち、近づくと起きる

var _data := EnemyData.new()


func setup(data: EnemyData, region: RegionData) -> void:
	_data = data


## 休息・死亡で最初の状態へ。
func reset_to_spawn() -> void:
	pass


func set_target(target: ActorBase) -> void:
	pass


## 無ければ null。
func get_target() -> ActorBase:
	return null


func is_aggro() -> bool:
	return false


## 技を 1 つ始める。始められなければ false。
func start_move(move_id: StringName) -> bool:
	return false


func get_enemy_data() -> EnemyData:
	return _data


func get_echo_reward() -> int:
	return 0
