class_name SettingsScreen
extends UiScreen
## 設定（docs/design/ui.md 6.4）。札は 画面・音・操作・割り当て。値は左右で変え、その場で効く。
## 画面の出し方だけは、変えた後に 10 秒聞き、答えが無ければ元へ戻す（映らなくなっても戻れるように）。

const TABS: Array[StringName] = [&"settings_video", &"settings_audio", &"settings_input", &"settings_bindings"]
const KEYS: Array[Array] = [
	[&"video/window_mode", &"video/render_scale", &"video/quality", &"video/vsync", &"video/brightness", &"video/text_scale",
		&"game/camera_shake", &"video/show_fps"],
	[&"audio/master", &"audio/music", &"audio/sfx", &"audio/ambience"],
	[&"input/stick_deadzone", &"input/pad_sensitivity", &"input/mouse_sensitivity", &"input/invert_y", &"input/invert_x",
		&"input/vibration"],
	[],
]
const BINDINGS_TAB := 3
const WINDOW := &"video/window_mode"
const LIST := Rect2(160, 208, 1040, 712)
const BIND_TOP := 252.0  ## 割り当ての 1 行目。上に列の名前
const BIND_ROW := 60.0
const BIND_SHOWN := 11
const FAST_AFTER := 1.0  ## 押し続けてこの秒を過ぎたら、FAST 歩ずつ
const FAST := 3
const TRIAL_SECONDS := 10.0
const RUMBLE := Vector3(0.5, 0.8, 0.25)  ## 振動の強さを変えたときの見本。弱い側、強い側、秒

var _tabs: UiTabs
var _rows: Array[UiItem] = []
var _last: Array[int] = [0, 0, 0, 0]  ## 札ごとの、最後に選んだ行
var _first: int = 0  ## 割り当ての、いちばん上に見えている行
var _on_pad: bool = true
var _note := SettingsNote.new()
var _frame := Control.new()  ## 割り当ての列の名前と、送れる印
var _bar := HintBar.new()
var _capture: BindCapture
var _trial: MessageScreen
var _trial_left: float = 0.0
var _dragging: SettingRow
var _scrolled: float = 0.0


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	add_heading(DataDB.get_text(&"title_settings"))
	var labels: Array[String] = []
	for id: StringName in TABS:
		labels.append(DataDB.get_text(id))
	_tabs = put(UiTabs.new(labels), Rect2(160, 120, 1600, 56)) as UiTabs
	put(UiRope.new(), Rect2(118, 192, 24, 728))
	put(_note, Rect2(1264, 208, 496, 712))
	put(_frame, LIST)
	_frame.draw.connect(_draw_frame)
	put(_bar, Rect2(160, 964, 1600, 56))
	selection_changed.connect(_on_selection_changed)
	Settings.changed.connect(_on_setting_changed)
	InputDevice.bindings_changed.connect(_redraw_rows)
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _redraw_rows())
	_open_tab(0)


func close() -> void:
	super()
	Settings.save()


# --- 操作 ---

func on_move(step: Vector2i, held: float) -> void:
	if _capture != null:
		return
	if step.y != 0:
		_go(posmod(_rows.find(get_selected()) + step.y, _rows.size()))
	elif _tabs.get_current() == BINDINGS_TAB:
		_set_side(step.x < 0)
	else:
		var row := get_selected() as SettingRow
		_change(row, row.get_moved(step.x, FAST if held > FAST_AFTER and row.is_gauge() else 1))


func on_tab(step: int) -> void:
	_open_tab(posmod(_tabs.get_current() + step, TABS.size()))
	AudioManager.play_ui(&"ui_tab")


## 札 1 つぶんを、初めに戻す。
func on_detail() -> void:
	if not await ui.ask(&"confirm_reset") or not is_inside_tree() or _closing:
		return
	if _tabs.get_current() == BINDINGS_TAB:
		InputDevice.reset_bindings()
		return
	var keys := KEYS[_tabs.get_current()]
	for key: StringName in keys:
		if key != WINDOW:
			Settings.set_value(key, Settings.get_default(key))
	if WINDOW in keys and Settings.get_value(WINDOW) != Settings.get_default(WINDOW):
		_try_window(Settings.get_default(WINDOW))


