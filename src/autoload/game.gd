extends Node
## 進行の流れ（architecture.md 3.3・8.2）。タイトル・開始・死亡・休息・移動・結末・ポーズ。
# STUB: GAM-1 … 今はタイトルの表示、ポーズと演出の切り替え、区域と灯鐘への移動、debug の直接起動だけ。

@warning_ignore_start("unused_parameter")

signal mode_changed(mode: Mode)

enum Mode { TITLE, LOADING, PLAYING, PAUSED, SCRIPTED, DEAD, ENDING }

const LEVEL_ARG := "--level="  ## 区域の ID か test_room。debug ビルドだけ
const SPOT_ARG := "--at="  ## 始める所。Markers の下の名前か、灯鐘の ID。書かなければ区域の開始点
const PLAYER_SCENE := "res://src/player/player.tscn"
const START := &"start"  ## 開始点の印の、いつもの名前
const FADE_SECONDS := 0.4

var _mode := Mode.TITLE
var _main: Node
var _player: Player


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


## main.gd が起動時に 1 回呼ぶ。ここからタイトルか、--level の区域へ進む。
func register_main(main: Node) -> void:
	_main = main
	var level_id := _get_debug_arg(LEVEL_ARG)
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


## 灯鐘の移動。暗転して、その灯鐘の前に立つ。
func travel_to(bell_id: StringName) -> void:
	var region_id := ProgressData.find_region(bell_id)
	if region_id == &"":
		push_error("Game: data/regions.json に無い灯鐘: " + bell_id)
		return
	await go_to(region_id, bell_id)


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


## 暗転して、区域 region_id の spot_id（灯鐘の ID か Markers の名前）に主人公を置く。await できる。
## 灯鐘の移動・復帰・続きから・はじめるの共通の道。敵は戻る。開けなければタイトルへ。
func go_to(region_id: StringName, spot_id: StringName) -> void:
	if _mode == Mode.LOADING:
		return
	_set_mode(Mode.LOADING)
	@warning_ignore("redundant_await")
	await get_ui().fade_out(FADE_SECONDS)
	var placed: bool = await _place_player(region_id, spot_id)
	if not placed:
		return_to_title()
	@warning_ignore("redundant_await")
	await get_ui().fade_in(FADE_SECONDS)
	if placed:
		_set_mode(Mode.PLAYING)


## 区域を開き、床と敵がそろってから立たせる。その間、体は止めておく（床の無い所で落ちない）。
func _place_player(region_id: StringName, spot_id: StringName) -> bool:
	var actors := _get_part(^"World/Actors")
	await get_tree().process_frame  # 体の _physics_process の途中で止めない
	actors.process_mode = Node.PROCESS_MODE_DISABLED
	await get_loader().enter_region(region_id)
	actors.process_mode = Node.PROCESS_MODE_INHERIT
	var level := get_loader().get_current()
	if level == null or level.region_id != region_id:
		return false
	var fresh := _player == null
	if fresh:
		_player = _instantiate(PLAYER_SCENE) as Player
		actors.add_child(_player)
	_player.spawn_at(level.find_free_spot(level.get_spawn_point(spot_id)))
	if fresh:
		get_camera().setup(_player)
	get_camera().snap_behind()
	return true


func _get_debug_arg(prefix: String) -> StringName:
	if OS.is_debug_build():
		for arg: String in OS.get_cmdline_user_args():
			if arg.begins_with(prefix):
				return StringName(arg.trim_prefix(prefix))
	return &""


## タイトルを飛ばして区域を直接開く。始める所: --at → 区域の開始点 → 最初の灯鐘 → 印 start。
func _start_debug_level(level_id: StringName) -> void:
	var spot := _get_debug_arg(SPOT_ARG)
	if spot == &"" and DataDB.get_ids(&"region").has(level_id):
		var region := DataDB.get_region(level_id)
		spot = region.start_marker
		if spot == &"" and not region.bells.is_empty():
			spot = region.bells.keys()[0]
	await go_to(level_id, spot if spot != &"" else START)


## シーンがまだ無ければ null。
func _instantiate(path: String) -> Node:
	return (load(path) as PackedScene).instantiate() if ResourceLoader.exists(path) else null
