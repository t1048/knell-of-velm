class_name DisconnectedScreen
extends UiScreen
## コントローラーが外れた知らせ（docs/design/ui.md 6.12）。どの画面と暗転の上にも出る。
## つないだコントローラーのどれかのボタンか、キーボード・マウスの決定で answered を出す。閉じるのは UiRoot。
## つなぎ直すと、文と絵が「つながりました」に替わる。勝手には戻らない（手が離れたまま動き出さないように）。

signal answered

const PANEL := Rect2(480, 360, 960, 360)
const LOST: Array[StringName] = [&"pad_lost_title", &"pad_lost_retry", &"pad_lost_keyboard"]
const BACK: Array[StringName] = [&"pad_back_title", &"pad_back_retry", &"pad_lost_keyboard"]

var _done: bool = false
var _back: bool = false  ## 出ている間に、つなぎ直した


func open(params: Dictionary) -> void:
	super(params)
	mouse_filter = Control.MOUSE_FILTER_STOP
	resized.connect(queue_redraw)
	Input.joy_connection_changed.connect(_on_joy_connection_changed)


func _input(event: InputEvent) -> void:
	if _done:  # 消える途中
		return
	var by_pad := event is InputEventJoypadButton and event.is_pressed()
	var by_keys := not event is InputEventJoypadMotion and event.is_action_pressed(&"ui_accept")
	get_viewport().set_input_as_handled()  # 下の画面には渡さない
	if by_pad or by_keys:
		_done = true
		answered.emit()


func _on_joy_connection_changed(_pad: int, connected: bool) -> void:
	_back = connected or (_back and not Input.get_connected_joypads().is_empty())
	queue_redraw()


func _draw() -> void:
	var lines := BACK if _back else LOST
	draw_rect(Rect2(Vector2.ZERO, size), Color(UiStyle.PANEL, 0.6))
	draw_set_transform((size - UiStyle.DESIGN) * 0.5)
	var panel := PANEL.grow_side(SIDE_BOTTOM, (UiStyle.text_scale - 1.0) * 120.0)  # 文字が大きければ下へ伸ばす
	draw_rect(panel, Color(UiStyle.PANEL, 0.92))
	draw_line(PANEL.position, Vector2(PANEL.end.x, PANEL.position.y), UiStyle.ROPE, 4.0)
	_draw_pad(Vector2(960, 474))
	for i: int in lines.size():
		UiStyle.draw_text(self, DataDB.get_text(lines[i]), Vector2(960, 575 + i * 46 * UiStyle.text_scale),
				UiStyle.SIZE_ITEM if i == 0 else UiStyle.SIZE_BODY, UiStyle.TEXT if i == 0 else UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_CENTER)


## 綱の切れたコントローラー。つなぎ直したら、綱も 1 本に戻る。
func _draw_pad(at: Vector2) -> void:
	var half: PackedVector2Array = [Vector2(0, -26), Vector2(34, -30), Vector2(56, -20), Vector2(72, 22), Vector2(66, 42),
			Vector2(52, 42), Vector2(34, 20), Vector2(0, 20)]
	var body := PackedVector2Array()
	for point: Vector2 in half:
		body.append(at + point)
	for i: int in range(half.size() - 1, -1, -1):
		body.append(at + half[i] * Vector2(-1, 1))
	draw_polyline(body, UiStyle.TEXT, 4.0, true)
	for side: float in [-1.0, 1.0]:
		draw_circle(at + Vector2(side * 34.0, -6.0), 8.0, UiStyle.TEXT, false, 3.0, true)
	if _back:
		draw_line(at + Vector2(0, -112), at + Vector2(0, -28), UiStyle.ROPE, 4.0, true)
		return
	draw_polyline(PackedVector2Array([at + Vector2(0, -28), at + Vector2(0, -40), at + Vector2(-7, -46)]), UiStyle.ROPE, 4.0, true)
	draw_polyline(PackedVector2Array([at + Vector2(0, -112), at + Vector2(0, -66), at + Vector2(7, -60)]), UiStyle.ROPE, 4.0, true)
