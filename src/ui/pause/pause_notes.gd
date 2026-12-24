class_name PauseNotes
extends PausePage
## 記録の札。拾った記録だけを並べる（まだの物は、題も数も出さない）。本文は、拾ったときの画面と同じ行で折れるように、一覧を狭くして幅を取る。
## 読んだ印は NoteScreen と同じ <区域>.read.<ID>。立てると、自動保存が頼まれる（Game）。

const WIDE := 560.0
const LEFT := 616.0  ## 中身の左の端
const ICON := Rect2(LEFT, 0, 64, 64)
const TITLE := Vector2(LEFT + 80.0, 32)
const RULE_Y := 76.0
const BODY := Rect2(LEFT, 82, 984, 630)  ## 42 px × 15 行
const ABOUT := Rect2(0, 604, 600, 108)  ## 一覧の下。いちばん多い 8 行でも重ならない

var _id: StringName
var _icon: Texture2D
var _body := ScrollText.new()
var _about := Label.new()


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_icon = load(HudSlots.ITEM_PATH % "note") as Texture2D
	_about.theme_type_variation = &"UiNote"
	for part: Control in [_body, _about]:
		var rect := BODY if part == _body else ABOUT
		add_child(part)
		part.position = rect.position
		part.size = rect.size


func get_ids() -> Array[StringName]:
	return DataDB.get_ids(&"item").filter(func(id: StringName) -> bool:
		return DataDB.get_item(id).kind == &"note" and GameState.get_item_count(id) > 0)


func fill(row: PauseRow) -> void:
	row.text = DataDB.get_item(row.id).name
	row.bell = not _is_read(row.id)


func show_item(id: StringName) -> void:
	if id == _id:
		return
	_id = id
	_body.set_text(DataDB.get_text(id))
	_about.text = DataDB.get_item(id).description
	queue_redraw()


func get_action(id: StringName) -> StringName:
	return &"" if _is_read(id) else &"prompt_read"


func use(id: StringName) -> void:
	GameState.set_flag(NoteScreen.get_read_flag(id))
	changed.emit()


func get_list_wide() -> float:
	return WIDE


func get_scroll() -> ScrollText:
	return _body


func _is_read(id: StringName) -> bool:
	return GameState.has_flag(NoteScreen.get_read_flag(id))


func _draw() -> void:
	if _id == &"":
		return
	draw_texture_rect(_icon, ICON, false)
	UiStyle.draw_text(self, DataDB.get_item(_id).name, TITLE, UiStyle.SIZE_HEADING, UiStyle.TEXT)
	draw_line(Vector2(LEFT, RULE_Y), Vector2(BODY.end.x, RULE_Y), UiStyle.RULE, 2.0)
