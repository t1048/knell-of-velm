extends Node
## data/ の JSON を読み、型付きの値で返す（architecture.md 9 章）。data/ を読むのはここだけ。
# STUB: CORE-7 … 今は何も読まず、空の値を返す。無いデータは debug ビルドで 1 回だけ警告する。

var _warned: Dictionary[String, bool] = {}


## 無ければ null。
func get_move(character: StringName, move_id: StringName) -> MoveData:
	_warn_missing("技", "%s/%s" % [character, move_id])
	return null


## 名前 → {"length","loop","speed"}。
func get_clips(character: StringName) -> Dictionary:
	_warn_missing("クリップ", character)
	return {}


func get_weapon(id: StringName) -> WeaponData:
	_warn_missing("武器", id)
	return WeaponData.new()


func get_shield() -> ShieldData:
	_warn_missing("盾", &"")
	return ShieldData.new()


func get_art(id: StringName) -> BellArtData:
	_warn_missing("鐘技", id)
	return BellArtData.new()


func get_enemy(id: StringName) -> EnemyData:
	_warn_missing("敵", id)
	return EnemyData.new()


func get_boss(id: StringName) -> BossData:
	_warn_missing("ボス", id)
	return BossData.new()


func get_region(id: StringName) -> RegionData:
	_warn_missing("区域", id)
	return RegionData.new()


func get_item(id: StringName) -> ItemData:
	_warn_missing("道具", id)
	return ItemData.new()


func get_growth() -> GrowthData:
	_warn_missing("成長", &"")
	return GrowthData.new()


func get_shop() -> Array[Dictionary]:
	_warn_missing("店", &"")
	return []


## 無ければキーをそのまま返す。
func get_text(key: StringName) -> String:
	_warn_missing("文言", key)
	return String(key)


func get_dialogue(id: StringName) -> Dictionary:
	_warn_missing("会話", id)
	return {}


func _warn_missing(kind: String, id: String) -> void:
	var key := "%s %s" % [kind, id]
	if OS.is_debug_build() and not _warned.has(key):
		_warned[key] = true
		push_warning("DataDB: 無いデータ: " + key)
