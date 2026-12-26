extends SceneTree
## 音量既定値（60% / 0.6）と初回起動・リセット時の AudioServer 適用を検証するヘッドレス確認スクリプト。
## 使い方: godot.ps1 --headless --path D:/Document/repo/knell-of-velm --script res://tools/verify_audio_defaults.gd

const TIMEOUT_SEC := 30.0
const EXPECTED_LINEAR := 0.6
const EXPECTED_PERCENT := 60
const DB_EPSILON := 0.01
const AUDIO_KEYS: Array[StringName] = [
	&"audio/master",
	&"audio/music",
	&"audio/sfx",
	&"audio/ambience",
]
const ATTENUATED_BUSES: Array[StringName] = [
	&"Master",
	&"Music",
	&"Ambience",
	&"SFX",
	&"UI",
]

var _done: bool = false
var _failures: int = 0


func _initialize() -> void:
	create_timer(TIMEOUT_SEC).timeout.connect(_on_timeout)
	_run.call_deferred()


func _on_timeout() -> void:
	if _done:
		return
	_done = true
	printerr("FAIL: verify_audio_defaults timed out")
	AudioManager.stop_all()
	quit(1)


func _check(cond: bool, message: String) -> void:
	if not cond:
		_failures += 1
		printerr("FAIL: " + message)


func _expected_db(value: float) -> float:
	return maxf(linear_to_db(value * value), AudioMixer.SILENT)


