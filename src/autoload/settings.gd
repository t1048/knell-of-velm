extends Node
## 設定の保持・保存・適用（architecture.md 5.6）。user://settings.cfg。セーブ枠とは別。
# STUB: INP-2 … 今は値を持つだけ。保存せず、画面・音・入力へ適用しない。

signal changed(key: StringName)

const DEFAULTS: Dictionary[StringName, Variant] = {
	&"video/window_mode": "windowed",
	&"video/render_scale": 0.77,  # 0.5〜1.0。FSR
	&"video/quality": "medium",  # low・medium・high
	&"video/vsync": true,
	&"video/brightness": 1.0,
	&"audio/master": 1.0,
	&"audio/music": 1.0,
	&"audio/sfx": 1.0,
	&"audio/ambience": 1.0,
	&"input/stick_deadzone": 0.18,
	&"input/pad_sensitivity": 1.0,
	&"input/mouse_sensitivity": 1.0,
	&"input/invert_y": false,
	&"input/invert_x": false,
	&"input/vibration": 1.0,  # 0〜1
	&"input/bindings": {},
	&"game/camera_shake": 1.0,  # 0〜1
}

var _values: Dictionary[StringName, Variant] = DEFAULTS.duplicate(true)


## 知らないキーは null。
func get_value(key: StringName) -> Variant:
	return _values.get(key)


## 知らないキーは無視する。
func set_value(key: StringName, value: Variant) -> void:
	if DEFAULTS.has(key) and _values[key] != value:
		_values[key] = value
		changed.emit(key)


## section は &"video" &"audio" &"input" &"game"。
func reset_section(section: StringName) -> void:
	var defaults := DEFAULTS.duplicate(true)
	for key: StringName in defaults:
		if key.begins_with(section + "/"):
			set_value(key, defaults[key])


func save() -> void:
	pass
