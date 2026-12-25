class_name UiRoot
extends CanvasLayer
## 画面の積み重ね・画面の中の操作・HUD・暗転の根（architecture.md 3.2・5.5）。シーンは src/ui/ui_root.tscn。
## 画面の操作を読むのはここだけ。いちばん手前の画面の on_move・accept・on_cancel などを呼ぶ。画面の足し方は src/ui/README.md。

signal screen_changed(top: StringName)

const DISCONNECTED := &"disconnected"
const PAUSE := &"pause"
const DEATH := &"death"
const ENDING := &"ending"
const WHEEL_LINES := 2.0  ## ホイール 1 目盛りで送る行
const STICK_LINES := 16.0  ## 右スティックを倒し切ったとき、1 秒に送る行
const STICK_REST := 0.2
const WAIT_SHOW := 1.05  ## 暗転がこの秒を超えたら「支度をしています」を出す
const WAIT_MIN := 0.6  ## 1 度出したら、少なくともこの秒は見せてちらつきを防ぐ
const WAIT_FADE := 0.25  ## 明ける時に消す秒
const WAIT_MARGIN := Vector2(64.0, 56.0)  ## 右下からの余白
## 画面の置き場所。UiScreen を継いだスクリプトか、それを根に付けた .tscn。
const SCREENS: Dictionary[StringName, String] = {
	&"title": "res://src/ui/title/title_screen.gd",
	&"slots": "res://src/ui/slots/slots_screen.gd",
	&"message": "res://src/ui/message/message_screen.gd",
	&"note": "res://src/ui/message/note_screen.gd",
	&"death": "res://src/ui/message/death_screen.gd",
	&"dialogue": "res://src/ui/message/dialogue_screen.gd",
	&"rest": "res://src/ui/rest/rest_screen.gd",
	&"level_up": "res://src/ui/rest/level_up_screen.gd",
	&"travel": "res://src/ui/rest/travel_screen.gd",
	&"pause": "res://src/ui/pause/pause_screen.gd",
	&"settings": "res://src/ui/settings/settings_screen.gd",
	&"shop": "res://src/ui/shop/shop_screen.gd",
	&"forge": "res://src/ui/shop/forge_screen.gd",
	&"ending": "res://src/ui/ending/ending_screen.gd",
}

var _stack: Array[UiScreen] = []
var _ids: Array[StringName] = []
var _notice: DisconnectedScreen  ## 切断の知らせ。積み重ねに入れず、暗転よりも手前に出す。無ければ null
var _navigator := UiNavigator.new()
var _dark: bool = false  ## 暗転に入ってから、明け始めるまで。画面の操作を受けない
var _fade_serial: int = 0
var _dark_time: float = 0.0  ## 読み込みの暗転が続いてからの秒
var _wait_age: float = -1.0  ## 支度中の表示を出してからの秒。出していなければ負
var _wait_label: Label
var _left: bool = false  ## 窓から離れている
var _reading := ReadBoard.new()
var _notices := Notices.new()

@onready var _hud: Hud = $Hud
@onready var _screens: Control = $Screens
@onready var _fader: ColorRect = $Fader


func _ready() -> void:
	# 後ろから: HUD、読む板、知らせ、画面、暗転
	_reading.name = "Reading"
	_notices.name = "Notices"
	_notices.set_anchors_preset(Control.PRESET_FULL_RECT)
	_notices.setup(_hud)
	for part: Control in [_reading, _notices]:
		add_child(part)
		move_child(part, _screens.get_index())
	_wait_label = Label.new()
	_wait_label.name = "WaitLabel"
	_wait_label.text = DataDB.get_text(&"loading_wait")
	_wait_label.theme = UiStyle.get_theme()
	_wait_label.theme_type_variation = &"UiNote"
	_wait_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_wait_label.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_wait_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_wait_label.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_wait_label.offset_left = -420.0
	_wait_label.offset_top = -WAIT_MARGIN.y - 48.0
	_wait_label.offset_right = -WAIT_MARGIN.x
	_wait_label.offset_bottom = -WAIT_MARGIN.y
	_wait_label.modulate.a = 0.0
	_wait_label.hide()
	add_child(_wait_label)
	move_child(_wait_label, _fader.get_index() + 1)
	InputDevice.gamepad_lost.connect(_on_gamepad_lost)
	InputDevice.kind_changed.connect(func(_kind: InputDevice.Kind) -> void: _sync_mouse())
	InputDevice.bindings_rescued.connect(_on_bindings_rescued)
	Game.mode_changed.connect(_on_mode_changed)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_left = true
		_pause_if_left()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_left = false


