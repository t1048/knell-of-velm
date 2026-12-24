class_name PauseItems
extends PausePage
## 所持品の札。武器を持つ、鐘技を選ぶ、残響の欠片を 1 つ使う。鐘片・盾・澄み水は見るだけ。
## 記録は「記録」の札、澄み水の器は澄み水の最大の数に出るので、ここには並べない。

const VIAL := &"vial"
const ICON := Rect2(824, 0, 160, 160)
const NAME := Vector2(1016, 80)
const TEXT := Rect2(824, 188, 776, 168)
const VALUES_Y := 416.0
const VALUE_ROW := 64.0
const REASON_Y := 660.0

var _id: StringName
var _icon: Texture2D  ## 絵がまだ無い物は null
var _text := ScrollText.new()


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(_text)
	_text.position = TEXT.position
	_text.size = TEXT.size


func get_ids() -> Array[StringName]:
	var ids := GameState.get_owned_weapons()
	ids.append(DataDB.get_shield().id)
	ids.append_array(GameState.get_owned_arts())
	for kind: StringName in [&"material", &"echo"]:
		for id: StringName in DataDB.get_ids(&"item"):
			if DataDB.get_item(id).kind == kind and GameState.get_item_count(id) > 0:
				ids.append(id)
	ids.append(VIAL)
	return ids


func fill(row: PauseRow) -> void:
	row.text = _get_words(row.id)[0]
	row.tag = DataDB.get_text(&"pause_in_use") if row.id in [GameState.get_current_weapon(), GameState.get_current_art()] else ""
	row.reason = DataDB.get_text(&"pause_busy") if _is_weapon(row.id) and not _can_hold(row.id) else ""
	if _is_weapon(row.id):
		var level := GameState.get_weapon_level(row.id)
		row.value_text = "+%d" % level if level > 0 else ""
	elif row.id == VIAL:
		row.value_text = "%d / %d" % [GameState.get_heal_charges(), GameState.get_heal_max()]
	elif DataDB.get_ids(&"item").has(row.id) and not _is_art(row.id):
		row.value_text = "×%d" % GameState.get_item_count(row.id)


func show_item(id: StringName) -> void:
	if id != _id:
		_id = id
		_text.set_text(_get_words(id)[1])
		var path := HudSlots.ITEM_PATH % id
		_icon = load(path) as Texture2D if ResourceLoader.exists(path) else null
	queue_redraw()


func get_action(id: StringName) -> StringName:
	if _is_weapon(id):
		return &"hint_equip" if id != GameState.get_current_weapon() else &""
	if _is_art(id):
		return &"hint_select" if id != GameState.get_current_art() else &""
	return &"hint_use" if DataDB.get_ids(&"item").has(id) and DataDB.get_item(id).kind == &"echo" else &""


func use(id: StringName) -> void:
	if _is_weapon(id):
		Game.get_player().get_items().cancel_swap()  # 持ち替えの途中で開いたとき、後から前の相手に替わらないように
		GameState.set_current_weapon(id)
	elif _is_art(id):
		GameState.set_current_art(id)
	else:
		GameState.use_echo_item(id)
	SaveManager.request_autosave()
	changed.emit()


func get_scroll() -> ScrollText:
	return _text


## 名前と説明。
func _get_words(id: StringName) -> Array[String]:
	if _is_weapon(id):
		return [DataDB.get_weapon(id).name, DataDB.get_weapon(id).description]
	if _is_art(id):
		return [DataDB.get_art(id).name, DataDB.get_art(id).description]
	if id == VIAL:
		return [DataDB.get_text(&"item_vial_name"), DataDB.get_text(&"item_vial_desc")]
	if id == DataDB.get_shield().id:
		return [DataDB.get_shield().name, DataDB.get_shield().description]
	return [DataDB.get_item(id).name, DataDB.get_item(id).description]


func _is_weapon(id: StringName) -> bool:
	return DataDB.get_ids(&"weapon").has(id)


func _is_art(id: StringName) -> bool:
	return DataDB.get_ids(&"art").has(id)


## 振っている途中では替えない（軽い武器の速さで、重い武器の威力を出せてしまうため）。鐘技は遊びの中でも、いつでも替えられる。
func _can_hold(id: StringName) -> bool:
	if id == GameState.get_current_weapon():
		return true
	var player := Game.get_player()
	return player != null and player.get_items().can_use(id) and not player.get_state() in [Player.ATTACK, Player.CRITICAL]


func _draw() -> void:
	if _id == &"":
		return
	if _icon != null:
		draw_texture_rect(_icon, ICON, false)
	else:
		UiShapes.draw_bell(self, Vector2(ICON.get_center().x, ICON.position.y + 24.0), 104.0, UiStyle.TEXT)
	UiStyle.draw_text(self, _get_words(_id)[0], NAME, UiStyle.SIZE_HEADING, UiStyle.TEXT)
	if not _is_weapon(_id):
		return
	var rows: Array[Array] = [
		[DataDB.get_text(&"value_attack"), LevelValues.format(GameState.get_attack_power(_id))],
		[DataDB.get_text(&"value_upgrade"), "+%d" % GameState.get_weapon_level(_id)],
		[DataDB.get_text(&"value_trait"), DataDB.get_text("trait_" + _id)],
	]
	for index: int in rows.size():
		var y := VALUES_Y + VALUE_ROW * index
		UiStyle.draw_text(self, rows[index][0], Vector2(RIGHT.position.x, y), UiStyle.SIZE_BODY, UiStyle.TEXT_WEAK)
		UiStyle.draw_text(self, rows[index][1], Vector2(RIGHT.end.x - 24.0, y), UiStyle.SIZE_BODY, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
		draw_line(Vector2(RIGHT.position.x, y + 32.0), Vector2(RIGHT.end.x, y + 32.0), Color(UiStyle.RULE, 0.6), 2.0)
	if not _can_hold(_id):
		UiStyle.draw_text(self, DataDB.get_text(&"pause_busy"), Vector2(RIGHT.position.x, REASON_Y), UiStyle.SIZE_BODY, UiStyle.TEXT)
