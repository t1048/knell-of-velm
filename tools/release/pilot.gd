extends Node
## 書き出した exe を外から動かす操作役。exe には入らない。check_exe.py が、exe の隣の override.cfg から autoload として読ませる。
## 入力は、キーの InputEvent をゲームへ渡す（窓や、この PC のマウスは奪わない）。区域へ移るのだけは Game の関数を呼ぶ。
## 記録は「P|」で始まる行。user:// が確認用のフォルダでなければ、何もせずに終わる。

const MARK := "knell_rel1"  ## 確認用の user:// に必ず入っている名前
const TIMEOUT := 70.0

var _began: float  ## exe を起動した時刻
var _slowest: float = 0.0
var _last: int = 0
var _errors: int = 0
var _over: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not OS.get_user_data_dir().contains(MARK):
		print("P| 止めた: user:// が確認用でない ", OS.get_user_data_dir())
		get_tree().quit(3)
		return
	_began = float(_arg("--began="))
	DirAccess.make_dir_recursive_absolute("user://shots")
	_say("操作役 %s / debug %s / %s / %s" % [_arg("--pilot="), OS.is_debug_build(), RenderingServer.get_video_adapter_name(), RenderingServer.get_current_rendering_driver_name()])
	get_tree().create_timer(TIMEOUT, true, false, true).timeout.connect(func() -> void:
		_say("時間切れ")
		_finish(1))
	_run.call_deferred()