## 窓から離れている。離れた後に開く画面は、知らせを受け取れないので、ここで聞く。
func is_away() -> bool:
	return _left


# --- 積み重ね ---

func open_screen(id: StringName, params: Dictionary = {}) -> UiScreen:
	if id == DISCONNECTED:
		return _open_notice(params)
	var screen := _make_screen(id)
	screen.name = String(id)
	screen.ui = self
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_screens.theme = UiStyle.get_theme()
	_screens.add_child(screen)
	if screen.covers and not _stack.is_empty():
		_stack[-1].set_covered(true)
	_stack.append(screen)
	_ids.append(id)
	_navigator.reset()
	screen.open(params)
	screen.select(screen.get_first_focus() as UiItem, true)
	if screen.open_sound != &"":
		AudioManager.play_ui(screen.open_sound)
	_notify()
	return screen


## 切断の知らせは閉じない（答えたときだけ閉じる）。close_all も同じ。
func close_top() -> void:
	if _stack.is_empty():
		return
	if _stack[-1].close_sound != &"":
		AudioManager.play_ui(_stack[-1].close_sound)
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


## 確認の板を出し、答えを待つ。進むなら true。key は文言のキーで、ボタンは key_yes・key_no。
## values は文の中の {name} などに入れる。始めの選択は「やめる」側。
func ask(key: StringName, values: Dictionary = {}) -> bool:
	var board := open_screen(&"message", {
		"kind": "confirm", "text": DataDB.get_text(key).format(values),
		"accept": DataDB.get_text(key + "_yes"), "cancel": DataDB.get_text(key + "_no"),
	}) as MessageScreen
	return await board.answered


# --- 暗転 ---

## await できる。呼んだ瞬間から、明け始めるまで、画面の操作を受けない。
func fade_out(seconds: float) -> void:
	if not _dark:
		_dark_time = 0.0
	_dark = true
	_navigator.reset()
	await _fade_to(1.0, seconds)


## await できる。
func fade_in(seconds: float) -> void:
	_dark = false
	await _fade_to(0.0, seconds)


## 途中で別の暗転が始まったら、そこで戻る。
func _fade_to(alpha: float, seconds: float) -> void:
	_fade_serial += 1
	var serial := _fade_serial
	while seconds > 0.0 and _fader.color.a != alpha:
		await get_tree().process_frame
		if serial != _fade_serial:
			return
		_fader.color.a = move_toward(_fader.color.a, alpha, get_process_delta_time() / seconds)
	_fader.color.a = alpha


# --- お知らせ ---

## 左の小さな知らせ。文に {weapon_switch} などのボタンの絵を入れられる。icon が無ければ小さな鐘。
## 拾った物の名前は Events.item_gained から自分で出すので、呼ばなくてよい。
func show_toast(text: String, icon: Texture2D = null) -> void:
	_notices.add_toast(text, icon)


## 中央の大きな知らせ。kind は &"region" &"boss_down" &"bell"。重なったら順に出す。死亡だけは画面 death（DeathScreen）で、Game が開く。
func show_banner(kind: StringName, text: String) -> void:
	_notices.add_banner(kind, text)


## 碑文と、調べたときの短い文。操作は止めない（set_scripted は要らない）。source は読んだ物で、そこから離れると閉じる。
func show_reading(text: String, source: Node3D) -> void:
	_reading.open(text, source)


func is_reading() -> bool:
	return _reading.is_open()


# --- 操作 ---

func _process(delta: float) -> void:
	_update_wait(delta)
	if _is_listening():
		var step := _navigator.tick(delta)
		if step != Vector2i.ZERO:
			_stack[-1].on_move(step, _navigator.held)
		var tilt := Input.get_axis(&"look_up", &"look_down")
		if absf(tilt) > STICK_REST and not _stack.is_empty():
			_stack[-1].on_scroll(tilt * STICK_LINES * delta)