func _run() -> void:
	var expected_db := _expected_db(EXPECTED_LINEAR)

	# 1. Settings.DEFAULTS / get_default / fit / UI 表示パーセント
	for key: StringName in AUDIO_KEYS:
		var def_val := float(Settings.get_default(key))
		_check(is_equal_approx(def_val, EXPECTED_LINEAR),
			"default %s expected %.3f got %.3f" % [key, EXPECTED_LINEAR, def_val])
		var fitted := float(Settings.fit(key, EXPECTED_LINEAR))
		_check(is_equal_approx(fitted, EXPECTED_LINEAR),
			"fit(%s, 0.6) expected %.3f got %.3f" % [key, EXPECTED_LINEAR, fitted])
		_check(roundi(def_val * 100.0) == EXPECTED_PERCENT,
			"display percent %s expected %d got %d" % [key, EXPECTED_PERCENT, roundi(def_val * 100.0)])

	# 2. default_bus_layout.tres の初期 dB と send 先（Room は SFX 配下で 0.0 dB、UI は Master 配下で -8.87395 dB）
	var layout := ResourceLoader.load("res://default_bus_layout.tres") as AudioBusLayout
	_check(layout != null, "failed to load res://default_bus_layout.tres")
	if layout != null:
		var bus_db := {}
		var bus_send := {}
		for idx: int in range(6):
			var raw_name: Variant = layout.get("bus/%d/name" % idx)
			if raw_name == null:
				continue
			var bus_name := StringName(str(raw_name))
			bus_db[bus_name] = float(layout.get("bus/%d/volume_db" % idx))
			bus_send[bus_name] = StringName(str(layout.get("bus/%d/send" % idx)))
		for bus: StringName in ATTENUATED_BUSES:
			_check(bus_db.has(bus), "layout missing bus %s" % bus)
			if bus_db.has(bus):
				var db := float(bus_db[bus])
				_check(absf(db - expected_db) <= DB_EPSILON,
					"layout %s volume_db expected %.5f got %.5f" % [bus, expected_db, db])
		_check(bus_db.has(&"Room") and absf(float(bus_db[&"Room"])) <= DB_EPSILON,
			"layout Room volume_db expected 0.0 got %s" % str(bus_db.get(&"Room")))
		_check(bus_send.get(&"Room", &"") == &"SFX",
			"layout Room send expected SFX got %s" % str(bus_send.get(&"Room")))
		_check(bus_send.get(&"UI", &"") == &"Master",
			"layout UI send expected Master got %s" % str(bus_send.get(&"UI")))

	# 3. 初回起動（未保存状態）の Settings 値と AudioServer 適用状態
	var has_saved_file := FileAccess.file_exists(SettingsFile.PATH) or FileAccess.file_exists(SettingsFile.BAK)
	if not has_saved_file:
		for key: StringName in AUDIO_KEYS:
			var cur := float(Settings.get_value(key))
			_check(is_equal_approx(cur, EXPECTED_LINEAR),
				"fresh boot %s expected %.3f got %.3f" % [key, EXPECTED_LINEAR, cur])
		for bus: StringName in ATTENUATED_BUSES:
			var idx := AudioServer.get_bus_index(bus)
			var db := AudioServer.get_bus_volume_db(idx)
			_check(absf(db - expected_db) <= DB_EPSILON,
				"fresh boot AudioServer %s expected %.5f got %.5f" % [bus, expected_db, db])
			_check(not AudioServer.is_bus_mute(idx),
				"fresh boot AudioServer %s should not be muted" % bus)
		var room_idx := AudioServer.get_bus_index(&"Room")
		_check(absf(AudioServer.get_bus_volume_db(room_idx)) <= DB_EPSILON,
			"fresh boot AudioServer Room expected 0.0 got %.5f" % AudioServer.get_bus_volume_db(room_idx))

	# 4. 変更 → リセット（Settings.reset_section(&"audio")）で 4 チャンネルすべて 0.6 へ復帰すること
	# 既存の user://settings.cfg を上書きしないようにロックしてから検証する
	var orig_values: Dictionary = Settings._values.duplicate(true)
	var orig_locked: bool = Settings._locked
	var orig_unsaved: bool = Settings._unsaved
	Settings._locked = true

	Settings.set_value(&"audio/master", 1.0)
	Settings.set_value(&"audio/music", 0.2)
	Settings.set_value(&"audio/sfx", 0.0)
	Settings.set_value(&"audio/ambience", 0.85)
	_check(AudioServer.is_bus_mute(AudioServer.get_bus_index(&"SFX")), "SFX should mute at 0.0")
	_check(AudioServer.is_bus_mute(AudioServer.get_bus_index(&"UI")), "UI should mute at sfx=0.0")

	Settings.reset_section(&"audio")
	for key: StringName in AUDIO_KEYS:
		var after_reset := float(Settings.get_value(key))
		_check(is_equal_approx(after_reset, EXPECTED_LINEAR),
			"after reset %s expected %.3f got %.3f" % [key, EXPECTED_LINEAR, after_reset])
	for bus: StringName in ATTENUATED_BUSES:
		var idx := AudioServer.get_bus_index(bus)
		var db := AudioServer.get_bus_volume_db(idx)
		_check(absf(db - expected_db) <= DB_EPSILON,
			"after reset AudioServer %s expected %.5f got %.5f" % [bus, expected_db, db])
		_check(not AudioServer.is_bus_mute(idx),
			"after reset AudioServer %s should not be muted" % bus)
	var room_after := AudioServer.get_bus_volume_db(AudioServer.get_bus_index(&"Room"))
	_check(absf(room_after) <= DB_EPSILON,
		"after reset AudioServer Room expected 0.0 got %.5f" % room_after)

	# 元のインメモリ状態へ戻す（ディスクへは書かない）
	for key: StringName in AUDIO_KEYS:
		Settings.set_value(key, orig_values[key])
	Settings._unsaved = orig_unsaved
	Settings._locked = orig_locked

	_done = true
	AudioManager.stop_all()
	if _failures == 0:
		print("PASS: verify_audio_defaults (fresh_checked=%s, expected_db=%.5f)" % [not has_saved_file, expected_db])
		quit(0)
	else:
		printerr("FAIL: verify_audio_defaults (%d failures)" % _failures)
		quit(1)
