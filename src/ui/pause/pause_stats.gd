class_name PauseStats
extends PausePage
## 能力の札。見るだけ。値の表は、能力を高める画面と同じ LevelValues で、式は GrowthData（combat.md 1 章）の 1 か所だけにある。

const LEVEL := &"value_level"
const NEXT := &"level_next"
const TABLE := Rect2(824, 0, 776, 624)
const NOTE_Y := 652.0
const HINT_Y := 694.0

var _id: StringName
var _values := LevelValues.new()


func _ready() -> void:
	add_child(_values)
	_values.position = TABLE.position
	_values.size = TABLE.size
	var now := GameState.get_derived()
	_values.show_values(now, now, false)


## 行の ID は、名前の文言のキー。
func get_ids() -> Array[StringName]:
	var ids: Array[StringName] = []
	for stat: Defs.Stat in LevelUpScreen.STATS:
		ids.append(_get_key(stat))
	ids.append_array([LEVEL, NEXT])
	return ids


func fill(row: PauseRow) -> void:
	row.text = DataDB.get_text(row.id)
	if row.id == LEVEL:
		row.value_text = str(GameState.get_level())
	elif row.id == NEXT:
		var full := LevelUpScreen.STATS.all(GameState.is_stat_full)
		row.value_text = DataDB.get_text(&"level_full") if full \
				else DataDB.get_text(&"slot_echoes").format({"n": UiStyle.format_number(GameState.get_level_cost())})
	else:
		for stat: Defs.Stat in LevelUpScreen.STATS:
			if _get_key(stat) == row.id:
				row.value_text = str(GameState.get_stat(stat))


func show_item(id: StringName) -> void:
	_id = id
	queue_redraw()


func _get_key(stat: Defs.Stat) -> StringName:
	return StringName("stat_" + ProgressData.STAT_KEYS[stat])


func _draw() -> void:
	if _id != &"" and not _id in [LEVEL, NEXT]:
		UiStyle.draw_text(self, DataDB.get_text(_id + "_desc"), Vector2(RIGHT.position.x + 24.0, NOTE_Y), UiStyle.SIZE_NOTE, UiStyle.TEXT)
	UiStyle.draw_text(self, DataDB.get_text(&"pause_stats_hint"), Vector2(RIGHT.position.x + 24.0, HINT_Y), UiStyle.SIZE_NOTE, UiStyle.TEXT_WEAK)
