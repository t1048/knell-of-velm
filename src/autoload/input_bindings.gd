class_name InputBindings
extends RefCounted
## 割り当ての規則（docs/design/ui.md 6.4）。変えられる行動、重なり、入れ替え、ファイルに書く形。
## コントローラー（pad）とキーボード・マウスを、別々の「側」として扱う。側 1 つは、行動 → 入力の並び。
## 画面の中の決定・戻る・札（ui_*）は変えられないので、どう変えても設定へ戻って直せる。

const MOVES: Array[StringName] = [&"move_forward", &"move_back", &"move_left", &"move_right"]  ## コントローラーは左スティックのまま
const ACTIONS: Array[StringName] = [  ## 設定の画面に出る順
	&"move_forward", &"move_back", &"move_left", &"move_right",
	&"attack_light", &"attack_heavy", &"guard", &"parry", &"dodge", &"lock_on", &"interact", &"heal",
	&"bell_art", &"art_next", &"weapon_prev", &"weapon_next", &"pause",
]
## 押し続けて使う行動。ホイールは押し続けられない。
const HOLDS: Array[StringName] = [
	&"move_forward", &"move_back", &"move_left", &"move_right", &"attack_heavy", &"guard", &"dodge"]
const WHEELS: Array[MouseButton] = [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]
const TRIGGERS: Array[JoyAxis] = [JOY_AXIS_TRIGGER_LEFT, JOY_AXIS_TRIGGER_RIGHT]
const MODIFIERS: Dictionary[Key, String] = {KEY_CTRL: "ctrl", KEY_ALT: "alt", KEY_SHIFT: "shift"}
const SIDES: Dictionary[bool, String] = {true: "pad", false: "keys"}


static func is_pad(event: InputEvent) -> bool:
	return event is InputEventJoypadButton or event is InputEventJoypadMotion


static func is_modifier(event: InputEvent) -> bool:
	return event is InputEventKey and MODIFIERS.has(_get_code(event as InputEventKey))


## 押された入力から、割り当てに要る所だけを写す。使えない入力（ガイド、スティック、Windows キーなど）は null。
static func make_clean(event: InputEvent) -> InputEvent:
	return _from_text(_to_text(event))


## この行動に使えない理由の、文言のキー。使えるなら &""。
static func get_refusal(action: StringName, event: InputEvent) -> StringName:
	var clean := make_clean(event)
	if clean == null or not ACTIONS.has(action) or (is_pad(clean) and MOVES.has(action)):
		return &"bind_unusable"
	return &"" if _can_hold(action, clean) else &"bind_no_hold"


## 今の割り当て。side の形で返す。
static func get_side(pad: bool) -> Dictionary[StringName, Array]:
	var side: Dictionary[StringName, Array] = {}
	for action: StringName in _get_actions(pad):
		side[action] = get_events(action, pad)
	return side


static func get_events(action: StringName, pad: bool) -> Array[InputEvent]:
	return InputMap.action_get_events(action).filter(func(event: InputEvent) -> bool: return is_pad(event) == pad)


static func get_default_side(pad: bool) -> Dictionary[StringName, Array]:
	var side: Dictionary[StringName, Array] = {}
	for action: StringName in _get_actions(pad):
		var events: Array[InputEvent] = []
		events.assign(ProjectSettings.get_setting("input/" + action)["events"])
		side[action] = events.filter(func(event: InputEvent) -> bool: return is_pad(event) == pad)
	return side


## 重なる相手。同じボタンのほか、「E」と「Shift + E」のように、片方を押すともう片方も出る物も数える。
static func find_clashes(side: Dictionary[StringName, Array], action: StringName, event: InputEvent) -> Array[StringName]:
	var found: Array[StringName] = []
	for other: StringName in side:
		if other != action and side[other].any(func(theirs: InputEvent) -> bool: return _clashes(action, event, other, theirs)):
			found.append(other)
	return found


## action を event に替え、重なった相手には action の前の入力を渡す。それでもどこかが重なるなら、空を返す。
static func make_swapped(side: Dictionary[StringName, Array], action: StringName, event: InputEvent) -> Dictionary[StringName, Array]:
	var none: Dictionary[StringName, Array] = {}
	var others := find_clashes(side, action, event)
	if others.size() != 1:
		return none
	var next := side.duplicate()
	var theirs: Array[InputEvent] = [side[action][0]]
	for old: InputEvent in side[others[0]]:
		if not _clashes(action, event, others[0], old):
			theirs.append(old)
	next[others[0]] = theirs
	next[action] = [event]
	return next if _is_sound(next) else none


## 側 1 つを InputMap に入れる。変わった行動だけを触る。
static func apply_side(side: Dictionary[StringName, Array], pad: bool) -> void:
	for action: StringName in side:
		if _to_texts(side[action]) == _to_texts(get_events(action, pad)):
			continue
		var events := get_events(action, not pad)
		events.append_array(side[action])
		Input.action_release(action)  # 押したまま替わると、離しても押されたままになる
		InputMap.action_erase_events(action)
		for event: InputEvent in events:
			InputMap.action_add_event(action, event)


