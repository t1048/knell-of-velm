class_name RestScreen
extends UiScreen
## 灯鐘のメニュー（docs/design/ui.md 6.5）。Game.rest_at が、主人公がひざまずいたら開く。閉じると Game が立たせる。
## params の bell に、休んでいる灯鐘の ID。回復と敵の復活は開く前に済んでいるので、ここでは行わない。

const SHADE := 1010.0  ## 左の影が消える所。page の左端から
const SHADE_ALPHA := 0.86
const VIEW_IN := 0.9  ## カメラが斜めの位置へ移る秒
const VIEW_OUT := 0.6
const FIRST := Vector2(160, 560)

var _bell: StringName
var _level := UiItem.new(DataDB.get_text(&"rest_level"))
var _viewing: bool = false


func _init() -> void:
	super()
	pauses_game = false


func open(params: Dictionary) -> void:
	super(params)
	_bell = params.get("bell", GameState.get_last_bell())
	var shade := Control.new()
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.draw.connect(_draw_shade.bind(shade))
	resized.connect(shade.queue_redraw)
	add_child(shade)
	move_child(shade, page.get_index())
	var region := DataDB.get_region(ProgressData.find_region(_bell))
	_add_label(region.name, &"UiNote", Rect2(160, 424, 700, 40))
	_add_label(region.bells.get(_bell, ""), &"UiHeading", Rect2(160, 466, 700, 64))
	put(UiRope.new(), Rect2(118, FIRST.y, 24, UiItem.ROW * 3))
	var travel := UiItem.new(DataDB.get_text(&"rest_travel"))
	var leave := UiItem.new(DataDB.get_text(&"rest_leave"))
	_level.accepted.connect(func() -> void: ui.open_screen(&"level_up"))
	travel.accepted.connect(func() -> void: ui.open_screen(&"travel", {"bell": _bell}))
	leave.accepted.connect(func() -> void: ui.close_top())
	var rows: Array[UiItem] = [_level, travel, leave]
	for index: int in rows.size():
		put(rows[index], Rect2(FIRST + Vector2(0, UiItem.ROW * index), Vector2(560, UiItem.ROW)))
	var bar := put(HintBar.new(), Rect2(160, 964, 1600, 56)) as HintBar
	bar.set_hints([[&"ui_accept", &"hint_accept"], [&"ui_cancel", &"hint_leave"]])
	_show_level()
	_look()
	resized.connect(_look)  # 画面の比率が変わると、右寄せの角度も変わる


func close() -> void:
	super()
	if _viewing:
		_viewing = false
		Game.get_camera().set_override(null, VIEW_OUT)


func on_revealed() -> void:
	_show_level()


func _show_level() -> void:
	_level.value_text = "%s %d" % [DataDB.get_text(&"value_level"), GameState.get_level()]


func _look() -> void:
	if _closing:
		return
	var bell := RestBell.find(Game.get_loader().get_current(), _bell)
	if bell == null:
		return
	var view := bell.get_view()
	if not _viewing:
		_viewing = true
		Game.get_camera().set_override(view, VIEW_IN)


func _add_label(text: String, kind: StringName, rect: Rect2) -> void:
	var label := Label.new()
	label.theme_type_variation = kind
	label.text = text
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	put(label, rect)


func _draw_shade(on: Control) -> void:
	var from := page.position.x
	var steps: Array[Vector2] = [Vector2(0.0, 1.0), Vector2(0.45, 0.88), Vector2(0.75, 0.42), Vector2(1.0, 0.0)]
	if from > 0.0:
		on.draw_rect(Rect2(0, 0, from, on.size.y), Color(UiStyle.PANEL, SHADE_ALPHA))
	for index: int in steps.size() - 1:
		var left := from + SHADE * steps[index].x
		var right := from + SHADE * steps[index + 1].x
		var strong := Color(UiStyle.PANEL, SHADE_ALPHA * steps[index].y)
		var weak := Color(UiStyle.PANEL, SHADE_ALPHA * steps[index + 1].y)
		on.draw_polygon(
				PackedVector2Array([Vector2(left, 0), Vector2(right, 0), Vector2(right, on.size.y), Vector2(left, on.size.y)]),
				PackedColorArray([strong, weak, weak, strong]))
