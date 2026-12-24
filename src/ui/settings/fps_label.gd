class_name FpsLabel
extends CanvasLayer
## 速さの表示（設定 video/show_fps）。どの画面の上にも、左上に出る。SettingsVideo の子。

const AT := Vector2(24, 26)
const EVERY := 0.25  ## 数字を替える間隔 秒

var _face := Control.new()
var _left: float = 0.0


func _init() -> void:
	name = "Speed"
	layer = 10
	visible = false


func _ready() -> void:
	_face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_face.draw.connect(func() -> void:
		var text := DataDB.get_text(&"fps_now").format({"n": roundi(Engine.get_frames_per_second())})
		UiStyle.draw_text(_face, text, AT, UiStyle.SIZE_NOTE, UiStyle.TEXT))
	add_child(_face)


func _process(delta: float) -> void:
	_left -= delta
	if visible and _left <= 0.0:
		_left = EVERY
		_face.queue_redraw()
