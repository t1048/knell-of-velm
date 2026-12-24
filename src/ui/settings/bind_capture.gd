class_name BindCapture
extends Control
## 「押してください」の板（docs/design/ui.md 6.4）。次に押された物を 1 つ受け取る。出ている間の入力は、下へ渡さない。
## 何も押さずに SECONDS が過ぎるか、もう片方の機器を触ると、元のまま終わる。

signal finished(event: InputEvent)  ## 元のままなら null

const SECONDS := 5.0
const PULL := 0.6  ## 引き金をこれ以上引いたら、押したとみなす
const TILT := 0.8  ## スティックをこれ以上倒したら、使えないと知らせる
const BOARD := Vector2(800, 340)

var _action: StringName
var _pad: bool
var _left: float = SECONDS
var _note: StringName = &"bind_wait"
var _modifier: InputEvent  ## 押したままの Shift など。離せばそれだけ、ほかと一緒に押せば組み合わせになる
var _done: bool = false


func _init(action: StringName, pad: bool) -> void:
	_action = action
	_pad = pad
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(delta: float) -> void:
	_left -= delta
	queue_redraw()
	if _left <= 0.0:
		_finish(null)


func _input(event: InputEvent) -> void:
	if _done:
		return
	get_viewport().set_input_as_handled()
	if event is InputEventMouseMotion or event.is_echo():
		return
	if event is InputEventJoypadMotion:
		var motion := event as InputEventJoypadMotion
		if motion.axis in InputBindings.TRIGGERS:
			if motion.axis_value >= PULL:
				_take(event)
		elif _pad and absf(motion.axis_value) >= TILT and _note != &"bind_no_stick":
			_refuse(&"bind_no_stick")
	elif InputBindings.is_modifier(event) and not _pad:
		if event.is_pressed():
			_modifier = event
		elif _modifier != null and InputBindings.make_clean(event).is_match(InputBindings.make_clean(_modifier)):
			_take(event)
	elif event.is_pressed():
		_take(event)


func _take(event: InputEvent) -> void:
	_modifier = null
	if InputBindings.is_pad(event) != _pad:
		_finish(null)
		return
	var refusal := InputBindings.get_refusal(_action, event)
	if refusal == &"":
		_finish(InputBindings.make_clean(event))
	else:
		_refuse(refusal)


func _refuse(why: StringName) -> void:
	_note = why
	_left = SECONDS
	AudioManager.play_ui(&"ui_denied")


func _finish(event: InputEvent) -> void:
	if _done:
		return
	_done = true
	queue_free()
	finished.emit(event)


func _draw() -> void:
	draw_rect(Rect2(-size, size * 3.0), Color(UiStyle.PANEL, 0.6))
	var rect := Rect2((size - BOARD) * 0.5, BOARD)
	UiShapes.draw_board(self, rect)
	var middle := rect.get_center().x
	var side := DataDB.get_text(&"bind_pad" if _pad else &"bind_key")
	UiStyle.draw_text(self, side, Vector2(middle, rect.position.y + 48), UiStyle.SIZE_NOTE, UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_CENTER)
	UiStyle.draw_text(self, DataDB.get_text("act_" + _action), Vector2(middle, rect.position.y + 108), UiStyle.SIZE_ITEM, UiStyle.TEXT,
			HORIZONTAL_ALIGNMENT_CENTER)
	UiStyle.draw_text(self, DataDB.get_text(&"bind_press"), Vector2(middle, rect.position.y + 174), UiStyle.SIZE_HEADING, UiStyle.ROPE,
			HORIZONTAL_ALIGNMENT_CENTER)
	UiStyle.draw_text(self, DataDB.get_text(_note), Vector2(middle, rect.position.y + 244), UiStyle.SIZE_NOTE, UiStyle.TEXT,
			HORIZONTAL_ALIGNMENT_CENTER)
	var half := 240.0 * clampf(_left / SECONDS, 0.0, 1.0)  # 残りの時間。両側から縮む
	draw_line(Vector2(middle - half, rect.end.y - 44), Vector2(middle + half, rect.end.y - 44), UiStyle.ROPE, 4.0)
