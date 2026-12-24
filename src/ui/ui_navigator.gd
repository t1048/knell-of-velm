class_name UiNavigator
extends RefCounted
## 十字キー・左スティック・矢印・WASD を、画面の中の「1 歩」に直す（docs/design/ui.md 4 章）。UiRoot が使う。
## 押した瞬間に 1 歩、押し続けると FIRST 秒後から NEXT 秒おきに 1 歩。スティックの揺れでは二度動かない。

const FIRST := 0.40
const NEXT := 0.10
const TILT_ON := 0.5  ## スティックをこれ以上倒したら 1 歩
const TILT_OFF := 0.35  ## これより戻すまで、同じ向きに倒したままとみなす
const TURN := 1.4  ## 横にこの倍だけ大きく倒れたら、向きが変わったとみなす
const ACTIONS: Dictionary[StringName, Vector2i] = {
	&"ui_up": Vector2i.UP, &"ui_down": Vector2i.DOWN, &"ui_left": Vector2i.LEFT, &"ui_right": Vector2i.RIGHT,
}

var held: float = 0.0  ## 今の向きへ押し続けている秒

var _way := Vector2i.ZERO
var _action: StringName  ## _way を押しているアクション。空ならスティック
var _stick := Vector2i.ZERO  ## スティックの今の向き
var _next: float = 0.0


## 入力 1 つを渡す。動くなら 1 歩の向き、動かないなら ZERO。
func feed(event: InputEvent) -> Vector2i:
	if event is InputEventJoypadMotion:
		return _feed_stick(event as InputEventJoypadMotion)
	for action: StringName in ACTIONS:
		if event.is_action_pressed(action):
			return _begin(ACTIONS[action], action)
		if event.is_action_released(action) and action == _action:
			reset()
	return Vector2i.ZERO


## 毎フレーム 1 回。押し続けている間の 1 歩を返す。
func tick(delta: float) -> Vector2i:
	if _way == Vector2i.ZERO:
		return Vector2i.ZERO
	if _action != &"" and not Input.is_action_pressed(_action):
		reset()
		return Vector2i.ZERO
	held += delta
	if held < _next:
		return Vector2i.ZERO
	_next = maxf(_next + NEXT, held + NEXT * 0.5)  # 1 フレームが長くても、まとめて動かない
	return _way


## 画面が替わったとき。押したままの向きは、離して押し直すまで動かない。
func reset() -> void:
	_way = Vector2i.ZERO
	_action = &""
	held = 0.0


func _begin(way: Vector2i, action: StringName) -> Vector2i:
	_way = way
	_action = action
	_next = FIRST
	held = 0.0
	return way


func _feed_stick(event: InputEventJoypadMotion) -> Vector2i:
	if event.axis != JOY_AXIS_LEFT_X and event.axis != JOY_AXIS_LEFT_Y:
		return Vector2i.ZERO
	var now := _read_stick(Vector2(
			Input.get_joy_axis(event.device, JOY_AXIS_LEFT_X), Input.get_joy_axis(event.device, JOY_AXIS_LEFT_Y)))
	if now == _stick:
		return Vector2i.ZERO
	_stick = now
	if now != Vector2i.ZERO:
		return _begin(now, &"")
	if _action == &"":
		reset()
	return Vector2i.ZERO


func _read_stick(tilt: Vector2) -> Vector2i:
	if _stick != Vector2i.ZERO:
		var along := tilt.dot(Vector2(_stick))
		var across := absf(tilt.dot(Vector2(_stick.y, _stick.x)))
		if along >= TILT_OFF and across <= along * TURN:
			return _stick
	if maxf(absf(tilt.x), absf(tilt.y)) < TILT_ON:
		return Vector2i.ZERO
	if absf(tilt.x) > absf(tilt.y):
		return Vector2i(int(signf(tilt.x)), 0)
	return Vector2i(0, int(signf(tilt.y)))
