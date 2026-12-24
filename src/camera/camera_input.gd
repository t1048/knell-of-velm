class_name CameraInput
extends Node
## 視点の入力: 右スティック・マウス・ロックオンのボタンと、左右へ弾く操作（combat.md 10 章）。CameraRig の子。
## 遊び・感度・反転は Settings から読む。遊んでいる間（Game.Mode.PLAYING）だけ受ける。

@export var capture_mouse: bool = true  ## 遊んでいる間、マウスの矢印を消して画面に留める

var _active: bool = false
var _moved: Vector2  ## 前の sample から後のマウスの移動 px
var _mouse: Vector2
var _stick: Vector2
var _rate: Vector2  ## 今の回る速さ。倒し切ったときを 1 とする
var _toggled: bool = false
var _flick: int = 0
var _ready_to_flick: bool = false
var _since_flick: float = 0.0
var _trail: Array[Vector2] = []  ## 弾く操作のための、最近のマウスの移動。x = 横 px、y = 経った秒

@onready var _tuning := DataDB.get_camera()


func _ready() -> void:
	Game.mode_changed.connect(_on_mode_changed)
	_on_mode_changed(Game.get_mode())


func _input(event: InputEvent) -> void:
	if _active and event is InputEventMouseMotion:
		# relative は画面の拡大率が掛かっている。画面の大きさで感度が変わらないよう、元の px を使う。
		_moved += (event as InputEventMouseMotion).screen_relative


## 描画のフレームごとに 1 回。
func sample(delta: float) -> void:
	_mouse = _moved
	_moved = Vector2.ZERO
	_stick = Vector2.ZERO
	_toggled = false
	_flick = 0
	if not _active:
		_rate = Vector2.ZERO
		return
	_stick = Input.get_vector(&"look_left", &"look_right", &"look_up", &"look_down",
			float(Settings.get_value(&"input/stick_deadzone")))
	var wanted := _stick.normalized() * pow(_stick.length(), _tuning.stick_curve)
	var ramp := _tuning.stick_ramp.x if wanted.length() >= _rate.length() else _tuning.stick_ramp.y
	_rate = _rate.move_toward(wanted, delta / maxf(ramp, 0.001))
	_toggled = Input.is_action_just_pressed(&"lock_on")
	_sample_flick(delta)


## 視点に触っているか。
func is_looking() -> bool:
	return _stick != Vector2.ZERO or _mouse != Vector2.ZERO


## このフレームで回す角度（度）。x は左が正、y は見上げるほうが正。
func get_look(delta: float) -> Vector2:
	var look := _rate * _tuning.stick_speed * delta * float(Settings.get_value(&"input/pad_sensitivity"))
	look += _mouse * _tuning.mouse_speed * float(Settings.get_value(&"input/mouse_sensitivity"))
	if Settings.get_value(&"input/invert_x"):
		look.x = -look.x
	if Settings.get_value(&"input/invert_y"):
		look.y = -look.y
	return -look


## ロックオンのボタンを、このフレームで押したか。
func is_lock_pressed() -> bool:
	return _toggled


## 弾いた向き。-1 左、+1 右、0 なし。1 回弾くと、戻すまで次は出ない。
func get_flick() -> int:
	return _flick


func _sample_flick(delta: float) -> void:
	_since_flick += delta
	for index: int in _trail.size():
		_trail[index].y += delta
	while not _trail.is_empty() and _trail[0].y >= _tuning.lock_mouse_time:
		_trail.pop_front()
	if _mouse.x != 0.0:
		_trail.append(Vector2(_mouse.x, 0.0))
	var swipe := 0.0
	for part: Vector2 in _trail:
		swipe += part.x
	var tilt := Input.get_action_raw_strength(&"lock_right") - Input.get_action_raw_strength(&"lock_left")
	if absf(tilt) < _tuning.lock_stick.x and absf(swipe) < _tuning.lock_mouse.x:
		_ready_to_flick = true
	elif absf(tilt) >= _tuning.lock_stick.y or absf(swipe) >= _tuning.lock_mouse.y:
		if _ready_to_flick and _since_flick >= _tuning.lock_switch_interval:
			_flick = signi(roundi(signf(tilt if absf(tilt) >= _tuning.lock_stick.y else swipe)))
			_since_flick = 0.0
		_ready_to_flick = false


func _on_mode_changed(mode: Game.Mode) -> void:
	_active = mode == Game.Mode.PLAYING
	_moved = Vector2.ZERO
	_trail.clear()
	if not capture_mouse:
		return
	if _active:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif mode in [Game.Mode.DEAD, Game.Mode.LOADING, Game.Mode.SCRIPTED]:
		Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN  # 画面が開けば UiRoot が出す
	else:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
