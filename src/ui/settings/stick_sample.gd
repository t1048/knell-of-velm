class_name StickSample
extends Control
## スティックの遊びを合わせる見本。左右のスティックの今の傾きを点で出す。内側の円から出ると、点が明るくなり、遊びでも動く。

const RADIUS := 96.0
const AXES: Array[Vector2i] = [Vector2i(JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y), Vector2i(JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y)]


func _process(_delta: float) -> void:
	if is_visible_in_tree():
		queue_redraw()


func _draw() -> void:
	var dead := float(Settings.get_value(&"input/stick_deadzone"))
	var pad := InputDevice.get_pad()
	for index: int in AXES.size():
		var middle := Vector2(size.x * (0.25 + 0.5 * index), size.y * 0.5)
		draw_circle(middle, RADIUS, UiStyle.RULE, false, 3.0, true)
		draw_circle(middle, RADIUS * dead, Color(UiStyle.ROPE, 0.25))
		draw_circle(middle, RADIUS * dead, UiStyle.ROPE, false, 2.0, true)
		if pad == InputDevice.NO_PAD:
			continue
		var tilt := Vector2(Input.get_joy_axis(pad, AXES[index].x), Input.get_joy_axis(pad, AXES[index].y)).limit_length()
		draw_circle(middle + tilt * RADIUS, 8.0, UiStyle.TEXT if tilt.length() > dead else UiStyle.RULE)
