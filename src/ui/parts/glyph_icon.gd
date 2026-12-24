class_name GlyphIcon
extends Control
## アクション 1 つ（か組）のボタンの絵。触った機器と割り当てが変わると、自分で描き直す。
## 大きさは高さだけを決める。幅は絵に合わせて変わり、align の側を動かさない。

const KEY_TEXT: Dictionary[StringName, float] = {&"key_1": 0.58, &"key_2": 0.44, &"key_3": 0.5, &"unknown": 0.4}
const PLUS_WIDTH := 0.5  ## 「+」の幅。高さに対する割合

@export var action: StringName:
	set(value):
		action = value
		_refresh()
@export var glyph_height: float = 40.0:
	set(value):
		glyph_height = value
		_refresh()
@export_range(0.0, 1.0) var align: float = 0.5  ## 0 = 左の端を position に合わせる、0.5 = 中央

var _parts: Array[GlyphMap.Part] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _refresh())
	InputDevice.bindings_changed.connect(_refresh)
	_refresh()


func get_glyph_width() -> float:
	var width := 0.0
	for part: GlyphMap.Part in _parts:
		width += _get_part_width(part)
	return width + _get_gap() * maxi(_parts.size() - 1, 0)


func _refresh() -> void:
	if not is_node_ready():
		return
	_parts = InputDevice.get_glyph_parts(action)
	custom_minimum_size = Vector2(get_glyph_width(), glyph_height)
	queue_redraw()


func _draw() -> void:
	var x := -get_glyph_width() * align
	for i: int in _parts.size():
		var width := _get_part_width(_parts[i])
		draw_texture_rect(_parts[i].get_texture(), Rect2(x, 0.0, width, glyph_height), false)
		if _parts[i].text != "":
			_draw_key_text(_parts[i], x + width * 0.5, width)
		x += width
		if i < _parts.size() - 1:
			if not GlyphMap.GROUPS.has(action):
				UiStyle.draw_text(self, "+", Vector2(x + _get_gap() * 0.5, glyph_height * 0.5), roundi(glyph_height * 0.6),
						UiStyle.TEXT, HORIZONTAL_ALIGNMENT_CENTER)
			x += _get_gap()


## 枠からはみ出さない大きさにする。文字の大きさの設定は掛けない（絵の一部なので）。
func _draw_key_text(part: GlyphMap.Part, middle: float, width: float) -> void:
	var font := UiStyle.get_font()
	var text_size := roundi(glyph_height * KEY_TEXT.get(part.id, 0.44))
	var wide := font.get_string_size(part.text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var room := width - glyph_height * 0.32
	if wide > room:
		text_size = floori(text_size * room / wide)
		wide = font.get_string_size(part.text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var y := glyph_height * 0.47 + (font.get_ascent(text_size) - font.get_descent(text_size)) * 0.5
	draw_string(font, Vector2(middle - wide * 0.5, y), part.text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, UiStyle.TEXT)


func _get_part_width(part: GlyphMap.Part) -> float:
	var texture := part.get_texture()
	return glyph_height * texture.get_width() / texture.get_height()


func _get_gap() -> float:
	return glyph_height * (0.08 if GlyphMap.GROUPS.has(action) else PLUS_WIDTH)