## 切断の知らせが出ている間は、知らせが先に受け取るので、ここへは来ない。
func _input(event: InputEvent) -> void:
	if _stack.is_empty():
		if is_reading() and _close_reading(event):
			get_viewport().set_input_as_handled()
		elif event.is_action_pressed(&"pause") and Game.get_mode() == Game.Mode.PLAYING:
			get_viewport().set_input_as_handled()
			open_screen(PAUSE)
		return
	if not _is_listening():
		return
	if event is InputEventMouseMotion:
		# 揺れでは選択を動かさない。マウスに持ち替えたと InputDevice が決めた後だけ
		if InputDevice.get_kind() == InputDevice.Kind.KEYBOARD:
			_stack[-1].hover((event as InputEventMouseMotion).position)
		return
	if event is InputEventMouseButton:
		_on_mouse_button(event as InputEventMouseButton)
		return
	var step := _navigator.feed(event)
	if step != Vector2i.ZERO:
		_stack[-1].on_move(step, 0.0)
		get_viewport().set_input_as_handled()
		return
	for action: StringName in [&"ui_accept", &"ui_cancel", &"ui_tab_left", &"ui_tab_right", &"ui_detail", PAUSE]:
		if event.is_action_pressed(action):
			get_viewport().set_input_as_handled()
			_do(action)
			return


## 読む板を閉じる押し方か。閉じた A は調べるに、B は回避に使わせない。ただし戦っている間の B は、閉じながら避ける。
## マウスのボタンでは閉じない（読みながら軽攻撃やガードを試せる）。
func _close_reading(event: InputEvent) -> bool:
	if Game.get_mode() != Game.Mode.PLAYING or event is InputEventMouse:
		return false
	var back := event.is_action_pressed(&"ui_cancel")
	if not back and not event.is_action_pressed(&"ui_accept") and not event.is_action_pressed(&"interact"):
		return false
	_reading.close()
	var spent: Array[StringName] = [&"interact"]
	if not _hud.is_fighting():
		spent.append(&"dodge")
	Game.get_player().get_input().ignore_until_released(spent)
	return true


func _on_mouse_button(event: InputEventMouseButton) -> void:
	if not event.pressed:
		return
	if event.button_index == MOUSE_BUTTON_LEFT:
		get_viewport().set_input_as_handled()
		var action := _stack[-1].click(event.position)
		if action != &"":
			_do(action)
	elif event.button_index == MOUSE_BUTTON_RIGHT:
		get_viewport().set_input_as_handled()
		_do(&"ui_cancel")
	elif event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		get_viewport().set_input_as_handled()
		_stack[-1].on_scroll(WHEEL_LINES if event.button_index == MOUSE_BUTTON_WHEEL_DOWN else -WHEEL_LINES)


func _do(action: StringName) -> void:
	var top := _stack[-1]
	match action:
		&"ui_accept":
			top.accept()
		&"ui_cancel":
			if top.on_cancel():
				AudioManager.play_ui(&"ui_cancel")
				_remove_top()
				_notify()
		PAUSE:  # ポーズは、開いたボタンでも閉じる
			if get_top() == PAUSE:
				_do(&"ui_cancel")
		&"ui_tab_left":
			top.on_tab(-1)
		&"ui_tab_right":
			top.on_tab(1)
		&"ui_detail":
			top.on_detail()


func _is_listening() -> bool:
	return _notice == null and not _dark and not _stack.is_empty()


## 暗転が長い時だけ「支度をしています」を出す。止まって見える動きは付けない（D-044）。
func _update_wait(delta: float) -> void:
	if _dark and Game.get_mode() == Game.Mode.LOADING:
		_dark_time += delta
		if _wait_age < 0.0 and _dark_time >= WAIT_SHOW and _fader.color.a >= 1.0:
			_wait_age = 0.0
			_wait_label.theme = UiStyle.get_theme()
			_wait_label.modulate.a = 0.85
			_wait_label.show()
		elif _wait_age >= 0.0:
			_wait_age += delta
		return
	_dark_time = 0.0
	if _wait_age < 0.0:
		return
	_wait_age += delta
	if _wait_age < WAIT_MIN:
		return
	_wait_label.modulate.a = move_toward(_wait_label.modulate.a, 0.0, delta / WAIT_FADE)
	if _wait_label.modulate.a <= 0.0:
		_wait_label.hide()
		_wait_age = -1.0


