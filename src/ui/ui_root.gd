class_name UiRoot
extends CanvasLayer
## 画面の積み重ね・HUD・暗転の根（architecture.md 3.2・5.5）。シーンは src/ui/ui_root.tscn。
# STUB: UI-2 … 今は disconnected のほかは、どの ID でも空の画面を積む。暗転は一瞬で切り替わる。

@warning_ignore_start("unused_parameter")

signal screen_changed(top: StringName)

const DISCONNECTED := &"disconnected"

var _stack: Array[UiScreen] = []
var _ids: Array[StringName] = []
var _notice: DisconnectedScreen  ## 切断の知らせ。積み重ねに入れず、暗転よりも手前に出す。無ければ null

@onready var _screens: Control = $Screens
@onready var _fader: ColorRect = $Fader


func _ready() -> void:
	InputDevice.gamepad_lost.connect(_on_gamepad_lost)


func open_screen(id: StringName, params: Dictionary = {}) -> UiScreen:
	if id == DISCONNECTED:
		return _open_notice(params)
	var screen := UiScreen.new()
	screen.name = String(id)
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_screens.add_child(screen)
	_stack.append(screen)
	_ids.append(id)
	screen.open(params)
	_notify()
	return screen


## 切断の知らせは閉じない（答えたときだけ閉じる）。close_all も同じ。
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


## いちばん手前。切断の知らせが出ている間は、下に何が積まれていても &"disconnected"。無ければ &""。
func get_top() -> StringName:
	if _notice != null:
		return DISCONNECTED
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


## 使っていたコントローラーが外れた。遊んでいる間なら止める。会話・休息・題の画面では、知らせだけを重ねる。
func _on_gamepad_lost() -> void:
	if _notice != null:
		return
	var playing := Game.get_mode() == Game.Mode.PLAYING
	Game.set_paused(true)
	var screen := open_screen(DISCONNECTED) as DisconnectedScreen
	screen.answered.connect(_on_reconnected.bind(playing))


# STUB: UI-5 … 戦いの途中だったら、pause を開いた状態へ戻す（ui.md 6.12）。今はポーズ画面が無いので、遊びへ戻る。
func _on_reconnected(resume: bool) -> void:
	_notice.close()
	_notice.queue_free()
	_notice = null
	_notify()
	if resume:
		Game.set_paused(false)


## 暗転（Fader）より後ろに足すので、いちばん手前に描かれ、入力もいちばん先に受ける。
func _open_notice(params: Dictionary) -> UiScreen:
	if _notice == null:
		_notice = DisconnectedScreen.new()
		_notice.name = String(DISCONNECTED)
		_notice.set_anchors_preset(Control.PRESET_FULL_RECT)
		add_child(_notice)
		_notice.open(params)
		_notify()
	return _notice


func _remove_top() -> void:
	_ids.pop_back()
	var screen: UiScreen = _stack.pop_back()
	screen.close()
	screen.queue_free()


func _notify() -> void:
	if OS.is_debug_build():
		print("UiRoot: 画面 [%s]%s" % [", ".join(_ids), " + 切断の知らせ" if _notice != null else ""])
	screen_changed.emit(get_top())
