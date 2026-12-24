extends Node
## 進行の流れ（architecture.md 3.3・8.2）。タイトル・開始・死亡・休息・移動・結末・ポーズ。
# STUB: GAM-1 … 今はタイトルの表示、ポーズと演出の切り替え、debug の直接起動だけ。

@warning_ignore_start("unused_parameter")

signal mode_changed(mode: Mode)

enum Mode { TITLE, LOADING, PLAYING, PAUSED, SCRIPTED, DEAD, ENDING }

const LEVEL_ARG := "--level="
const PLAYER_SCENE := "res://src/player/player.tscn"
const TEST_ROOM := &"test_room"
const TEST_ROOM_SCENE := "res://src/main/test_room.tscn"
const TEST_START := &"start"  ## test_room の Markers の下の名前

var _mode := Mode.TITLE
var _main: Node
var _player: Player


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


## main.gd が起動時に 1 回呼ぶ。ここからタイトルか、--level の区域へ進む。
func register_main(main: Node) -> void:
	_main = main
	var level_id := _get_debug_level()
	if level_id == &"":
		return_to_title()
	else:
		_start_debug_level(level_id)


func get_mode() -> Mode:
	return _mode


## いなければ null。
func get_player() -> Player:
	return _player


func get_camera() -> CameraRig:
	return _get_part(^"World/CameraRig") as CameraRig


func get_ui() -> UiRoot:
	return _get_part(^"UiRoot") as UiRoot


func get_loader() -> LevelLoader:
	return _get_part(^"World/LevelLoader") as LevelLoader


func new_game(slot: int) -> void:
	pass


func continue_game(slot: int) -> void:
	pass


func return_to_title() -> void:
	get_tree().paused = false
	_set_mode(Mode.TITLE)
	var ui := get_ui()
	if ui != null:
		ui.close_all()
		ui.open_screen(&"title")


## PLAYING と PAUSED の間だけ。
func set_paused(paused: bool) -> void:
	if _mode != (Mode.PLAYING if paused else Mode.PAUSED):
		return
	get_tree().paused = paused
	_set_mode(Mode.PAUSED if paused else Mode.PLAYING)


## 会話・休息・演出の間は true。操作を止める。PLAYING と SCRIPTED の間だけ。
func set_scripted(active: bool) -> void:
	if _mode == (Mode.PLAYING if active else Mode.SCRIPTED):
		_set_mode(Mode.SCRIPTED if active else Mode.PLAYING)


func rest_at(bell_id: StringName) -> void:
	pass


func finish_rest() -> void:
	pass


func travel_to(bell_id: StringName) -> void:
	pass


## &"knell"（弔鐘）か &"silence"（沈黙）。
func play_ending(ending_id: StringName) -> void:
	pass


func quit_game() -> void:
	AudioManager.stop_all()
	get_tree().quit()


func _set_mode(mode: Mode) -> void:
	_mode = mode
	if OS.is_debug_build():
		print("Game: ", Mode.find_key(mode))
	mode_changed.emit(mode)


## main.tscn の決まった場所（architecture.md 3.2）。起動シーンが無ければ null。
func _get_part(path: NodePath) -> Node:
	return _main.get_node_or_null(path) if is_instance_valid(_main) else null


func _get_debug_level() -> StringName:
	if OS.is_debug_build():
		for arg: String in OS.get_cmdline_user_args():
			if arg.begins_with(LEVEL_ARG):
				return StringName(arg.trim_prefix(LEVEL_ARG))
	return &""


## タイトルを飛ばして区域を直接開く。主人公のシーンがあれば開始点に置く。
func _start_debug_level(level_id: StringName) -> void:
	_set_mode(Mode.LOADING)
	@warning_ignore("redundant_await")
	await get_loader().enter_region(level_id)
	var level := get_loader().get_current()
	if level == null and level_id == TEST_ROOM:
		level = _add_test_room()
	if level == null:
		push_warning("Game: --level の区域が開けない: " + level_id)
	_player = _add_player(level)
	if _player != null:
		get_camera().setup(_player)
		get_camera().snap_behind()
	_set_mode(Mode.PLAYING)


# STUB: WLD-2 … LevelLoader が test_room を開けるようになったら消す。
func _add_test_room() -> LevelRoot:
	var level := _instantiate(TEST_ROOM_SCENE) as LevelRoot
	if level != null:
		_get_part(^"World/Levels").add_child(level)
	return level


func _add_player(level: LevelRoot) -> Player:
	var player := _instantiate(PLAYER_SCENE) as Player
	if player != null:
		_get_part(^"World/Actors").add_child(player)
		player.spawn_at(Transform3D.IDENTITY if level == null else level.get_marker(TEST_START))
	return player


## シーンがまだ無ければ null。
func _instantiate(path: String) -> Node:
	return (load(path) as PackedScene).instantiate() if ResourceLoader.exists(path) else null
