class_name GlyphMap
extends RefCounted
## 入力 1 つ → ボタンの絵の ID と文字（docs/design/ui.md 7 章）。割り当ては InputMap から読むので、変えてもそのまま合う。

const PATH := "res://assets/ui/glyphs/%s.png"
const UNKNOWN := &"unknown"
const PAD: Dictionary[int, StringName] = {
	JOY_BUTTON_LEFT_STICK: &"pad_ls_press", JOY_BUTTON_RIGHT_STICK: &"pad_rs_press",
	JOY_BUTTON_DPAD_UP: &"pad_up", JOY_BUTTON_DPAD_DOWN: &"pad_down",
	JOY_BUTTON_DPAD_LEFT: &"pad_left", JOY_BUTTON_DPAD_RIGHT: &"pad_right",
}
const XBOX: Dictionary[int, StringName] = {
	JOY_BUTTON_A: &"xb_a", JOY_BUTTON_B: &"xb_b", JOY_BUTTON_X: &"xb_x", JOY_BUTTON_Y: &"xb_y",
	JOY_BUTTON_LEFT_SHOULDER: &"xb_lb", JOY_BUTTON_RIGHT_SHOULDER: &"xb_rb",
	JOY_BUTTON_BACK: &"xb_view", JOY_BUTTON_START: &"xb_menu",
}
const PLAYSTATION: Dictionary[int, StringName] = {
	JOY_BUTTON_A: &"ps_cross", JOY_BUTTON_B: &"ps_circle", JOY_BUTTON_X: &"ps_square", JOY_BUTTON_Y: &"ps_triangle",
	JOY_BUTTON_LEFT_SHOULDER: &"ps_l1", JOY_BUTTON_RIGHT_SHOULDER: &"ps_r1",
	JOY_BUTTON_BACK: &"ps_create", JOY_BUTTON_START: &"ps_options", JOY_BUTTON_TOUCHPAD: &"ps_touch",
}
const MOUSE: Dictionary[int, StringName] = {
	MOUSE_BUTTON_LEFT: &"mouse_left", MOUSE_BUTTON_RIGHT: &"mouse_right", MOUSE_BUTTON_MIDDLE: &"mouse_middle",
	MOUSE_BUTTON_WHEEL_UP: &"mouse_wheel_up", MOUSE_BUTTON_WHEEL_DOWN: &"mouse_wheel_down",
	MOUSE_BUTTON_XBUTTON1: &"mouse_x1", MOUSE_BUTTON_XBUTTON2: &"mouse_x2",
}
## まとめて 1 つに見せる組。文の中で {move} のように使える。
const GROUPS: Dictionary[StringName, Array] = {
	&"move": [&"move_forward", &"move_left", &"move_back", &"move_right"],
	&"look": [&"look_left", &"look_right", &"look_up", &"look_down"],
	&"lock_switch": [&"lock_left", &"lock_right"],
	&"weapon_switch": [&"weapon_prev", &"weapon_next"],
	&"ui_move": [&"ui_up", &"ui_left", &"ui_down", &"ui_right"],
	&"ui_side": [&"ui_left", &"ui_right"],
	&"ui_tab": [&"ui_tab_left", &"ui_tab_right"],
	&"ui_scroll": [&"look_up", &"look_down"],
}
## 割り当てでなく、マウスの動きかホイールで行う操作。
const MOUSE_MOVES: Dictionary[StringName, StringName] = {
	&"look": &"mouse_move", &"look_left": &"mouse_move", &"look_right": &"mouse_move",
	&"look_up": &"mouse_move", &"look_down": &"mouse_move",
	&"lock_switch": &"mouse_lr", &"lock_left": &"mouse_lr", &"lock_right": &"mouse_lr",
	&"ui_scroll": &"mouse_wheel_down",
}
const KEY_NAMES: Dictionary[int, String] = {
	KEY_ESCAPE: "Esc", KEY_CTRL: "Ctrl", KEY_BACKSPACE: "Back", KEY_DELETE: "Del", KEY_INSERT: "Ins",
	KEY_PAGEUP: "PgUp", KEY_PAGEDOWN: "PgDn", KEY_CAPSLOCK: "Caps", KEY_KP_ENTER: "Enter",
	KEY_UP: "↑", KEY_DOWN: "↓", KEY_LEFT: "←", KEY_RIGHT: "→",
	KEY_SPACE: "Space", KEY_COMMA: ",", KEY_PERIOD: ".", KEY_SLASH: "/", KEY_SEMICOLON: ";", KEY_COLON: ":",
	KEY_MINUS: "-", KEY_AT: "@", KEY_BRACKETLEFT: "[", KEY_BRACKETRIGHT: "]", KEY_BACKSLASH: "\\", KEY_QUOTELEFT: "`",
	KEY_EQUAL: "=", KEY_APOSTROPHE: "'",
}

static var _textures: Dictionary[StringName, Texture2D] = {}  ## 描いている間に解放されないよう、持ち続ける


## 絵 1 枚。text は絵に重ねる文字で、要らなければ空。
class Part:
	var id: StringName
	var text: String

	func _init(glyph_id: StringName, label: String = "") -> void:
		id = glyph_id
		text = label

	func get_texture() -> Texture2D:
		return GlyphMap.get_texture(id)


