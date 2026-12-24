class_name SettingsNote
extends Control
## 設定の画面の右の説明（docs/design/ui.md 6.4）。何が変わるかの短い文と、合わせるための見本。

const TEXT_HIGH := 230.0
const SAMPLE := Rect2(0, 250, 496, 250)
const RESCUE_Y := 400.0
const GLYPH := 48.0

var _text := Label.new()
var _brightness: BrightnessSample
var _stick := StickSample.new()
var _rescue: bool = false  ## 割り当ての札。逃げ道の操作を出す


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_text.position = Vector2(0, 12)
	_text.size = Vector2(SAMPLE.size.x, TEXT_HIGH)
	add_child(_text)
	_stick.position = SAMPLE.position
	_stick.size = SAMPLE.size
	_stick.visible = false
	add_child(_stick)


func show_setting(key: StringName) -> void:
	_text.text = DataDB.get_text("set_%s_desc" % key.get_slice("/", 1))
	_stick.visible = key == &"input/stick_deadzone"
	_show_brightness(key == &"video/brightness")
	_set_rescue(false)


func show_binding(is_fixed: bool) -> void:
	_text.text = DataDB.get_text(&"bind_fixed" if is_fixed else &"bind_desc")
	_stick.visible = false
	_show_brightness(false)
	_set_rescue(true)


## 見る時だけ作る。
func _show_brightness(on: bool) -> void:
	if on and _brightness == null:
		_brightness = BrightnessSample.new()
		_brightness.position = SAMPLE.position
		_brightness.size = SAMPLE.size
		add_child(_brightness)
	if _brightness != null:
		_brightness.visible = on


func _set_rescue(on: bool) -> void:
	_rescue = on
	queue_redraw()


func _draw() -> void:
	draw_line(Vector2.ZERO, Vector2(size.x, 0), UiStyle.RULE, 2.0)
	if not _rescue:
		return
	draw_line(Vector2(0, RESCUE_Y - 176), Vector2(size.x, RESCUE_Y - 176), UiStyle.RULE, 2.0)
	var line := 42.0 * UiStyle.text_scale
	var lines := DataDB.get_text(&"bind_rescue").split("\n")
	for index: int in lines.size():
		UiStyle.draw_text(self, lines[index], Vector2(0, RESCUE_Y - 140 + line * index), UiStyle.SIZE_BODY, UiStyle.TEXT_WEAK)
	var y := RESCUE_Y - 140 + line * lines.size()
	var x := 0.0
	for pad: bool in [true, false]:
		var parts: Array[GlyphMap.Part] = []
		for code: int in (InputDevice.RESCUE_PAD if pad else InputDevice.RESCUE_KEYS):
			parts.append_array(GlyphMap.get_event_parts(_make_event(code, pad), InputDevice.has_playstation_pad()))
		var art := GlyphTexture.new()
		art.set_parts(parts)
		art.paint(get_canvas_item(), Vector2(x, y), GLYPH)
		x += art.get_wide(GLYPH) + 48.0


func _make_event(code: int, pad: bool) -> InputEvent:
	if pad:
		var button := InputEventJoypadButton.new()
		button.button_index = code as JoyButton
		return button
	var key := InputEventKey.new()
	key.physical_keycode = code as Key
	return key
