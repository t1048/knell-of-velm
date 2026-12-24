class_name SkipHint
extends Control
## 演出を飛ばす印「（絵）長押しで飛ばす」（docs/design/ui.md 6.13 と同じ約束）。何か押すと 3 秒出て、決定の長押しで輪が満ちる。
## 演出を流す側が UiRoot の子に置き、終わったら消す。ポーズの画面とは重ならない（演出の間は開かない）。

signal skipped

const RECT := Rect2(1500, 964, 300, 56)
const ACTION := &"ui_accept"
const STAY := 3.0
const FADE := 0.15
const HOLD := 0.8  ## 長押しの秒。ボスの演出
const RADIUS := 26.0
const GLYPH := 36.0

var hold_seconds: float = HOLD  ## 結末は 1.0
var _stay: float = 0.0
var _hold: float = 0.0
var _ready_to_hold: bool = false  ## 霧に触れたときの押しっぱなしを、長押しに数えない
var _icon := GlyphIcon.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0
	UiStyle.place(self, RECT, Vector2(1.0, 1.0))
	_icon.action = ACTION
	_icon.glyph_height = GLYPH
	_icon.position = Vector2(RADIUS + 4.0, (RECT.size.y - GLYPH) * 0.5)
	add_child(_icon)


func _input(event: InputEvent) -> void:
	if event.is_pressed() and not event.is_echo():
		_stay = STAY


func _process(delta: float) -> void:
	var down := Input.is_action_pressed(ACTION)
	_ready_to_hold = _ready_to_hold or not down
	_hold = _hold + delta if down and _ready_to_hold else 0.0
	_stay = maxf(_stay - delta, 0.0) if _hold <= 0.0 else STAY
	modulate.a = move_toward(modulate.a, 1.0 if _stay > 0.0 else 0.0, delta / FADE)
	queue_redraw()
	if _hold >= hold_seconds:
		set_process(false)
		skipped.emit()


func _draw() -> void:
	var middle := Vector2(RADIUS + 4.0, RECT.size.y * 0.5)
	var from := middle.x + maxf(RADIUS, _icon.get_glyph_width() * 0.5) + 14.0  # キーボードの絵は輪より広い
	var text := DataDB.get_text(&"ending_skip")
	UiStyle.draw_band(self, Rect2(-24.0, 0.0, from + UiStyle.get_text_width(text, UiStyle.SIZE_NOTE) + 48.0, RECT.size.y))
	draw_arc(middle, RADIUS, 0.0, TAU, 40, UiStyle.RULE, 3.0, true)
	if _hold > 0.0:
		draw_arc(middle, RADIUS, -PI * 0.5, -PI * 0.5 + TAU * minf(_hold / hold_seconds, 1.0), 40, UiStyle.TEXT, 4.0, true)
	UiStyle.draw_text(self, text, Vector2(from, RECT.size.y * 0.5), UiStyle.SIZE_NOTE, UiStyle.TEXT)
