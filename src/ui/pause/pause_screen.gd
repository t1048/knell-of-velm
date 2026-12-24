class_name PauseScreen
extends UiScreen
## ポーズ（docs/design/ui.md 6.3）。札は 所持品・能力・記録・そのほか。札の中身は PausePage を継いだ 4 つのファイル。
## ここは、札の切り替え・一覧の行と選択・残響・操作の帯だけを持つ。時間を止めるのは UiRoot と Game。

const TABS: Array[StringName] = [&"pause_items", &"pause_stats", &"pause_notes", &"pause_other"]
const SHEET := Rect2(160, 208, 1600, 712)
const SHOWN := 9  ## 一度に見える行

var _tabs: UiTabs
var _sheet: PausePage
var _rows: Array[PauseRow] = []
var _last: Array[int] = [0, 0, 0, 0]  ## 札ごとの、最後に選んだ行
var _first: int = 0  ## いちばん上に見えている行
var _scrolled: float = 0.0
var _echoes := HudEchoes.new()
var _frame := Control.new()  ## 一覧が長いときの、今の場所の線
var _bar := HintBar.new()


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	var region := Game.get_loader().get_current().region_id
	add_heading(DataDB.get_region(region).name if DataDB.get_ids(&"region").has(region) else "")
	put(_echoes, Rect2(Vector2(1520, 54), HudEchoes.RECT.size))
	_echoes.set_total(GameState.get_echoes())
	Events.echoes_changed.connect(_on_echoes_changed)
	var labels: Array[String] = []
	for id: StringName in TABS:
		labels.append(DataDB.get_text(id))
	_tabs = put(UiTabs.new(labels), Rect2(160, 120, 1600, 56)) as UiTabs
	put(UiRope.new(), Rect2(118, 192, 24, 728))
	put(_frame, SHEET)
	_frame.draw.connect(_draw_frame)
	put(_bar, Rect2(160, 964, 1600, 56))
	selection_changed.connect(_on_selection_changed)
	_open_tab(0)


## 設定から戻った。文字の大きさも変わっているかもしれないので、札ごと作り直す。
func on_revealed() -> void:
	_open_tab(_tabs.get_current())


# --- 操作 ---

func on_move(step: Vector2i, _held: float) -> void:
	if step.y != 0:
		_go(posmod(_rows.find(get_selected()) + step.y, _rows.size()))


func on_tab(step: int) -> void:
	_open_tab(posmod(_tabs.get_current() + step, TABS.size()))
	AudioManager.play_ui(&"ui_tab")


## 長い文があれば文を、無ければ長い一覧を送る。
func on_scroll(lines: float) -> void:
	if _get_overflow() > 0.0:
		_sheet.get_scroll().scroll(lines)
	elif _rows.size() > SHOWN:
		_scrolled += lines
		var steps := int(_scrolled)
		_scrolled -= steps
		if steps != 0:
			_go(clampi(_rows.find(get_selected()) + steps, 0, _rows.size() - 1))


func click(at: Vector2) -> StringName:
	var tab := _tabs.get_tab_at(at)
	if tab < 0:
		return super(at)
	if tab != _tabs.get_current():
		_open_tab(tab)
		AudioManager.play_ui(&"ui_tab")
	return &""


func _process(delta: float) -> void:
	super(delta)
	_echoes.advance(delta)
	_echoes.fade(1.0, false, delta)
	_show_hints()  # 長い文かどうかは、並べ終わった次のフレームで決まる


# --- 札と一覧 ---

func _open_tab(index: int) -> void:
	_last[_tabs.get_current()] = maxi(_rows.find(get_selected()), 0)
	_tabs.set_current(index)
	if _sheet != null:
		_sheet.hide()
		_sheet.queue_free()
	_sheet = _make_sheet(index)
	_sheet.ui = ui
	_sheet.changed.connect(_sync)
	put(_sheet, SHEET)
	_first = 0
	_scrolled = 0.0
	_build()
	_go(mini(_last[index], _rows.size() - 1), true)


func _make_sheet(index: int) -> PausePage:
	match TABS[index]:
		&"pause_items":
			return PauseItems.new()
		&"pause_stats":
			return PauseStats.new()
		&"pause_notes":
			return PauseNotes.new()
	return PauseOther.new()


func _build() -> void:
	for row: PauseRow in _rows:
		row.hide()
		row.queue_free()
	_rows.clear()
	for id: StringName in _sheet.get_ids():
		_add_row(id, "")
	if _rows.is_empty():
		_add_row(&"", DataDB.get_text(&"pause_empty"))
	_fill()


func _add_row(id: StringName, label: String) -> void:
	var row := PauseRow.new(id, label)
	row.accepted.connect(func() -> void: _sheet.use(row.id))
	put(row, Rect2(SHEET.position, Vector2(_sheet.get_list_wide(), UiItem.ROW)))
	_rows.append(row)


func _fill() -> void:
	for row: PauseRow in _rows:
		row.inert = row.id == &"" or _sheet.get_action(row.id) == &""
		if row.id != &"":
			_sheet.fill(row)


## 札の中で進行が変わった。使い切って消えた物があれば、同じ番号の次の物を選ぶ。
func _sync() -> void:
	var ids: Array[StringName] = []
	for row: PauseRow in _rows:
		ids.append(row.id)
	if ids == _sheet.get_ids():
		_fill()
		_on_selection_changed(get_selected())
		return
	var index := _rows.find(get_selected())
	_build()
	_go(clampi(index, 0, _rows.size() - 1), true)


## index の行を、見える所まで送って選ぶ。
func _go(index: int, silent: bool = false) -> void:
	_first = clampi(_first, maxi(index - SHOWN + 1, 0), mini(index, maxi(_rows.size() - SHOWN, 0)))
	for place: int in _rows.size():
		_rows[place].visible = place >= _first and place < _first + SHOWN
		_rows[place].position.y = SHEET.position.y + UiItem.ROW * (place - _first)
	_frame.queue_redraw()
	select(_rows[index], silent)


func _on_selection_changed(item: UiItem) -> void:
	var row := item as PauseRow
	if row != null and row.id != &"":
		_sheet.show_item(row.id)


func _on_echoes_changed(total: int, delta: int) -> void:
	_echoes.change(total, delta, false)


func _get_overflow() -> float:
	var text := _sheet.get_scroll()
	return text.get_overflow() if text != null else 0.0


func _show_hints() -> void:
	var hints: Array[Array] = []
	var row := get_selected() as PauseRow
	if row != null and not row.inert:
		hints.append([&"ui_accept", _sheet.get_action(row.id)])
	if _get_overflow() > 0.0:
		hints.append([&"ui_scroll", &"hint_scroll"])
	hints.append([&"ui_tab", &"hint_tab"])
	hints.append([&"ui_cancel", &"hint_close"])
	_bar.set_hints(hints)


func _draw_frame() -> void:
	if _rows.size() <= SHOWN:
		return
	var x := _sheet.get_list_wide() + 20.0
	var high := UiItem.ROW * SHOWN
	var from := high * _first / _rows.size()
	_frame.draw_line(Vector2(x, 0.0), Vector2(x, high), UiStyle.RULE, 2.0)
	_frame.draw_line(Vector2(x, from), Vector2(x, from + high * SHOWN / _rows.size()), UiStyle.ROPE, 6.0)
