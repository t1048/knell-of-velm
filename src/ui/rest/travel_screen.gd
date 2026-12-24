class_name TravelScreen
extends UiScreen
## 灯鐘を渡る（docs/design/ui.md 6.7）。左に区域ごとの一覧、右につながりの図。渡れるのは、打ったことのある灯鐘だけ。
## params の bell に今いる灯鐘。渡るのは Game.travel_to で、この画面は暗くなってから Game が閉じる。

const X := 160.0
const TOP := 152.0
const BOTTOM := 900.0
const WIDTH := 640.0
const HEAD := 44.0  ## 区域の名の行
const ROW := 72.0
const GAP := 16.0  ## 区域と区域の間
const MAP := Rect2(864, 152, 896, 740)

var _here: StringName
var _items: Dictionary[StringName, UiItem] = {}  ## 渡れる灯鐘（今いる所を含む）
var _map := TravelMap.new()
var _bar := HintBar.new()


func _init() -> void:
	super()
	pauses_game = false


func open(params: Dictionary) -> void:
	super(params)
	_here = params.get("bell", GameState.get_last_bell())
	add_backing()
	add_heading(DataDB.get_text(&"rest_travel"))
	var bottom := _add_list()
	put(UiRope.new(), Rect2(118, TOP, 24, bottom - TOP))
	_map.setup(_here)
	put(_map, MAP)
	put(_bar, Rect2(160, 964, 1600, 56))
	if _items.size() < 2:
		var note := Label.new()
		note.text = DataDB.get_text(&"travel_none")
		put(note, Rect2(X, minf(bottom + 12.0, BOTTOM), 700, 50))
	selection_changed.connect(_on_selected)


## 今いる所の、次の灯鐘。ほかに無ければ、今いる所。
func get_first_focus() -> Control:
	var ids := _items.keys()
	return _items[ids[(ids.find(_here) + 1) % ids.size()]] if not ids.is_empty() else null


func _on_selected(item: UiItem) -> void:
	var id: StringName = _items.find_key(item)
	_map.select(id)
	var hints: Array[Array] = [[&"ui_cancel", &"hint_back"]]
	if id != _here:
		hints.push_front([&"ui_accept", &"hint_travel"])
	_bar.set_hints(hints)


func _accept(id: StringName) -> void:
	if id == _here:
		ui.close_top()
	else:
		Game.travel_to(id)


# --- 一覧 ---

## 返すのは一覧の下の端。
func _add_list() -> float:
	var regions := DataDB.get_ids(&"region").filter(_is_listed)
	var bells := 0
	for region: StringName in regions:
		bells += DataDB.get_region(region).bells.size()
	var tall := regions.size() * (HEAD + GAP) + bells * ROW
	var share := minf(1.0, (BOTTOM - TOP) / tall)  # 見本の区域も並ぶ検証のときだけ、詰めて収める
	var y := TOP
	for region: StringName in regions:
		var data := DataDB.get_region(region)
		var found := data.bells.keys().any(GameState.is_bell_lit)
		_add_head(data.name if found else "", Rect2(X, y, WIDTH, HEAD * share))
		y += HEAD * share
		for bell: StringName in data.bells:
			var rect := Rect2(X, y, WIDTH, ROW * share)
			if GameState.is_bell_lit(bell):
				var item := UiItem.new(data.bells[bell])
				item.value_text = DataDB.get_text(&"travel_here") if bell == _here else ""
				item.accepted.connect(_accept.bind(bell))
				_items[bell] = item
				put(item, rect)
			else:
				_add_dark(rect)
			y += ROW * share
		y += GAP * share
	return y - GAP * share


## 図にある区域は、まだ見つけていなくても場所だけを見せる。検証用の区域は、打った時だけ。
func _is_listed(region: StringName) -> bool:
	var bells := DataDB.get_region(region).bells
	return bells.keys().any(func(bell: StringName) -> bool: return TravelMap.SPOTS.has(bell) or GameState.is_bell_lit(bell))


## 区域の名と、その右へ伸びる線。まだ見つけていない区域は、線だけ。
func _add_head(text: String, rect: Rect2) -> void:
	var head := put(Control.new(), rect)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.draw.connect(func() -> void:
		var middle := rect.size.y * 0.5
		var from := UiStyle.get_text_width(text, UiStyle.SIZE_NOTE) + 20.0 if text != "" else 0.0
		UiStyle.draw_text(head, text, Vector2(0.0, middle), UiStyle.SIZE_NOTE, UiStyle.TEXT_WEAK)
		head.draw_line(Vector2(from, middle), Vector2(rect.size.x, middle), UiStyle.RULE, 2.0))


## まだ打っていない灯鐘。選べない。
func _add_dark(rect: Rect2) -> void:
	var row := put(Control.new(), rect)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.draw.connect(func() -> void:
		UiShapes.draw_bell(row, Vector2(14.0, rect.size.y * 0.5 - 14.0), 26.0, UiStyle.RULE)
		UiStyle.draw_text(row, DataDB.get_text(&"travel_dark"), Vector2(48.0, rect.size.y * 0.5), UiStyle.SIZE_NOTE, UiStyle.DISABLED))