static func get_texture(id: StringName) -> Texture2D:
	if not _textures.has(id):
		_textures[id] = load(PATH % id) as Texture2D
	return _textures[id]


## アクションか組の絵。左から並べる。割り当てが無ければ空。
static func get_parts(action: StringName, pad: bool, playstation: bool) -> Array[Part]:
	var parts: Array[Part] = []
	if not pad and MOUSE_MOVES.has(action):
		var custom := _find_event(action, false)
		if custom == null:
			parts.append(Part.new(MOUSE_MOVES[action]))
			return parts
	for member: StringName in GROUPS.get(action, [action]):
		var event := _find_event(member, pad)
		if event == null:
			continue
		for part: Part in _describe(event, playstation, member.begins_with("lock_")):
			if not parts.any(func(other: Part) -> bool: return other.id == part.id and other.text == part.text):
				parts.append(part)
	return _merge(parts)


## 入力 1 つの絵。割り当ての画面が、触っていない機器の側も出すのに使う。
static func get_event_parts(event: InputEvent, playstation: bool) -> Array[Part]:
	return _describe(event, playstation, false)


## 矢じるしのような絵でも、文だけで書くときの名前。
static func get_text(part: Part) -> String:
	if part.text != "":
		return part.text
	if part.id.begins_with("mouse_"):
		return DataDB.get_text("glyph_" + part.id)
	var symbols := {&"pad_ls_press": "L3", &"pad_rs_press": "R3", &"pad_dpad": "十字キー", &"pad_lr": "←→",
			&"ps_cross": "×", &"ps_circle": "○", &"ps_square": "□", &"ps_triangle": "△",
			&"pad_up": "↑", &"pad_down": "↓", &"pad_left": "←", &"pad_right": "→"}
	return symbols.get(part.id, part.id.get_slice("_", 1).to_upper())


## いちばん先に書かれた、その機器の入力。
static func _find_event(action: StringName, pad: bool) -> InputEvent:
	if InputMap.has_action(action):
		for event: InputEvent in InputMap.action_get_events(action):
			if (event is InputEventJoypadButton or event is InputEventJoypadMotion) == pad:
				return event
	return null


static func _describe(event: InputEvent, playstation: bool, flick: bool) -> Array[Part]:
	var parts: Array[Part] = []
	if event is InputEventJoypadButton:
		var button := (event as InputEventJoypadButton).button_index
		var own := PLAYSTATION if playstation else XBOX
		if PAD.has(button) or own.has(button):
			parts.append(Part.new(PAD.get(button, own.get(button, UNKNOWN))))
		else:
			parts.append(Part.new(UNKNOWN, str(button)))
	elif event is InputEventJoypadMotion:
		parts.append(Part.new(_get_axis_id((event as InputEventJoypadMotion).axis, playstation, flick)))
	elif event is InputEventWithModifiers:
		var held := event as InputEventWithModifiers
		if held.ctrl_pressed:
			parts.append(_make_key("Ctrl"))
		if held.alt_pressed:
			parts.append(_make_key("Alt"))
		if held.shift_pressed:
			parts.append(_make_key("Shift"))
		if event is InputEventMouseButton:
			var button := (event as InputEventMouseButton).button_index
			parts.append(Part.new(MOUSE[button]) if MOUSE.has(button) else Part.new(UNKNOWN, str(button)))
		elif event is InputEventKey:
			parts.append(_make_key(_get_key_name(event as InputEventKey)))
	return parts


static func _get_axis_id(axis: JoyAxis, playstation: bool, flick: bool) -> StringName:
	match axis:
		JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y:
			return &"pad_ls"
		JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y:
			return &"pad_rs_lr" if flick else &"pad_rs"
		JOY_AXIS_TRIGGER_LEFT:
			return &"ps_l2" if playstation else &"xb_lt"
		JOY_AXIS_TRIGGER_RIGHT:
			return &"ps_r2" if playstation else &"xb_rt"
	return UNKNOWN


static func _make_key(text: String) -> Part:
	return Part.new(&"key_1" if text.length() == 1 else &"key_2" if text.length() <= 3 else &"key_3", text)


## 場所で割り当てたキーは、この PC の配列で刻まれている文字にする。
static func _get_key_name(event: InputEventKey) -> String:
	var code := event.keycode
	if code == KEY_NONE:
		code = event.physical_keycode
		# 文字のキーだけが、配列で変わる
		if code < KEY_SPECIAL and code != KEY_SPACE and DisplayServer.get_name() != "headless":
			var local := DisplayServer.keyboard_get_keycode_from_physical(code)
			code = local if local != KEY_NONE else code
	return KEY_NAMES.get(code, OS.get_keycode_string(code))


## 十字キーは、向きを 1 枚にまとめる。
static func _merge(parts: Array[Part]) -> Array[Part]:
	var ids := parts.map(func(part: Part) -> StringName: return part.id)
	ids.sort()
	var merged: Array[Part] = []
	if ids.size() == 2 and ids.has(&"pad_left") and ids.has(&"pad_right"):
		merged.append(Part.new(&"pad_lr"))
	elif ids.size() == 4 and ids.all(func(id: StringName) -> bool: return PAD.values().has(id) and not id.ends_with("press")):
		merged.append(Part.new(&"pad_dpad"))
	else:
		return parts
	return merged
