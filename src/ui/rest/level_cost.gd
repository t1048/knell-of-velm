class_name LevelCost
extends Control
## 能力を高める費用（docs/design/ui.md 6.6）: レベル、要る残響、持っている残響、次の 1 つに要る残響と足りない分。

const LINE := 48.0
const VALUE_X := 520.0  ## 文字 1.3 倍で「→ 19,590」が矢印に接しない所。上の能力の「今」の数とそろう
const SHORT_X := 744.0
const DENY := 0.35

var _level: int = 1
var _steps: int = 0
var _spent: int = 0
var _have: int = 0
var _next: int = 0  ## 次の 1 つの費用。もう上げられる能力が無ければ 0
var _deny: float = 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func show_cost(level: int, steps: int, spent: int, have: int, next: int) -> void:
	_level = level
	_steps = steps
	_spent = spent
	_have = have
	_next = next
	queue_redraw()


## 足りなくて上げられなかった。足りない数が左右に震える。
func deny() -> void:
	_deny = DENY


func _process(delta: float) -> void:
	if _deny > 0.0:
		_deny = maxf(_deny - delta, 0.0)
		queue_redraw()


func _draw() -> void:
	var planned := _steps > 0
	_draw_line(0, &"value_level", str(_level), str(_level + _steps) if planned else "", UiStyle.RESONANCE)
	_draw_line(1, &"cost_need", UiStyle.format_number(_spent), "", UiStyle.TEXT)
	_draw_line(2, &"cost_have", UiStyle.format_number(_have), UiStyle.format_number(_have - _spent) if planned else "", UiStyle.TEXT)
	if _next <= 0:
		return
	_draw_line(3, &"level_next", UiStyle.format_number(_next), "", UiStyle.TEXT)
	var short := _next - (_have - _spent)
	if short > 0:
		var shake := sin(_deny * 60.0) * 8.0 * _deny / DENY
		var text := DataDB.get_text(&"cost_short").format({"n": UiStyle.format_number(short)})
		UiStyle.draw_text(self, text, Vector2(SHORT_X + shake, _get_y(3)), UiStyle.SIZE_BODY, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_RIGHT)


func _draw_line(index: int, key: StringName, now: String, next: String, strong: Color) -> void:
	var y := _get_y(index)
	UiStyle.draw_text(self, DataDB.get_text(key), Vector2(0.0, y), UiStyle.SIZE_BODY, UiStyle.TEXT_WEAK)
	UiStyle.draw_text(self, now, Vector2(VALUE_X, y), UiStyle.SIZE_NUMBER, UiStyle.TEXT if next == "" else UiStyle.TEXT_WEAK,
			HORIZONTAL_ALIGNMENT_RIGHT)
	if next != "":
		LevelValues.draw_arrow(self, Vector2(VALUE_X + 34.0, y), UiStyle.TEXT_WEAK)
		UiStyle.draw_text(self, next, Vector2(SHORT_X, y), UiStyle.SIZE_NUMBER, strong, HORIZONTAL_ALIGNMENT_RIGHT)


func _get_y(index: int) -> float:
	return LINE * (index + 0.5)
