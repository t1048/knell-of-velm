extends Node
## 1 周の進行。能力・残響・所持品・フラグの唯一の正本（architecture.md 5.8・10 章）。
# STUB: SAV-1 … 今は何も覚えず、始めたばかりの値を返す。

@warning_ignore_start("unused_parameter", "unused_signal")

signal stats_changed
signal inventory_changed


func reset_new() -> void:
	pass


func to_dict() -> Dictionary:
	return {}


func from_dict(data: Dictionary) -> void:
	pass


func get_level() -> int:
	return 1


func get_stat(stat: Defs.Stat) -> int:
	return GrowthData.new().stat_start


func get_level_cost() -> int:
	return 0


## 残響が足りなければ false。
func level_up(stat: Defs.Stat) -> bool:
	return false


func get_echoes() -> int:
	return 0


func add_echoes(amount: int) -> void:
	pass


func spend_echoes(amount: int) -> bool:
	return false


## 死亡。前の響き溜まりは消える。
func drop_echoes(region: StringName, position: Vector3) -> void:
	pass


## {} か {"region","position","amount"}。
func get_echo_pool() -> Dictionary:
	return {}


func collect_echo_pool() -> int:
	return 0


func get_item_count(id: StringName) -> int:
	return 0


func add_item(id: StringName, count: int = 1) -> void:
	pass


func remove_item(id: StringName, count: int = 1) -> bool:
	return false


func get_owned_weapons() -> Array[StringName]:
	return [&"keeper_sword"]


func get_current_weapon() -> StringName:
	return &"keeper_sword"


func set_current_weapon(id: StringName) -> void:
	pass


func get_weapon_level(id: StringName) -> int:
	return 0


func upgrade_weapon(id: StringName) -> bool:
	return false


func get_current_art() -> StringName:
	return &"art_shockwave"


func set_current_art(id: StringName) -> void:
	pass


func get_heal_charges() -> int:
	return get_heal_max()


func get_heal_max() -> int:
	return GrowthData.new().heal_start


func use_heal() -> bool:
	return false


## 休息。回復数を満タンにする。
func refill() -> void:
	pass


func has_flag(id: StringName) -> bool:
	return false


func set_flag(id: StringName, value: bool = true) -> void:
	pass


## まだ打っていなければ &""。
func get_last_bell() -> StringName:
	return &""


func set_last_bell(id: StringName) -> void:
	pass


func get_play_seconds() -> float:
	return 0.0
