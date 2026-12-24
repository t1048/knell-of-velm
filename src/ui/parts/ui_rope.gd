class_name UiRope
extends Control
## 縦の綱と、選んでいる項目の高さまで滑る小さな鐘（docs/design/ui.md 1 章）。
## page に置くと、同じ画面で選んだ項目を自分で追う。自分の高さの外の項目（下のボタンなど）は追わない。

const BELL := 44.0  ## 鐘の高さ px
const SLIDE := 0.12
const SWING_SECONDS := 0.7
const SWING := 16.0  ## 度

var _screen: UiScreen
var _y: float = -1.0
var _speed: float = 0.0
var _wanted: float = -1.0
var _swing: float = 0.0
var _drawn: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var node := get_parent()
	while node != null and not node is UiScreen:
		node = node.get_parent()
	_screen = node as UiScreen


func _process(delta: float) -> void:
	var item := _screen.get_selected() if _screen != null else null
	if item != null:
		var y := item.global_position.y + item.get_bell_y() - global_position.y
		if y >= 0.0 and y <= size.y and not is_equal_approx(y, _wanted):
			if _y < 0.0:
				_y = y
			_wanted = y
			_speed = absf(y - _y) / SLIDE
			_swing = SWING_SECONDS
	_y = move_toward(_y, _wanted, _speed * delta)
	_swing = maxf(_swing - delta, 0.0)
	var look := [_y, _swing, size]
	if look != _drawn:
		_drawn = look
		queue_redraw()


func _draw() -> void:
	var x := size.x * 0.5
	draw_line(Vector2(x, 0), Vector2(x, size.y), Color(UiStyle.PANEL, 0.7), 8.0)
	draw_line(Vector2(x, 0), Vector2(x, size.y), UiStyle.ROPE, 4.0)
	if _y < 0.0:
		return
	var left := _swing / SWING_SECONDS
	var angle := SWING * left * sin((1.0 - left) * TAU * 1.5)
	UiShapes.draw_bell(self, Vector2(x, _y - BELL * 0.5), BELL, UiStyle.ROPE, UiStyle.PANEL, angle)