## 設定に書く形。始めと違う物だけ。例 {"heal": {"pad": ["pad:3"], "keys": ["shift+key:70"]}}。
static func to_dict(pad_side: Dictionary[StringName, Array], key_side: Dictionary[StringName, Array]) -> Dictionary:
	var data := {}
	for pad: bool in SIDES:
		var side := pad_side if pad else key_side
		var defaults := get_default_side(pad)
		for action: StringName in side:
			var texts := _to_texts(side[action])
			if texts != _to_texts(defaults[action]):
				data.get_or_add(String(action), {})[SIDES[pad]] = texts
	return data


## 設定から側 1 つを作る。読めない所は始めの割り当て。合わせると重なるなら、その側を全部始めに戻す。
static func from_dict(data: Dictionary, pad: bool) -> Dictionary[StringName, Array]:
	var side := get_default_side(pad)
	for action: StringName in side:
		var row: Variant = data.get(String(action))
		var texts: Variant = row.get(SIDES[pad]) if row is Dictionary else null
		if not texts is Array:
			continue
		var events: Array[InputEvent] = []
		for text: Variant in texts:
			var event := _from_text(str(text))
			if event != null and is_pad(event) == pad:
				events.append(event)
		if not events.is_empty():
			side[action] = events
	return side if _is_sound(side) else get_default_side(pad)


# --- 中身 ---

static func _get_actions(pad: bool) -> Array[StringName]:
	return ACTIONS.filter(func(action: StringName) -> bool: return not (pad and MOVES.has(action)))


static func _is_sound(side: Dictionary[StringName, Array]) -> bool:
	for action: StringName in side:
		if side[action].is_empty():
			return false
		for event: InputEvent in side[action]:
			if not _can_hold(action, event) or not find_clashes(side, action, event).is_empty():
				return false
	return true


static func _can_hold(action: StringName, event: InputEvent) -> bool:
	return not (HOLDS.has(action) and event is InputEventMouseButton and (event as InputEventMouseButton).button_index in WHEELS)


## 修飾キーの足りない側は、足した側を押したときにも反応する（Godot の決まり）。
## 強攻撃と軽攻撃だけは、PlayerInput が強攻撃を先に調べるので、「Shift + 左クリック」と「左クリック」にできる。
static func _clashes(action: StringName, event: InputEvent, other: StringName, theirs: InputEvent) -> bool:
	var mine := _to_text(event).split("+")
	var those := _to_text(theirs).split("+")
	if _is_held_by(mine, those) or _is_held_by(those, mine):
		return true
	if mine[-1] != those[-1]:
		return false
	var more := mine.size() > those.size()
	if mine.size() != those.size() and (action if more else other) == &"attack_heavy" and (other if more else action) == &"attack_light":
		return false
	var fewer := those if more else mine
	var rest := mine if more else those
	return Array(fewer).all(func(part: String) -> bool: return rest.has(part))


## single が Shift などの 1 つだけで、combo がそれを押しながら使う物か。
static func _is_held_by(single: PackedStringArray, combo: PackedStringArray) -> bool:
	for code: Key in MODIFIERS:
		if single[-1] == "key:%d" % code and combo.slice(0, -1).has(MODIFIERS[code]):
			return true
	return false


static func _to_texts(events: Array) -> Array:
	return events.map(func(event: InputEvent) -> String: return _to_text(event))


static func _to_text(event: InputEvent) -> String:
	if event is InputEventJoypadButton:
		return "pad:%d" % (event as InputEventJoypadButton).button_index
	if event is InputEventJoypadMotion:
		return "axis:%d" % (event as InputEventJoypadMotion).axis
	var text := ""
	if event is InputEventMouseButton:
		text = "mouse:%d" % (event as InputEventMouseButton).button_index
	elif event is InputEventKey:
		text = "key:%d" % _get_code(event as InputEventKey)
	if text == "" or is_modifier(event):
		return text
	var held := event as InputEventWithModifiers
	return ("ctrl+" if held.ctrl_pressed else "") + ("alt+" if held.alt_pressed else "") + ("shift+" if held.shift_pressed else "") + text


## 読めない・使えない物は null。
static func _from_text(text: String) -> InputEvent:
	var parts := text.split("+")
	var kind := parts[-1].get_slice(":", 0)
	var number := parts[-1].get_slice(":", 1)
	if not number.is_valid_int():
		return null
	var code := int(number)
	var event: InputEvent = null
	match kind:
		"pad":
			if code >= 0 and code < JOY_BUTTON_SDL_MAX and code != JOY_BUTTON_GUIDE:
				event = InputEventJoypadButton.new()
				event.button_index = code
		"axis":
			if code in TRIGGERS:
				event = InputEventJoypadMotion.new()
				event.axis = code
				event.axis_value = 1.0
		"mouse":
			if GlyphMap.MOUSE.has(code):
				event = InputEventMouseButton.new()
				event.button_index = code
		"key":
			if code > 0 and code != KEY_META and code != KEY_UNKNOWN and OS.get_keycode_string(code) != "":
				event = InputEventKey.new()
				event.physical_keycode = code
	if event == null:
		return null
	event.device = -1  # どの機器でも
	for part: String in parts.slice(0, -1):
		if not event is InputEventWithModifiers or is_modifier(event) or not MODIFIERS.values().has(part):
			return null
		event.set(part + "_pressed", true)
	return event


static func _get_code(event: InputEventKey) -> Key:
	return event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode
