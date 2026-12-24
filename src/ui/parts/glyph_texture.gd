class_name GlyphTexture
extends Texture2D
## アクション 1 つ（か組）のボタンの絵を、1 枚の絵として描く（docs/design/ui.md 7 章）。GlyphIcon と、文の中の GlyphLabel が使う。
## 機器や割り当てが変わったら、持っている側が refresh() を呼ぶ。

const KEY_TEXT: Dictionary[StringName, float] = {&"key_1": 0.58, &"key_2": 0.44, &"key_3": 0.5, &"unknown": 0.4}
const PLUS_WIDTH := 0.5  ## 「+」の幅。高さに対する割合

var action: StringName

var _parts: Array[GlyphMap.Part] = []


func _init(of_action: StringName = &"") -> void:
	action = of_action
	refresh()


func refresh() -> void:
	_parts = InputDevice.get_glyph_parts(action) if action != &"" else ([] as Array[GlyphMap.Part])


## アクションからでなく、絵を直接決める。間に「+」が入る。
func set_parts(parts: Array[GlyphMap.Part]) -> void:
	_parts = parts


func get_wide(height: float) -> float:
	var width := 0.0
	for part: GlyphMap.Part in _parts:
		width += _get_part_width(part, height)
	return width + _get_gap(height) * maxi(_parts.size() - 1, 0)


## on は描く先（CanvasItem の RID）、at は左上。
func paint(on: RID, at: Vector2, height: float, color: Color = Color.WHITE) -> void:
	var x := at.x
	for i: int in _parts.size():
		var width := _get_part_width(_parts[i], height)
		_parts[i].get_texture().draw_rect(on, Rect2(x, at.y, width, height), false, color)
		if _parts[i].text != "":
			_paint_key_text(on, _parts[i], Vector2(x + width * 0.5, at.y), Vector2(width, height), color)
		x += width
		if i < _parts.size() - 1:
			if not GlyphMap.GROUPS.has(action):
				_paint_plus(on, Vector2(x + _get_gap(height) * 0.5, at.y + height * 0.5), height, color)
			x += _get_gap(height)


# --- 文の中の絵として、RichTextLabel が呼ぶ ---

func _get_width() -> int:
	return maxi(ceili(get_wide(128.0)), 1)


func _get_height() -> int:
	return 128


func _has_alpha() -> bool:
	return true


## rect が絵より広ければ、左右に同じだけ空ける。
func _draw_rect(on: RID, rect: Rect2, _tile: bool, color: Color, _transpose: bool) -> void:
	paint(on, rect.position + Vector2((rect.size.x - get_wide(rect.size.y)) * 0.5, 0.0), rect.size.y, color)


# --- 中身 ---

## 枠からはみ出さない大きさにする。文字の大きさの設定は掛けない（絵の一部なので）。
func _paint_key_text(on: RID, part: GlyphMap.Part, middle: Vector2, box: Vector2, color: Color) -> void:
	var font := UiStyle.get_font()
	var text_size := roundi(box.y * KEY_TEXT.get(part.id, 0.44))
	var wide := font.get_string_size(part.text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var room := box.x - box.y * 0.32
	if wide > room:
		text_size = floori(text_size * room / wide)
		wide = font.get_string_size(part.text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var y := middle.y + box.y * 0.47 + (font.get_ascent(text_size) - font.get_descent(text_size)) * 0.5
	font.draw_string(on, Vector2(middle.x - wide * 0.5, y), part.text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, UiStyle.TEXT * color)


func _paint_plus(on: RID, middle: Vector2, height: float, color: Color) -> void:
	var font := UiStyle.get_font()
	var text_size := roundi(height * 0.6)
	var wide := font.get_string_size("+", HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var from := middle + Vector2(-wide * 0.5, (font.get_ascent(text_size) - font.get_descent(text_size)) * 0.5)
	font.draw_string_outline(on, from, "+", HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, UiStyle.OUTLINE * 2, UiStyle.PANEL * color)
	font.draw_string(on, from, "+", HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, UiStyle.TEXT * color)


func _get_part_width(part: GlyphMap.Part, height: float) -> float:
	var texture := part.get_texture()
	return height * texture.get_width() / texture.get_height()


func _get_gap(height: float) -> float:
	return height * (0.08 if GlyphMap.GROUPS.has(action) else PLUS_WIDTH)
