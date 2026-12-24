class_name HudPrompt
extends Control
## 調べる物の案内「（絵）押す」（docs/design/ui.md 5.1・5.2）。どの物を出すかは PlayerReach が決める。

const RECT := Rect2(1176, 720, 560, 56)
const FADE := 0.10
const GLYPH := 40.0
const LEFT := 24.0
const GAP := 14.0  ## 絵と文の間

var _text: String
var _icon := GlyphIcon.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0
	_icon.action = &"interact"
	_icon.glyph_height = GLYPH
	_icon.align = 0.0
	_icon.position = Vector2(LEFT, (RECT.size.y - GLYPH) * 0.5)
	add_child(_icon)
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: queue_redraw())
	InputDevice.bindings_changed.connect(queue_redraw)


## 毎フレーム、Hud が呼ぶ。target が無ければ、出ていた文のまま消える。
func advance(target: Interactable, hidden_now: bool, delta: float) -> void:
	var shown := target != null and not hidden_now
	if shown:
		var text := DataDB.get_text(target.prompt_key)
		if text != _text:
			_text = text
			queue_redraw()
	modulate.a = move_toward(modulate.a, 1.0 if shown else 0.0, delta / FADE)
	visible = modulate.a > 0.0


func _draw() -> void:
	var from := LEFT + _icon.get_glyph_width() + GAP
	UiStyle.draw_band(self, Rect2(0.0, 0.0, from + UiStyle.get_text_width(_text, UiStyle.SIZE_ITEM) + LEFT, RECT.size.y))
	UiStyle.draw_text(self, _text, Vector2(from, RECT.size.y * 0.5), UiStyle.SIZE_ITEM, UiStyle.TEXT)
