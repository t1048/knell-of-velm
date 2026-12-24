class_name ScrollText
extends Control
## 枠より長くてもよい文（記録・所持品の説明）。はみ出すぶんは scroll で送る。右の端に、今の場所を示す細い線を出す。
## 送る操作は、画面の on_scroll と on_move から渡す（手本 src/ui/message/note_screen.gd）。

const SPEED := 14.0  ## 目で追える速さ。1 秒に、残りをこの倍で詰める
const BAR := 24.0  ## 右の線のために空ける幅 px

var _label: GlyphLabel
var _line: float
var _at: float = 0.0  ## 今の位置 px
var _to: float = 0.0


func _init(size_px: int = UiStyle.SIZE_BODY, line_px: float = 42.0) -> void:
	_line = line_px
	_label = GlyphLabel.new(size_px, line_px)
	_label.fit_content = true
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_label)
	resized.connect(func() -> void: _label.size = Vector2(size.x - BAR, 0.0))


func set_text(text: String) -> void:
	_label.set_glyph_text(text)
	_at = 0.0
	_to = 0.0


## 行の数。正が下。
func scroll(lines: float) -> void:
	_to = clampf(_to + lines * _line * UiStyle.text_scale, 0.0, get_overflow())


## 枠に入り切らない高さ px。0 なら、送らなくてよい。
func get_overflow() -> float:
	return maxf(_label.get_content_height() - size.y, 0.0)


func _process(delta: float) -> void:
	_at = lerpf(_at, minf(_to, get_overflow()), minf(SPEED * delta, 1.0))
	_label.position.y = -roundf(_at)
	queue_redraw()


func _draw() -> void:
	var over := get_overflow()
	if over <= 0.0:
		return
	var x := size.x - 4.0
	var share := size.y / (size.y + over)
	var top := (size.y - size.y * share) * _at / over
	draw_line(Vector2(x, 0.0), Vector2(x, size.y), UiStyle.RULE, 2.0)
	draw_line(Vector2(x, top), Vector2(x, top + size.y * share), UiStyle.ROPE, 6.0)
