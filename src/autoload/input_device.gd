extends Node
## 最後に触った機器、ボタンの絵、割り当て、振動、切断（architecture.md 5.6・7 章）。
## 振動は、最後に触ったコントローラーだけへ送る。キーボードとマウスで遊んでいる間は震えない。

@warning_ignore_start("unused_parameter", "unused_signal")

signal kind_changed(kind: Kind)
signal gamepad_lost  ## 使っていたコントローラーが外れた。使っていない物が外れても出ない
signal bindings_changed

enum Kind { KEYBOARD, XBOX, PLAYSTATION }

const STICK_TOUCH := 0.3  ## これ以上倒したら触ったとみなす。ずれと揺れで絵を替えない
const MOUSE_TOUCH := 4.0  ## 1 フレームに動いた px
const MOUSE_QUIET := 0.2  ## 矢印を消す・出す・窓が前に来る時の、人が動かしていない移動を捨てる秒
const PLAYSTATION_NAMES: Array[String] = ["PS", "DualSense", "DualShock", "Sony"]
const NO_PAD := -1

var _kind := Kind.KEYBOARD
var _pad: int = NO_PAD  ## 最後に触ったコントローラー
var _mouse_moved := Vector2.ZERO  ## このフレームの移動 px
var _mouse_mode := Input.MOUSE_MODE_VISIBLE
var _mouse_quiet: float = 0.0
var _rumble_left: float = 0.0  ## 今の振動の残りの秒
var _rumble_level: float = 0.0  ## 今の振動の強さ（強いほうのモーター）
var _rumble_pad: int = NO_PAD
var _was_paused: bool = false


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	# 画面が受け取り済みにした入力も数えるため、_input でなく窓の入口で聞く。
	get_window().window_input.connect(_on_window_input)
	Input.joy_connection_changed.connect(_on_joy_connection_changed)
	var pads := Input.get_connected_joypads()
	if not pads.is_empty():
		_use_pad(pads[0])


func _process(delta: float) -> void:
	_check_mouse(delta)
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
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_mouse_quiet = MOUSE_QUIET


func get_kind() -> Kind:
	return _kind


## 組み合わせ（Shift + 左クリック）は最後の 1 枚。全部要るときは get_glyph_parts。割り当てが無ければ null。
func get_glyph(action: StringName) -> Texture2D:
	var parts := get_glyph_parts(action)
	return null if parts.is_empty() else parts[-1].get_texture()


## 絵を使わずに書くときの名前。例 "A"、"Shift+左クリック"。
func get_glyph_text(action: StringName) -> String:
	var names: Array[String] = []
	for part: GlyphMap.Part in get_glyph_parts(action):
		names.append(GlyphMap.get_text(part))
	return String(action) if names.is_empty() else ("" if GlyphMap.GROUPS.has(action) else "+").join(names)


## 今の機器での絵を、左から順に。キーの枠には part.text を重ねる（GlyphIcon が描く）。
## action には、GlyphMap.GROUPS の組（&"move" など）も使える。
func get_glyph_parts(action: StringName) -> Array[GlyphMap.Part]:
	return GlyphMap.get_parts(action, _kind != Kind.KEYBOARD, _kind == Kind.PLAYSTATION)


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
	if _kind == Kind.KEYBOARD or _pad == NO_PAD or seconds <= 0.0 or level <= 0.0 \
			or (_rumble_left > 0.0 and level < _rumble_level):
		return
	_rumble_left = seconds
	_rumble_level = level
	_rumble_pad = _pad
	Input.start_joy_vibration(_pad, weak, strong, seconds)


## すぐ止める。ポーズ・切断・機器の持ち替え・窓から離れたとき・終了では自動で呼ばれる。
func stop_vibration() -> void:
	_rumble_left = 0.0
	_rumble_level = 0.0
	if _rumble_pad != NO_PAD:
		Input.stop_joy_vibration(_rumble_pad)
		_rumble_pad = NO_PAD


# --- 中身 ---

func _on_window_input(event: InputEvent) -> void:
	if event is InputEventJoypadButton:
		if event.is_pressed():
			_use_pad(event.device)
	elif event is InputEventJoypadMotion:
		if absf((event as InputEventJoypadMotion).axis_value) >= STICK_TOUCH:
			_use_pad(event.device)
	elif event is InputEventMouseMotion:
		_mouse_moved += (event as InputEventMouseMotion).screen_relative
	elif event is InputEventKey or event is InputEventMouseButton:
		if event.is_pressed() and not event.is_echo():
			_set_kind(Kind.KEYBOARD)


func _check_mouse(delta: float) -> void:
	if Input.mouse_mode != _mouse_mode:
		_mouse_mode = Input.mouse_mode
		_mouse_quiet = MOUSE_QUIET
	_mouse_quiet = maxf(_mouse_quiet - delta, 0.0)
	if _mouse_quiet <= 0.0 and _mouse_moved.length() >= MOUSE_TOUCH:
		_set_kind(Kind.KEYBOARD)
	_mouse_moved = Vector2.ZERO


func _use_pad(pad: int) -> void:
	if pad != _pad:
		stop_vibration()
	_pad = pad
	_set_kind(_get_pad_kind(Input.get_joy_name(pad)))


func _get_pad_kind(pad_name: String) -> Kind:
	for part: String in PLAYSTATION_NAMES:
		if pad_name.contains(part):
			return Kind.PLAYSTATION
	return Kind.XBOX


func _set_kind(kind: Kind) -> void:
	if kind == _kind:
		return
	_kind = kind
	if kind == Kind.KEYBOARD:
		stop_vibration()
	kind_changed.emit(kind)


func _on_joy_connection_changed(pad: int, connected: bool) -> void:
	if connected or pad != _pad:
		return
	stop_vibration()
	_pad = NO_PAD
	if _kind != Kind.KEYBOARD:
		gamepad_lost.emit()
