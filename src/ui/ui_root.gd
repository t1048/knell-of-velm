class_name UiRoot
extends CanvasLayer
## 画面の積み重ね・HUD・暗転の根（architecture.md 3.2・5.5）。シーンは src/ui/ui_root.tscn。
# STUB: UI-2 … 今はどの ID でも空の画面を積む。暗転は一瞬で切り替わる。

@warning_ignore_start("unused_parameter")

signal screen_changed(top: StringName)

var _stack: Array[UiScreen] = []
var _ids: Array[StringName] = []

@onready var _screens: Control = $Screens
@onready var _fader: ColorRect = $Fader


func open_screen(id: StringName, params: Dictionary = {}) -> UiScreen:
	var screen := UiScreen.new()
	screen.name = String(id)
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_screens.add_child(screen)
	_stack.append(screen)
	_ids.append(id)
	screen.open(params)
	_notify()
	return screen


func close_top() -> void:
	if _stack.is_empty():
		return
	_remove_top()
	_notify()


func close_all() -> void:
	if _stack.is_empty():
		return
	while not _stack.is_empty():
		_remove_top()
	_notify()


## 無ければ &""。
func get_top() -> StringName:
	return &"" if _ids.is_empty() else _ids[-1]


## await できる。
func fade_out(seconds: float) -> void:
	_fader.color.a = 1.0


## await できる。
func fade_in(seconds: float) -> void:
	_fader.color.a = 0.0


# STUB: UI-3 … 今は表示しない。
func show_toast(text: String, icon: Texture2D = null) -> void:
	pass


## kind は &"region" &"death" &"boss_down" &"bell"。
# STUB: UI-3 … 今は表示しない。
func show_banner(kind: StringName, text: String) -> void:
	pass


func _remove_top() -> void:
	_ids.pop_back()
	var screen: UiScreen = _stack.pop_back()
	screen.close()
	screen.queue_free()


func _notify() -> void:
	if OS.is_debug_build():
		print("UiRoot: 画面 [%s]" % ", ".join(_ids))
	screen_changed.emit(get_top())