func on_scroll(lines: float) -> void:
	if _capture != null or _tabs.get_current() != BINDINGS_TAB:
		return
	_scrolled += lines
	var steps := int(_scrolled)
	_scrolled -= steps
	if steps != 0:
		_go(clampi(_rows.find(get_selected()) + steps, 0, _rows.size() - 1))


## マウスを動かした。線をつかんでいる間は、値が付いてくる。
func hover(at: Vector2) -> void:
	if _dragging != null and is_instance_valid(_dragging) and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_change(_dragging, _dragging.get_value_at(clampf(at.x - _dragging.global_position.x, SettingRow.GAUGE.x, SettingRow.GAUGE.y)))
		return
	_dragging = null
	super(at)


func click(at: Vector2) -> StringName:
	var tab := _tabs.get_tab_at(at)
	if tab >= 0:
		if tab != _tabs.get_current():
			_open_tab(tab)
			AudioManager.play_ui(&"ui_tab")
		return &""
	var item := _find_at(at)
	if item is SettingRow:
		var row := item as SettingRow
		select(row, true)
		var x := at.x - row.global_position.x
		var value: Variant = row.get_value_at(x)
		if value != null:
			_dragging = row if row.is_gauge() and absf(x - SettingRow.GAUGE.x) + absf(x - SettingRow.GAUGE.y) < 300.0 else null
			_change(row, value)
			return &""
	elif item is BindingRow:
		var x := at.x - item.global_position.x
		if x >= BindingRow.PAD_CELL.position.x:
			_set_side(x < BindingRow.KEY_CELL.position.x)
	return super(at)


func _process(delta: float) -> void:
	super(delta)
	if _trial != null:
		_trial_left -= minf(delta, 0.1)  # 切り替えで止まっていた間は数えない
		if _trial_left <= 0.0:
			ui.close_top()
		else:
			_trial.set_text(_get_trial_text())


# --- 札と一覧 ---

func _open_tab(index: int) -> void:
	_last[_tabs.get_current()] = maxi(_rows.find(get_selected()), 0)
	_tabs.set_current(index)
	for row: UiItem in _rows:
		row.queue_free()
	_rows.clear()
	_dragging = null
	_first = 0
	if index == BINDINGS_TAB:
		_on_pad = InputDevice.get_kind() != InputDevice.Kind.KEYBOARD
		for action: StringName in InputBindings.ACTIONS:
			var row := BindingRow.new(action)
			row.on_pad = _on_pad
			row.accepted.connect(_start_capture.bind(row))
			_rows.append(put(row, Rect2(LIST.position, Vector2(LIST.size.x, BIND_ROW))))
	else:
		for key: StringName in KEYS[index]:
			var row := SettingRow.new(key)
			row.accepted.connect(func() -> void: _change(row, row.get_next()))
			_rows.append(put(row, Rect2(LIST.position + Vector2(0, UiItem.ROW * _rows.size()), Vector2(LIST.size.x, UiItem.ROW))))
	_go(_last[index], true)
	var hints: Array[Array] = [[&"ui_side", &"hint_change"], [&"ui_tab", &"hint_tab"], [&"ui_detail", &"hint_reset"], [&"ui_cancel", &"hint_back"]]
	if index == BINDINGS_TAB:
		hints[0][0] = &"ui_accept"
	_bar.set_hints(hints)


## index の行を選ぶ。割り当ては、見える所まで送ってから。
func _go(index: int, silent: bool = false) -> void:
	if _tabs.get_current() == BINDINGS_TAB:
		_first = clampi(_first, maxi(index - BIND_SHOWN + 1, 0), index)
		for place: int in _rows.size():
			_rows[place].visible = place >= _first and place < _first + BIND_SHOWN
			_rows[place].position.y = BIND_TOP + BIND_ROW * (place - _first)
	_frame.queue_redraw()
	select(_rows[index], silent)


func _on_selection_changed(item: UiItem) -> void:
	if item is SettingRow:
		_note.show_setting((item as SettingRow).key)
	elif item is BindingRow:
		_note.show_binding((item as BindingRow).is_fixed())


