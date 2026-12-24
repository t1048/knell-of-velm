class_name HintBar
extends Control
## 下の操作の帯（docs/design/ui.md 4 章）。今使えるボタンを 4 つまで、右ぞろえで出す。絵は触った機器に合わせて替わる。
## マウスで押すこともできる（UiScreen.click）。

const GLYPH := 40.0
const GAP := 40.0  ## 項目の間
const INNER := 10.0  ## 絵と文の間
const LIMIT := 4

var _hints: Array[Array] = []  ## [アクション, 文]
var _icons: Array[GlyphIcon] = []
var _rects: Array[Rect2] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(_arrange)
	theme_changed.connect(_arrange)  # 文字の大きさの設定が変わった
	# 絵が自分の幅を直した後に並べ直す
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _arrange.call_deferred())
	InputDevice.bindings_changed.connect(func() -> void: _arrange.call_deferred())
	_build()


## hints は [アクション, 文言のキー] の並び。例: [[&"ui_accept", &"hint_accept"], [&"ui_cancel", &"hint_back"]]。
## まとめて 1 つに見せる組（&"ui_tab"・&"ui_side"）も使える。
func set_hints(hints: Array[Array]) -> void:
	var next: Array[Array] = []
	for hint: Array in hints.slice(0, LIMIT):
		next.append([hint[0], DataDB.get_text(hint[1])])
	if next == _hints:
		return
	_hints = next
	if is_node_ready():
		_build()


## その場所のアクション。無ければ &""。
func get_action_at(at: Vector2) -> StringName:
	for i: int in _rects.size():
		if Rect2(global_position + _rects[i].position, _rects[i].size).has_point(at):
			return _hints[i][0]
	return &""


func _build() -> void:
	for icon: GlyphIcon in _icons:
		icon.queue_free()
	_icons.clear()
	for hint: Array in _hints:
		var icon := GlyphIcon.new()
		icon.action = hint[0]
		icon.glyph_height = GLYPH
		icon.align = 0.0
		add_child(icon)
		_icons.append(icon)
	_arrange()


func _arrange() -> void:
	_rects.clear()
	var wides: Array[float] = []
	var total := 0.0
	for i: int in _hints.size():
		var wide := _icons[i].get_glyph_width() + INNER + UiStyle.get_text_width(_hints[i][1], UiStyle.SIZE_NOTE)
		wides.append(wide)
		total += wide + (GAP if i > 0 else 0.0)
	var x := size.x - total
	for i: int in _hints.size():
		_icons[i].position = Vector2(x, (size.y - GLYPH) * 0.5)
		_rects.append(Rect2(x - INNER, 0.0, wides[i] + INNER * 2.0, size.y))
		x += wides[i] + GAP
	queue_redraw()


func _draw() -> void:
	if _rects.is_empty():
		return
	var from := _rects[0].position.x - 24.0
	UiStyle.draw_band(self, Rect2(from, 0.0, _rects[-1].end.x + 24.0 - from, size.y), 0.5)
	for i: int in _hints.size():
		UiStyle.draw_text(self, _hints[i][1], Vector2(_icons[i].position.x + _icons[i].get_glyph_width() + INNER, size.y * 0.5),
				UiStyle.SIZE_NOTE, UiStyle.TEXT)