# --- 中身 ---

func _make_screen(id: StringName) -> UiScreen:
	assert(SCREENS.has(id) and ResourceLoader.exists(SCREENS[id]), "UiRoot: missing screen %s" % id)
	var file := load(SCREENS[id])
	return (file as PackedScene).instantiate() as UiScreen if file is PackedScene else (file as GDScript).new() as UiScreen


## 使っていたコントローラーが外れた。遊んでいる間なら止める。会話・休息・死亡・題の画面では、知らせだけを重ねる。
func _on_gamepad_lost() -> void:
	if _notice == null:
		(open_screen(DISCONNECTED) as DisconnectedScreen).answered.connect(_on_reconnected)


func _on_bindings_rescued() -> void:
	AudioManager.play_ui(&"ui_accept")
	show_toast(DataDB.get_text(&"bind_rescued"))


## 遊びを止めているのがこの知らせだけなら、いきなり動き出さないよう、ポーズを開いて戻る（ui.md 6.12）。
## 出ている間に復帰や休息が終わって、遊びに戻っていたときも同じ。
func _on_reconnected() -> void:
	_notice.close()
	_notice = null
	if Game.get_mode() == Game.Mode.PAUSED and _stack.is_empty():
		open_screen(PAUSE)
	else:
		_notify()


## 暗転（Fader）より後ろに足すので、いちばん手前に描かれ、入力もいちばん先に受ける。
func _open_notice(params: Dictionary) -> UiScreen:
	if _notice == null:
		_navigator.reset()
		_notice = DisconnectedScreen.new()
		_notice.name = String(DISCONNECTED)
		_notice.ui = self
		_notice.set_anchors_preset(Control.PRESET_FULL_RECT)
		add_child(_notice)
		_notice.open(params)
		_notify()
	return _notice


## 閉じた画面は、消える動きの後に自分で消える。
func _remove_top() -> void:
	_ids.pop_back()
	var screen: UiScreen = _stack.pop_back()
	_navigator.reset()
	if screen.covers and not _stack.is_empty():
		_stack[-1].set_covered(false)
	screen.close()


func _notify() -> void:
	if OS.is_debug_build():
		print("UiRoot: 画面 [%s]%s" % [", ".join(_ids), " + 切断の知らせ" if _notice != null else ""])
	_sync_pause()
	_sync_mouse()
	screen_changed.emit(get_top())


## 時間を止める画面が 1 つでもあれば止める。Game が、遊んでいる間かどうかを見て決める。
func _sync_pause() -> void:
	Game.set_paused(_notice != null or _stack.any(func(screen: UiScreen) -> bool: return screen.pauses_game))


## 演出がひとりでに終わって遊びに戻ったときも、画面や知らせが出ていれば止める。
func _on_mode_changed(mode: Game.Mode) -> void:
	if mode == Game.Mode.PLAYING:
		_sync_pause.call_deferred()
		_pause_if_left.call_deferred()
	_sync_mouse.call_deferred()


## 窓から離れている間は、遊びを進めない。休息や死亡の途中で離れたら、遊びに戻った所で止める。
## マウスを捕まえていない確認用の場面（capture_mouse が false）では止めない。
func _pause_if_left() -> void:
	var is_real := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or DisplayServer.get_name() == "headless"
	if _left and is_real and _notice == null and _stack.is_empty() and Game.get_mode() == Game.Mode.PLAYING:
		open_screen(PAUSE)


## 画面が出ている間、コントローラーで操作していればマウスの矢印を消す。遊んでいる間と死亡の矢印は CameraInput が決める。
func _sync_mouse() -> void:
	if get_top() == ENDING:  # 眺めるだけの画面。矢印は要らない
		Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
		return
	if get_top() in [&"", DEATH] or Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		return
	var wanted := Input.MOUSE_MODE_VISIBLE if InputDevice.get_kind() == InputDevice.Kind.KEYBOARD else Input.MOUSE_MODE_HIDDEN
	if Input.mouse_mode != wanted:
		Input.mouse_mode = wanted
