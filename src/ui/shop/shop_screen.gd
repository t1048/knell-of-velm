class_name ShopScreen
extends UiScreen
## トルクの店（docs/design/ui.md 6.8）。札は 買う・売る。params は要らない。操作を止めるのは呼ぶ側（Npc）。
## 決定 1 回で 1 つ。売り買いは GameState の中で 1 度に済むので、どこで閉じても、払っただけ・貰っただけにはならない。
## 並べられるのは 8 行まで（それを超える品を data/shop.json に足すときは、一覧を送れるようにする）。

const TABS: Array[StringName] = [&"shop_buy", &"shop_sell"]
const LIST := Rect2(160, 208, 760, 640)
const DETAIL := Rect2(984, 208, 776, 640)
const REST := 0.35  ## 売り買いの後、次の決定を受けない秒
const SETTLE := 0.9  ## 売り買いの後、その前と後を見せる秒。次の見込みはその後
const RUMBLE := Vector3(0.20, 0.10, 0.10)  ## 弱い側、強い側、秒

var _tabs: UiTabs
var _rows: Array[TradeRow] = []
var _detail := TradeDetail.new()
var _echoes := HudEchoes.new()
var _bar := HintBar.new()
var _rest: float = 0.0
var _settle: float = 0.0


func _init() -> void:
	super()
	pauses_game = false


func open(params: Dictionary) -> void:
	super(params)
	add_backing()
	add_heading(DataDB.get_text(&"shop_title"))
	put(_echoes, HudEchoes.RECT)
	_echoes.set_total(GameState.get_echoes())
	Events.echoes_changed.connect(func(total: int, delta: int) -> void: _echoes.change(total, delta, false))
	var labels: Array[String] = []
	for key: StringName in TABS:
		labels.append(DataDB.get_text(key))
	_tabs = put(UiTabs.new(labels), Rect2(160, 120, 640, 56)) as UiTabs
	put(UiRope.new(), Rect2(118, 192, 24, 656))
	put(_detail, DETAIL)
	put(_bar, Rect2(160, 964, 1600, 56))
	selection_changed.connect(func(_item: UiItem) -> void: _refresh())
	_build(0)


# --- 操作 ---

func on_tab(step: int) -> void:
	_open_tab(posmod(_tabs.get_current() + step, TABS.size()))


func on_scroll(lines: float) -> void:
	_detail.get_scroll().scroll(lines)


func click(at: Vector2) -> StringName:
	var tab := _tabs.get_tab_at(at)
	if tab < 0:
		return super(at)
	if tab != _tabs.get_current():
		_open_tab(tab)
	return &""


func _process(delta: float) -> void:
	super(delta)
	_echoes.advance(delta)
	_echoes.fade(1.0, false, delta)
	_rest = maxf(_rest - delta, 0.0)
	if _settle > 0.0:
		_settle -= delta
		if _settle <= 0.0:
			_refresh()
	_show_hints()  # 長い文かどうかは、並べ終わった次のフレームで決まる


# --- 札と一覧 ---

func _open_tab(index: int) -> void:
	_tabs.set_current(index)
	AudioManager.play_ui(&"ui_tab")
	_build(0)


func _is_selling() -> bool:
	return TABS[_tabs.get_current()] == &"shop_sell"


## 今の札に並べる物。買うのは data/shop.json の順、売るのは道具の表の順。
func _get_ids() -> Array[StringName]:
	var ids: Array[StringName] = []
	if _is_selling():
		for id: StringName in DataDB.get_ids(&"item"):
			if GameState.get_items().has(id) and DataDB.get_item(id).sell_price > 0:
				ids.append(id)
	else:
		for line: Dictionary in DataDB.get_shop():
			ids.append(line["item"])
	return ids


## 並べ直して、index 番目（無ければいちばん下）を選ぶ。
func _build(index: int) -> void:
	for row: TradeRow in _rows:
		row.hide()
		row.queue_free()
	_rows.clear()
	for id: StringName in _get_ids():
		_add_row(id, DataDB.get_item(id).name)
	if _rows.is_empty():
		_add_row(&"", DataDB.get_text(&"shop_nothing"))
	_fill()
	select(_rows[mini(index, _rows.size() - 1)], true)


func _add_row(id: StringName, label: String) -> void:
	var row := TradeRow.new(id, label)
	row.accepted.connect(_trade.bind(row))
	put(row, Rect2(LIST.position + Vector2(0.0, TradeRow.HIGH * _rows.size()), Vector2(LIST.size.x, TradeRow.HIGH)))
	_rows.append(row)


