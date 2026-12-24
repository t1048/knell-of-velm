extends Node
## 最後に触った機器、ボタンの絵、割り当て、振動、切断（architecture.md 5.6・7 章）。
# STUB: INP-1 … 今は機器を見分けず、絵も無い。振動は、つながっているコントローラー全部へ送る。

@warning_ignore_start("unused_parameter", "unused_signal")

signal kind_changed(kind: Kind)
signal gamepad_lost
signal bindings_changed

enum Kind { KEYBOARD, XBOX, PLAYSTATION }

var _rumble_left: float = 0.0  ## 今の振動の残りの秒
var _rumble_level: float = 0.0  ## 今の振動の強さ（強いほうのモーター）
var _was_paused: bool = false


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	Input.joy_connection_changed.connect(_on_joy_connection_changed)


func _process(delta: float) -> void:
	var paused := get_tree().paused
	if paused and not _was_paused:
		stop_vibration()
	_was_paused = paused
	if _rumble_left > 0.0:
		_rumble_left -= delta
		if _rumble_left <= 0.0:
			stop_vibration()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_CLOSE_REQUEST \
			or what == NOTIFICATION_EXIT_TREE:
		stop_vibration()


func get_kind() -> Kind:
	return Kind.KEYBOARD


## 絵が無ければ null。
func get_glyph(action: StringName) -> Texture2D:
	return null


## 絵が無いときの文字。
func get_glyph_text(action: StringName) -> String:
	return String(action)


# STUB: INP-2 … 今は割り当てを変えない。
## ぶつかった相手の名前を返す。無ければ &""。
func rebind(action: StringName, event: InputEvent) -> StringName:
	return &""


# STUB: INP-2 … 今は割り当てを変えない。
func reset_bindings() -> void:
	pass


## 設定の強さを掛ける。強い振動の途中に来た弱い振動は出さない。
func vibrate(weak: float, strong: float, seconds: float) -> void:
	var share := clampf(float(Settings.get_value(&"input/vibration")), 0.0, 1.0)
	weak = clampf(weak, 0.0, 1.0) * share
	strong = clampf(strong, 0.0, 1.0) * share
	var level := maxf(weak, strong)
	if seconds <= 0.0 or level <= 0.0 or (_rumble_left > 0.0 and level < _rumble_level):
		return
	_rumble_left = seconds
	_rumble_level = level
	for pad: int in Input.get_connected_joypads():
		Input.start_joy_vibration(pad, weak, strong, seconds)


## すぐ止める。ポーズ・切断・窓から離れたとき・終了では自動で呼ばれる。
func stop_vibration() -> void:
	_rumble_left = 0.0
	_rumble_level = 0.0
	for pad: int in Input.get_connected_joypads():
		Input.stop_joy_vibration(pad)


func _on_joy_connection_changed(_device: int, _connected: bool) -> void:
	stop_vibration()
