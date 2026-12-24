class_name TradeDetail
extends Control
## 店と打ち直しの、右の中身（docs/design/ui.md 6.8・6.9）。絵と名前、説明、「前 → 後」の表、できない理由。
## 計算はしない。値は画面が GameState から読んで渡す。

const WIDE := 776.0
const ICON := Rect2(0, 0, 160, 160)
const NAME := Vector2(192, 56)
const SUB := Vector2(192, 118)
const TEXT := Rect2(0, 188, 776, 168)
const LINE := 60.0
const RIGHT := 752.0
const WARN_GAP := 40.0
const DENY := 0.35
const FLASH := 0.9


## 表の 1 行。next が "" なら、変わらない値。
class Line:
	var label: String
	var now: String
	var next: String
	var up: bool

	func _init(key: StringName, from: String, to: String = "", rises: bool = false) -> void:
		label = DataDB.get_text(key)
		now = from
		next = to
		up = rises


var _icon: Texture2D
var _id: StringName
var _title: String
var _sub: String
var _lines: Array[Line] = []
var _warns: Array[Array] = []  ## [理由, 足りない数]
var _top: float = 0.0
var _done: bool = false  ## 表は、今済んだことの前と後
var _deny: float = 0.0
var _flash: float = 0.0
var _text := ScrollText.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## 文の枠は、木に入ってから大きさを決める。先に決めると resized が来ず、ScrollText の中の幅が 0 のままになる。
func _ready() -> void:
	add_child(_text)
	_text.position = TEXT.position
	_text.size = TEXT.size


## id が &"" なら何も出さない。sub は名前の下の 1 行、text は絵の下の説明。text が無ければ、表を上に詰める。
func show_item(id: StringName, title: String = "", sub: String = "", text: String = "") -> void:
	if id != _id:
		_icon = TradeRow.load_icon(id)
		_text.set_text(text)
	_id = id
	_title = title
	_sub = sub
	_top = TEXT.end.y + 24.0 if text != "" else TEXT.position.y + 12.0
	queue_redraw()


## done は、これから起きることでなく、今済んだことを見せるとき。
func show_lines(lines: Array[Line], warns: Array[Array] = [], done: bool = false) -> void:
	_lines = lines
	_warns = warns
	_done = done
	queue_redraw()


## できなかった。理由の文が左右に震える。
func deny() -> void:
	_deny = DENY


## 済んだ。変わった行が光る。
func flash() -> void:
	_flash = FLASH


func get_scroll() -> ScrollText:
	return _text


## 理由の行。short が 0 より大きければ「あと {n}」を添える。
static func make_warn(key: StringName, short: int = 0) -> Array:
	return [DataDB.get_text(key), DataDB.get_text(&"cost_short").format({"n": UiStyle.format_number(short)}) if short > 0 else ""]


func _process(delta: float) -> void:
	if _deny > 0.0 or _flash > 0.0:
		_deny = maxf(_deny - delta, 0.0)
		_flash = maxf(_flash - delta, 0.0)
		queue_redraw()


func _draw() -> void:
	if _id == &"":
		return
	if _icon != null:
		draw_texture_rect(_icon, ICON, false)
	else:
		UiShapes.draw_bell(self, Vector2(ICON.get_center().x, 24.0), 104.0, UiStyle.TEXT)
	UiStyle.draw_text(self, _title, NAME if _sub != "" else Vector2(NAME.x, ICON.get_center().y), UiStyle.SIZE_HEADING, UiStyle.TEXT)
	UiStyle.draw_text(self, _sub, SUB, UiStyle.SIZE_BODY, UiStyle.TEXT_WEAK)
	for index: int in _lines.size():
		_draw_line(_lines[index], _top + LINE * index)
	var y := _top + LINE * _lines.size() + WARN_GAP
	var shake := sin(_deny * 60.0) * 8.0 * _deny / DENY
	for warn: Array in _warns:
		UiStyle.draw_text(self, warn[0], Vector2(8.0 + shake, y), UiStyle.SIZE_BODY, UiStyle.TEXT)
		UiStyle.draw_text(self, warn[1], Vector2(RIGHT + shake, y), UiStyle.SIZE_BODY, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 44.0 * UiStyle.text_scale


func _draw_line(line: Line, top: float) -> void:
	var y := top + LINE * 0.5
	var changes := line.next != ""
	if changes:
		var lit := 0.62 * _flash / FLASH if _done else 0.0
		UiShapes.draw_glow(self, Rect2(0.0, top + 3.0, WIDE, LINE - 6.0), maxf(lit, 0.30 if _done else 0.20 if line.up else 0.0))
	draw_line(Vector2(0.0, top + LINE), Vector2(WIDE, top + LINE), Color(UiStyle.RULE, 0.6), 2.0)
	UiStyle.draw_text(self, line.label, Vector2(8.0, y), UiStyle.SIZE_BODY, UiStyle.TEXT if changes else UiStyle.TEXT_WEAK)
	if not changes:
		UiStyle.draw_text(self, line.now, Vector2(RIGHT, y), UiStyle.SIZE_NUMBER, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
		return
	var strong := UiStyle.RESONANCE if _done or line.up else UiStyle.TEXT
	UiStyle.draw_text(self, line.next, Vector2(RIGHT, y), UiStyle.SIZE_NUMBER, strong, HORIZONTAL_ALIGNMENT_RIGHT)
	var x := RIGHT - UiStyle.get_text_width(line.next, UiStyle.SIZE_NUMBER) - 22.0
	if line.up:
		draw_colored_polygon(PackedVector2Array([Vector2(x, y - 10.0), Vector2(x + 10.0, y + 8.0), Vector2(x - 10.0, y + 8.0)]), strong)
		x -= 36.0
	LevelValues.draw_arrow(self, Vector2(x, y), UiStyle.TEXT_WEAK)
	UiStyle.draw_text(self, line.now, Vector2(x - 28.0, y), UiStyle.SIZE_NUMBER, UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_RIGHT)