func _redraw_rows() -> void:
	for row: UiItem in _rows:
		row.queue_redraw()
	_note.queue_redraw()


func _draw_frame() -> void:
	if _tabs.get_current() != BINDINGS_TAB:
		return
	for pad: bool in [true, false]:
		var cell := BindingRow.PAD_CELL if pad else BindingRow.KEY_CELL
		UiStyle.draw_text(_frame, DataDB.get_text(&"bind_pad" if pad else &"bind_key"), Vector2(cell.get_center().x, 16.0), UiStyle.SIZE_NOTE,
				UiStyle.TEXT if pad == _on_pad else UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_CENTER)
	var top := BIND_TOP - LIST.position.y
	var high := BIND_ROW * BIND_SHOWN
	var x := LIST.size.x + 20.0
	_frame.draw_line(Vector2(x, top), Vector2(x, top + high), UiStyle.RULE, 2.0)
	var from := top + high * _first / _rows.size()
	_frame.draw_line(Vector2(x, from), Vector2(x, from + high * BIND_SHOWN / _rows.size()), UiStyle.ROPE, 6.0)


# --- 値 ---

func _change(row: SettingRow, value: Variant) -> void:
	if value == Settings.get_value(row.key):
		return
	AudioManager.play_ui(&"ui_slide")
	if row.key == WINDOW:
		_try_window(value)
		return
	Settings.set_value(row.key, value)
	if row.key == &"input/vibration":
		InputDevice.vibrate(RUMBLE.x, RUMBLE.y, RUMBLE.z)


func _on_setting_changed(key: StringName) -> void:
	if key == &"video/text_scale":  # 下の画面も含めて、全部を新しい大きさで描き直す
		(get_parent() as Control).theme = UiStyle.get_theme()
	_redraw_rows()


func _try_window(value: Variant) -> void:
	Settings.try_value(WINDOW, value)
	_trial_left = TRIAL_SECONDS
	_trial = ui.open_screen(&"message", {
		"kind": "confirm", "text": _get_trial_text(),
		"accept": DataDB.get_text(&"confirm_window_yes"), "cancel": DataDB.get_text(&"confirm_window_no"),
	}) as MessageScreen
	var kept: bool = await _trial.answered
	_trial = null
	Settings.end_trial(kept)


func _get_trial_text() -> String:
	return DataDB.get_text(&"confirm_window").format({"n": ceili(_trial_left)})


# --- 割り当て ---

func _set_side(on_pad: bool) -> void:
	if on_pad == _on_pad:
		return
	_on_pad = on_pad
	for row: UiItem in _rows:
		(row as BindingRow).on_pad = on_pad
	_frame.queue_redraw()
	_note.show_binding((get_selected() as BindingRow).is_fixed())
	AudioManager.play_ui(&"ui_move")


func _start_capture(row: BindingRow) -> void:
	if row.is_fixed():
		AudioManager.play_ui(&"ui_denied")
		return
	AudioManager.play_ui(&"ui_accept")
	_capture = put(BindCapture.new(row.action, _on_pad), Rect2(Vector2.ZERO, UiStyle.DESIGN)) as BindCapture
	_capture.finished.connect(_on_captured.bind(row))


func _on_captured(event: InputEvent, row: BindingRow) -> void:
	_capture = null
	if event == null:
		AudioManager.play_ui(&"ui_cancel")
		return
	var other := InputDevice.rebind(row.action, event)
	if other == &"":
		_confirm_bound(row)
		return
	var name_now := DataDB.get_text("act_" + other).get_slice("（", 0)
	if not InputDevice.can_swap_binding(row.action, event):
		AudioManager.play_ui(&"ui_denied")
		ui.open_screen(&"message", {"kind": "alert", "text": DataDB.get_text(&"bind_blocked").format({"name": name_now})})
	elif await ui.ask(&"confirm_rebind", {"name": name_now}) and is_inside_tree() and not _closing:
		InputDevice.swap_binding(row.action, event)
		_confirm_bound(row)


func _confirm_bound(row: BindingRow) -> void:
	AudioManager.play_ui(&"ui_accept")
	if is_instance_valid(row):
		row.ring()
		row.queue_redraw()