func _fill() -> void:
	for row: TradeRow in _rows:
		if row.id == &"":
			continue
		if _is_selling():
			row.note = "×%d" % GameState.get_item_count(row.id)
		else:
			var left := GameState.get_shop_left(row.id)
			row.closed = left <= 0
			row.note = "" if row.closed else DataDB.get_text(&"shop_left").format({"n": left})
			row.value_text = DataDB.get_text(&"shop_sold_out") if row.closed else ""
		row.price = _get_price(row.id)
		row.queue_redraw()


func _get_price(id: StringName) -> int:
	if _is_selling():
		return DataDB.get_item(id).sell_price
	for line: Dictionary in DataDB.get_shop():
		if line["item"] == id:
			return line["price"]
	return 0


# --- 中身 ---

## 選んだ物の、今の見込みを出す。
func _refresh() -> void:
	_settle = 0.0
	var row := get_selected() as TradeRow
	if row == null or row.id == &"":
		_detail.show_item(&"")
		return
	_show_item(row.id)
	_detail.show_lines(_get_lines(row.id), _get_warns(row.id))


func _show_item(id: StringName) -> void:
	_detail.show_item(id, DataDB.get_item(id).name, "", DataDB.get_item(id).description)


## 前 → 後。できないときは、今の値だけ。
func _get_lines(id: StringName) -> Array[TradeDetail.Line]:
	var count := GameState.get_item_count(id)
	var echoes := GameState.get_echoes()
	var price := _get_price(id)
	if _is_selling():
		return [
			TradeDetail.Line.new(&"value_have", str(count), str(count - 1)),
			TradeDetail.Line.new(&"sell_gain", UiStyle.format_number(price)),
			TradeDetail.Line.new(&"cost_have", UiStyle.format_number(echoes),
					UiStyle.format_number(mini(echoes + price, ProgressData.ECHO_LIMIT)), true),
		]
	if GameState.get_shop_left(id) <= 0:
		return [TradeDetail.Line.new(&"value_have", str(count))]
	var enough := echoes >= price
	return [
		TradeDetail.Line.new(&"value_have", str(count), str(count + 1) if enough else "", true),
		TradeDetail.Line.new(&"cost_need", UiStyle.format_number(price)),
		TradeDetail.Line.new(&"cost_have", UiStyle.format_number(echoes), UiStyle.format_number(echoes - price) if enough else ""),
	]


func _get_warns(id: StringName) -> Array[Array]:
	if _is_selling():
		return []
	if GameState.get_shop_left(id) <= 0:
		return [TradeDetail.make_warn(&"shop_sold_out")]
	var short := _get_price(id) - GameState.get_echoes()
	if short <= 0:
		return []
	return [TradeDetail.make_warn(&"short_echoes", short)]


func _show_hints() -> void:
	var hints: Array[Array] = []
	var row := get_selected() as TradeRow
	if row != null and row.id != &"" and not row.closed:
		hints.append([&"ui_accept", &"hint_sell" if _is_selling() else &"hint_buy"])
	if _detail.get_scroll().get_overflow() > 0.0 and row != null and row.id != &"":
		hints.append([&"ui_scroll", &"hint_scroll"])
	hints.append([&"ui_tab", &"hint_tab"])
	hints.append([&"ui_cancel", &"hint_back"])
	_bar.set_hints(hints)


# --- 売り買い ---

func _trade(row: TradeRow) -> void:
	if _rest > 0.0 or _closing or row.id == &"":
		return
	var id := row.id
	var lines := _get_lines(id)
	if not (GameState.sell_item(id) if _is_selling() else GameState.buy_item(id)):
		_refresh()
		AudioManager.play_ui(&"ui_denied")
		_detail.deny()
		return
	SaveManager.request_autosave()
	_rest = REST
	AudioManager.play_ui(&"ui_trade")
	InputDevice.vibrate(RUMBLE.x, RUMBLE.y, RUMBLE.z)
	if _get_ids().has(id):
		_fill()
		row.flash()
	else:  # 最後の 1 つを売った。同じ番号の次の物か、「売れる物がない」へ
		_build(_rows.find(row))
	_show_item(id)
	_detail.show_lines(lines, [], true)
	_detail.flash()
	_settle = SETTLE
