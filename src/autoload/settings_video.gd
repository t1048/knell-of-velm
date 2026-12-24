class_name SettingsVideo
extends Node
## 画面の設定を、窓と描画へ移す。Settings の子。画質（video/quality）は LevelQuality が受け持つ。
## 明るさは、描き終えた絵の明るさ（Environment の adjustment）で変える。空気は区域ごとに新しく作られるので、替わるたびに入れ直す。

var _brightness: float = 1.0
var _air: Environment  ## 遊びの世界の、今の空気
var _others: Array[WeakRef] = []  ## 自分の世界を持つ絵（題の背景、明るさの見本）の空気
var _speed := FpsLabel.new()


func _init() -> void:
	name = "Video"
	process_priority = 1000  # 同じフレームで空気が替わった後に動く


func _ready() -> void:
	add_child(_speed)


func _process(_delta: float) -> void:
	var now := get_tree().root.find_world_3d().environment
	if now != _air:
		_air = now
		_light(now)


## 起動のとき。窓と垂直同期は、始めの値と違うときだけ触る（起動の引数 --disable-vsync などを消さない）。
func start(values: Dictionary[StringName, Variant]) -> void:
	for key: StringName in values:
		if (key == &"video/window_mode" and values[key] == "windowed") or (key == &"video/vsync" and values[key]):
			continue
		apply(key, values[key])


func apply(key: StringName, value: Variant) -> void:
	var has_window := DisplayServer.get_name() != "headless"
	match key:
		&"video/window_mode":
			if has_window:
				get_window().mode = Window.MODE_FULLSCREEN if value == "fullscreen" else Window.MODE_WINDOWED
		&"video/vsync":
			if has_window:
				DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if value else DisplayServer.VSYNC_DISABLED)
		&"video/render_scale":
			get_tree().root.scaling_3d_scale = value
		&"video/brightness":
			_brightness = value
			_light(_air)
			for other: WeakRef in _others:
				_light(other.get_ref() as Environment)
		&"video/text_scale":
			UiStyle.text_scale = value
		&"video/show_fps":
			_speed.visible = value


## 遊びの世界とは別の世界の空気にも、明るさを効かせる。
func follow(air: Environment) -> void:
	_others = _others.filter(func(other: WeakRef) -> bool: return other.get_ref() != null)
	_others.append(weakref(air))
	_light(air)


func _light(air: Environment) -> void:
	if air != null:
		air.adjustment_enabled = _brightness != 1.0
		air.adjustment_brightness = _brightness
