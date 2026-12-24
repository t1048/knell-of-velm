extends Node
## 設定の保持・保存・適用（architecture.md 5.6）。user://settings.cfg。セーブ枠とは別。
## 値を変えると、その場で効く（画面は SettingsVideo、音・カメラ・入力は、それぞれの部品が changed を聞くか、使うたびに読む）。
## 変えてから 1 秒で自分で保存する。知らないキーは捨て、範囲の外は端の値、型の違う物は始めの値にする。

signal changed(key: StringName)

const DEFAULTS: Dictionary[StringName, Variant] = {
	&"video/window_mode": "windowed",
	&"video/render_scale": 0.77,  # FSR
	&"video/quality": "medium",
	&"video/vsync": true,
	&"video/brightness": 1.0,
	&"video/text_scale": 1.0,
	&"video/show_fps": false,
	&"audio/master": 1.0,
	&"audio/music": 1.0,
	&"audio/sfx": 1.0,
	&"audio/ambience": 1.0,
	&"input/stick_deadzone": 0.18,
	&"input/pad_sensitivity": 1.0,
	&"input/mouse_sensitivity": 1.0,
	&"input/invert_y": false,
	&"input/invert_x": false,
	&"input/vibration": 1.0,
	&"input/bindings": {},  # 始めと違う物だけ。形は InputBindings
	&"game/camera_shake": 1.0,
}
const LIMITS: Dictionary[StringName, Vector3] = {  ## いちばん小さい値、大きい値、1 歩
	&"video/render_scale": Vector3(0.5, 1.0, 0.01),
	&"video/brightness": Vector3(0.6, 1.6, 0.05),
	&"video/text_scale": Vector3(1.0, 1.3, 0.1),
	&"audio/master": Vector3(0.0, 1.0, 0.05),
	&"audio/music": Vector3(0.0, 1.0, 0.05),
	&"audio/sfx": Vector3(0.0, 1.0, 0.05),
	&"audio/ambience": Vector3(0.0, 1.0, 0.05),
	&"input/stick_deadzone": Vector3(0.05, 0.5, 0.01),
	&"input/pad_sensitivity": Vector3(0.3, 3.0, 0.1),
	&"input/mouse_sensitivity": Vector3(0.3, 3.0, 0.1),
	&"input/vibration": Vector3(0.0, 1.0, 0.1),
	&"game/camera_shake": Vector3(0.0, 1.0, 0.1),
}
const CHOICES: Dictionary[StringName, Array] = {
	&"video/window_mode": ["windowed", "fullscreen"],
	&"video/quality": ["low", "medium", "high"],
}
const SAVE_WAIT := 1.0
const RETRY_WAIT := 10.0

var _values: Dictionary[StringName, Variant] = DEFAULTS.duplicate(true)
var _trial: StringName  ## 試している設定。残すと決まるまで、ファイルには前の値を書く
var _before_trial: Variant
var _unsaved: bool = false
var _save_left: float = 0.0
var _locked: bool = false  ## 起動のときに開けなかった。読めなかった設定を消さないよう、今回は保存しない
var _video := SettingsVideo.new()


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_load()


func _ready() -> void:
	add_child(_video)
	_video.start(_values)


func _process(delta: float) -> void:
	if _unsaved:
		_save_left -= delta
		if _save_left <= 0.0:
			save()


func _exit_tree() -> void:
	save()


## 知らないキーは null。
func get_value(key: StringName) -> Variant:
	return _values.get(key)


## 知らないキーは無視する。
func set_value(key: StringName, value: Variant) -> void:
	if not DEFAULTS.has(key):
		return
	value = fit(key, value)
	if _values[key] == value:
		return
	_values[key] = value
	_unsaved = true
	_save_left = SAVE_WAIT
	_video.apply(key, value)
	changed.emit(key)


## 使える値に直す。範囲の外は端の値、1 歩に満たない端数は近い歩、型の違う物は始めの値。
func fit(key: StringName, value: Variant) -> Variant:
	if CHOICES.has(key):
		return str(value) if str(value) in CHOICES[key] else get_default(key)
	if LIMITS.has(key):
		if not (value is float or value is int):
			return get_default(key)
		var limit := LIMITS[key]
		# Vector3 は単精度なので、最後に端数を落とす。落とさないと、端の値や始めの値と「等しい」にならない
		return snappedf(clampf(snappedf(float(value), limit.z), limit.x, limit.y), 0.001)
	if DEFAULTS[key] is Dictionary:
		return (value as Dictionary).duplicate(true) if value is Dictionary else {}
	return value if value is bool else get_default(key)


func get_default(key: StringName) -> Variant:
	var value: Variant = DEFAULTS.get(key)
	return (value as Dictionary).duplicate(true) if value is Dictionary else value


## section は &"video" &"audio" &"input" &"game"。input には割り当ても入る。
func reset_section(section: StringName) -> void:
	for key: StringName in DEFAULTS:
		if key.begins_with(section + "/"):
			set_value(key, get_default(key))


## 画面が映らなくなるかもしれない値を試す。end_trial まで、ファイルには前の値が残る（途中で落ちても、次は前の値で始まる）。
func try_value(key: StringName, value: Variant) -> void:
	end_trial(false)
	_trial = key
	_before_trial = _values[key]
	set_value(key, value)


func end_trial(keep: bool) -> void:
	if _trial == &"":
		return
	var key := _trial
	_trial = &""
	if not keep:
		set_value(key, _before_trial)
	_unsaved = true
	save()


## 変わっていれば、その場で書き終える。
func save() -> void:
	if not _unsaved or _locked:
		return
	var values := {}
	for key: StringName in _values:
		values[String(key)] = _before_trial if key == _trial else _values[key]
	var reason := SettingsFile.write(values)
	_unsaved = reason != ""
	if _unsaved:
		_save_left = RETRY_WAIT
		push_warning("Settings: 書けない: " + reason)


## 遊びの世界とは別に絵を描く画面が、その空気を渡す。明るさの設定が効くようになる。
func follow_air(air: Environment) -> void:
	_video.follow(air)


# --- 中身 ---

func _load() -> void:
	var found := SettingsFile.read()
	_locked = found["state"] == "locked"
	if found["state"] in ["recovered", "broken", "locked"]:
		push_warning("Settings: 設定を読めない（%s）" % found["state"])
	for key: StringName in DEFAULTS:
		if found["values"].has(String(key)):
			_values[key] = fit(key, found["values"][String(key)])
