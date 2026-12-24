class_name HudEchoes
extends HudPart
## 右上の残響。数え上がり、増えた分を横に出す。死んで落とすと、数が沈んで消える（docs/design/ui.md 5.2）。

const RECT := Rect2(1584, 54, 240, 56)
const COUNT_TIME := 0.6
const GAIN_TIME := 1.5
const ECHO_HOLD := 4.0
const SINK_TIME := 0.9
const SINK_DEPTH := 26.0

var _total: int = 0
var _shown: float = 0.0
var _speed: float = 0.0
var _gain: int = 0
var _gain_left: float = 0.0
var _sink: float = 0.0
var _sunk: int = 0  ## 沈んでいく数


func set_total(total: int) -> void:
	_total = total
	_shown = total


func change(total: int, delta: int, dropped: bool) -> void:
	bump(ECHO_HOLD)
	if dropped:
		_sink = SINK_TIME
		_sunk = roundi(_shown)
		_gain_left = 0.0
		set_total(total)
		return
	if delta > 0:
		_gain = delta + (_gain if _gain_left > 0.0 else 0)
		_gain_left = GAIN_TIME
	_total = total
	_speed = absf(total - _shown) / COUNT_TIME


func is_sinking() -> bool:
	return _sink > 0.0


func advance(delta: float) -> void:
	_shown = move_toward(_shown, _total, _speed * delta)
	_gain_left = maxf(_gain_left - delta, 0.0)
	_sink = maxf(_sink - delta, 0.0)


func _get_look() -> Array:
	return [roundi(_shown), _gain, _gain_left, _sink, _sunk]


func _draw() -> void:
	var depth := 1.0 - _sink / SINK_TIME if _sink > 0.0 else 0.0
	var color := Color(UiStyle.TEXT, 1.0 - depth)
	var text := _format(_sunk if _sink > 0.0 else roundi(_shown))
	var at := Vector2(RECT.size.x, 28.0 + depth * SINK_DEPTH)
	var wide := UiStyle.get_text_width(text, UiStyle.SIZE_NUMBER)
	UiStyle.draw_band(self, Rect2(RECT.size.x - wide - 84.0, 4.0, wide + 108.0, 48.0), 0.6 * (1.0 - depth))
	UiStyle.draw_text(self, text, at, UiStyle.SIZE_NUMBER, color, HORIZONTAL_ALIGNMENT_RIGHT)
	var left := RECT.size.x - wide - 52.0
	for row: int in 2:
		var wave := PackedVector2Array()
		for i: int in 17:
			wave.append(Vector2(left + i * 2.25, 22.0 + row * 12.0 + sin(i / 16.0 * TAU) * 4.0))
		draw_polyline(wave, color, 3.0, true)
	if _gain_left > 0.0:
		UiStyle.draw_text(self, "+" + _format(_gain), Vector2(left - 20.0, 28.0), UiStyle.SIZE_BODY,
				Color(UiStyle.RESONANCE, minf(_gain_left / 0.3, 1.0)), HORIZONTAL_ALIGNMENT_RIGHT)


## 3 桁ごとに「,」。
func _format(value: int) -> String:
	var text := str(value)
	for at: int in range(text.length() - 3, 0, -3):
		text = text.insert(at, ",")
	return text