func _process(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	if _last != 0:
		_slowest = maxf(_slowest, (now - _last) / 1000.0)
	_last = now


func _run() -> void:
	await _until(func() -> bool: return is_instance_valid(Game._main))
	(Game._main.get_node("World/CameraRig/Input") as CameraInput).capture_mouse = false
	await _title()
	_say("題が明けた")
	await _shot("title")
	match _arg("--pilot="):
		"first": await _first()
		"second": await _second()
		"timing":
			var backdrop := _top().find_children("*", "TitleBackdrop", true, false)[0] as TitleBackdrop
			await _until(func() -> bool: return backdrop._picture.modulate.a > 0.0)
			_say("題の背景が見え始めた。ここまでの最長の 1 コマ %.0f ms" % _slowest)
			await _wait(2.0)
			await _journey("新しい旅")
		"forge":
			await _journey("新しい旅")
			await _to_tolk()
			await _shot("forge")
	_finish()


## 新しい旅、4 区域、店、設定、続きから。
func _first() -> void:
	await _journey("新しい旅")
	var from := _player().global_position
	_key(KEY_W, true)
	await _wait(2.0)
	_key(KEY_W, false)
	_say("W を 2 秒押した: %.1f m 進んだ" % from.distance_to(_player().global_position))
	await _shot("a_shore")
	for row: Array in [["b_town", "bell_b1"], ["c_crypt", "bell_c1"], ["d_tower", "bell_d1"]]:
		await _go(row[0], row[1])
	await _shop()
	await _tap(KEY_ESCAPE)
	await _wait(0.5)
	await _shot("pause")
	_say("ポーズの画面: %s / 止まっている %s" % [Game.get_ui().get_top(), get_tree().paused])
	await _pick("タイトルへ戻る")
	await _wait(0.4)
	await _tap(KEY_RIGHT)  # 始めは「やめる」が選ばれている
	await _tap(KEY_ENTER)
	await _title()
	await _wait(0.5)
	await _settings()
	await _journey("続きから")
	await _shot("resume")
	SaveManager.request_autosave()
	await _wait(1.0)


## 起動し直した後。設定と記録が残っているか、結末が始まるか。
func _second() -> void:
	_say("残っている設定: 音楽 %s" % Settings.get_value(&"audio/music"))
	await _journey("続きから")
	await _go("d_tower", "ending_resume")
	Game.prepare_ending(&"silence")
	await _wait(1.0)
	_slowest = 0.0
	Game.play_ending(&"silence")
	await _until(func() -> bool: return Game.get_ui().get_top() == &"ending")
	for index: int in 3:
		await _wait(5.0)
		await _shot("ending_%d" % index)
	_say("結末: %s / 画面 %s / 最長の 1 コマ %.0f ms" % [Game.Mode.find_key(Game.get_mode()), Game.get_ui().get_top(), _slowest])


func _journey(row: String) -> void:
	var at := Time.get_ticks_msec()
	_slowest = 0.0
	await _pick(row)
	await _until(func() -> bool: return Game.get_mode() == Game.Mode.PLAYING)
	var dark := (Time.get_ticks_msec() - at) / 1000.0
	await _until(_is_bright)
	_say("%s: 押してから操作できるまで %.2f 秒、明け切るまで %.2f 秒、最長の 1 コマ %.0f ms、%s %s" % [
		row, dark, (Time.get_ticks_msec() - at) / 1000.0, _slowest, _region(), _player().global_position.snappedf(0.1)])
	await _wait(1.0)


func _go(region: String, spot: String) -> void:
	_slowest = 0.0
	var at := Time.get_ticks_msec()
	await Game.go_to(StringName(region), StringName(spot))
	await _until(func() -> bool: return Game.get_mode() == Game.Mode.PLAYING and _is_bright())
	await _wait(1.5)
	var level := Game.get_loader().get_current()
	_say("%s へ: %.2f 秒、今の区域 %s、位置 %s、床の上 %s、敵 %d、最長の 1 コマ %.0f ms、曲 %s" % [
		region, (Time.get_ticks_msec() - at) / 1000.0 - 1.5, _region(), _player().global_position.snappedf(0.1),
		_player().is_on_floor(), level.find_children("*", "EnemyBase", true, false).size(), _slowest, _playing()])
	await _shot(region + "_" + spot)


func _to_tolk() -> void:
	await _go("b_town", "bell_b1")
	for npc: Node in Game.get_loader().get_current().find_children("*", "Npc", true, false):
		if (npc as Npc).npc_id == &"tolk":
			var front := (npc as Npc).global_transform.translated_local(Vector3(0, 0.05, 1.3))
			_player().spawn_at(Transform3D(front.basis, front.origin))
			Game.get_camera().snap_behind()
	await _wait(1.0)


## トルクに話しかけて、店を開き、1 つ買う。
func _shop() -> void:
	await _to_tolk()
	GameState.add_echoes(3000)
	await _tap(KEY_E)
	for index: int in 14:
		await _wait(0.7)
		if Game.get_ui().get_top() == &"shop":
			break
		if index == 1:
			await _shot("talk")
		await _tap(KEY_E)
	await _wait(0.6)
	var before := GameState.get_echoes()
	await _tap(KEY_ENTER)
	await _wait(0.5)
	await _shot("shop")
	_say("店: 画面 %s、残響 %d → %d" % [Game.get_ui().get_top(), before, GameState.get_echoes()])
	await _tap(KEY_ESCAPE)
	await _until(func() -> bool: return Game.get_mode() == Game.Mode.PLAYING)


## 音の札で、曲の大きさを 2 歩下げる。
func _settings() -> void:
	await _pick("設定")
	await _wait(0.6)
	await _tap(KEY_X)
	await _wait(0.3)
	await _tap(KEY_DOWN)
	await _tap(KEY_LEFT)
	await _wait(0.2)
	await _tap(KEY_LEFT)
	await _wait(1.6)
	await _shot("settings")
	_say("設定: 選んだ行 %s、音楽 %s、ファイル %s" % [(_top().get_selected() as SettingRow).key, Settings.get_value(&"audio/music"),
		FileAccess.file_exists("user://settings.cfg")])
	await _tap(KEY_ESCAPE)
	await _until(func() -> bool: return Game.get_ui().get_top() == &"title")
	await _wait(0.5)


# --- 部品 ---

func _arg(prefix: String) -> String:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return ""


func _say(text: String) -> void:
	print("P| %6.2f %s" % [Time.get_unix_time_from_system() - _began, text])


func _finish(code: int = 0) -> void:
	if not _over:
		_over = true
		_say("終わり")
		AudioManager.stop_all()
		get_tree().quit(code)


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


func _until(done: Callable) -> void:
	while not done.call():
		await get_tree().process_frame


func _title() -> void:
	await _until(func() -> bool: return Game.get_mode() == Game.Mode.TITLE and Game.get_ui().get_top() == &"title" and _is_bright())
	await RenderingServer.frame_post_draw


func _is_bright() -> bool:
	return Game.get_ui()._fader.color.a == 0.0


func _region() -> StringName:
	var level := Game.get_loader().get_current()
	return level.region_id if level != null else &"-"


func _player() -> Player:
	return Game.get_player()


func _top() -> UiScreen:
	return Game.get_ui()._stack[-1]


## 今鳴っている長い音（曲と環境音）の数。
func _playing() -> int:
	return AudioManager.find_children("*", "AudioStreamPlayer", true, false).filter(func(node: Node) -> bool:
		return (node as AudioStreamPlayer).playing).size()


func _key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)


func _tap(code: Key) -> void:
	_key(code, true)
	await _wait(0.06)
	_key(code, false)
	await _wait(0.06)


## 画面の項目を選んで決定する。今の札に無ければ、次の札を見る。どこにも無ければ、そこで終わる。
func _pick(text: String) -> void:
	for tab: int in 5:
		for item: UiItem in _top().get_items():
			if item.text == text:
				_top().select(item)
				await _tap(KEY_ENTER)
				return
		await _tap(KEY_X)
		await _wait(0.2)
	_say("項目が無い: " + text)
	_finish(1)
	await get_tree().create_timer(60.0).timeout


func _shot(id: String) -> void:
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	image.save_jpg("user://shots/%s_%s.jpg" % [_arg("--pilot="), id], 0.9)
