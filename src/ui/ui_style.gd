class_name UiStyle
extends RefCounted
## 画面の色・書体・描き方の共通の決まり（docs/design/ui.md 1・2 章）。暖色の橙と赤は使わない。

const TEXT := Color("e6eae4")
const TEXT_WEAK := Color("a9b5b4")
const DISABLED := Color("7d8a8c")
const ROPE := Color("d9bc82")
const RULE := Color("5e6f73")
const HEALTH := Color("dde3dc")
const LOST := Color("4e8c98")
const STAMINA := Color("7fb59e")
const RESONANCE := Color("a9e4f0")
const PANEL := Color("0a151c")

const SIZE_HEADING := 44
const SIZE_ITEM := 34
const SIZE_BODY := 30
const SIZE_NUMBER := 36
const SIZE_NOTE := 24
const DESIGN := Vector2(1920, 1080)  ## 座標の元になる画面
const OUTLINE := 3  ## 景色に直接のせる文字の縁取り px

## 文字の大きさの倍率。設定のキーがまだ無いので、いつも 1（INP-2 が決まったら、ここへ入れる）。
static var text_scale: float = 1.0
static var _font: SystemFont


static func get_font() -> SystemFont:
	if _font == null:
		_font = SystemFont.new()
		_font.font_names = PackedStringArray(["Yu Mincho", "MS Mincho"])
		_font.font_weight = 600
	return _font


static func get_size(size: int) -> int:
	return roundi(size * text_scale)


static func get_text_width(text: String, size: int) -> float:
	return get_font().get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, get_size(size)).x


## 縁取りつきの 1 行。at は、文字の左・中央・右の端と、上下の中央。
static func draw_text(on: CanvasItem, text: String, at: Vector2, size: int, color: Color,
		align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var font := get_font()
	var real := get_size(size)
	var share := 0.0 if align == HORIZONTAL_ALIGNMENT_LEFT else 0.5 if align == HORIZONTAL_ALIGNMENT_CENTER else 1.0
	var from := at + Vector2(-get_text_width(text, size) * share, (font.get_ascent(real) - font.get_descent(real)) * 0.5)
	on.draw_string_outline(font, from, text, HORIZONTAL_ALIGNMENT_LEFT, -1, real, OUTLINE * 2, Color(PANEL, color.a))
	on.draw_string(font, from, text, HORIZONTAL_ALIGNMENT_LEFT, -1, real, color)


## 左右の端が fade px かけて消える、暗い帯。
static func draw_band(on: CanvasItem, rect: Rect2, alpha: float = 0.6, fade: float = 24.0) -> void:
	var solid := Color(PANEL, alpha)
	var clear := Color(PANEL, 0.0)
	fade = minf(fade, rect.size.x * 0.5)
	var xs: Array[float] = [rect.position.x, rect.position.x + fade, rect.end.x - fade, rect.end.x]
	var colors: Array[Color] = [clear, solid, solid, clear]
	for i: int in 3:
		if xs[i + 1] - xs[i] < 0.5:
			continue
		on.draw_polygon(
				PackedVector2Array([Vector2(xs[i], rect.position.y), Vector2(xs[i + 1], rect.position.y),
						Vector2(xs[i + 1], rect.end.y), Vector2(xs[i], rect.end.y)]),
				PackedColorArray([colors[i], colors[i + 1], colors[i + 1], colors[i]]))


## 設計の座標（1920×1080）で置く。画面の比率が違っても、anchor（0〜1）の側からの距離を保つ。
static func place(control: Control, rect: Rect2, anchor: Vector2) -> void:
	control.anchor_left = anchor.x
	control.anchor_right = anchor.x
	control.anchor_top = anchor.y
	control.anchor_bottom = anchor.y
	var from := rect.position - DESIGN * anchor
	control.offset_left = from.x
	control.offset_top = from.y
	control.offset_right = from.x + rect.size.x
	control.offset_bottom = from.y + rect.size.y
