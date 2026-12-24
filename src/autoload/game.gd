extends Node
## 進行の流れ（architecture.md 3.3・8.2）。タイトル・開始・死亡・休息・移動・結末・ポーズ。
# STUB: GAM-1 … 今はタイトルの表示、ポーズと演出の切り替え、区域と灯鐘への移動、休息、死亡で残響を落とす所まで、debug の直接起動だけ。

@warning_ignore_start("unused_parameter")

signal mode_changed(mode: Mode)

enum Mode { TITLE, LOADING, PLAYING, PAUSED, SCRIPTED, DEAD, ENDING }

const LEVEL_ARG := "--level="  ## 区域の ID か test_room。debug ビルドだけ
const SPOT_ARG := "--at="  ## 始める所。Markers の下の名前か、灯鐘の ID。書かなければ区域の開始点
const PLAYER_SCENE := "res://src/player/player.tscn"
const START := &"start"  ## 開始点の印の、いつもの名前
const FADE_SECONDS := 0.4
const REST_SCREEN := &"rest"
# STUB: UI-4 … 灯鐘のメニュー（src/ui/rest/rest_screen.gd）ができたら使わなくなる。消してよい。
const REST_SECONDS := 1.2  ## メニューが無い間、ひざまずいている秒

var _mode := Mode.TITLE
var _main: Node
var _player: Player
var _resting: bool = false  ## 灯鐘を打ってから、立ち始めるまで
var _menu_open: bool = false  ## 休息のメニューを開いている


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	Events.player_died.connect(_on_player_died)
	Events.enemy_died.connect(_on_enemy_died)


## main.gd が起動時に 1 回呼ぶ。ここからタイトルか、--level の区域へ進む。
func register_main(main: Node) -> void:
	_main = main
	if get_ui() != null:
		get_ui().screen_changed.connect(_on_screen_changed)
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


## 休息の始め。灯鐘（RestBell）が、鳴った瞬間に呼ぶ。主人公がひざまずいたら画面 rest を開き、画面が全部閉じたら立たせる。
func rest_at(bell_id: StringName) -> void:
	if _mode != Mode.PLAYING or _player == null:
		return
	_resting = true
	set_scripted(true)
	GameState.set_last_bell(bell_id)
	GameState.refill()
	_player.restore()
	get_loader().get_current().reset_actors()
	Events.bell_rested.emit(bell_id)
	SaveManager.request_autosave()
	while _player.get_state() == Player.INTERACT and not _player.is_kneeling():
		await get_tree().physics_frame
	if not _resting or _mode != Mode.SCRIPTED:
		_resting = false
	elif _player.is_kneeling() and ResourceLoader.exists(UiRoot.SCREENS[REST_SCREEN]):
		get_ui().open_screen(REST_SCREEN, {"bell": bell_id})
		_menu_open = true
	else:
		await get_tree().create_timer(REST_SECONDS, false, true).timeout
		finish_rest()


## 休息の終わり。立ち終わると操作が戻る。画面 rest は閉じるだけでよい（閉じたことは、ここで見ている）。
func finish_rest() -> void:
	if not _resting:
		return
	_resting = false
	_menu_open = false
	if _player.is_kneeling():
		await _player.stand_up()
	set_scripted(false)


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


## 残響は、倒れたその場で落とす（save.md 2 章）。直後に終了しても取り消せない。
# STUB: GAM-1 … Mode.DEAD、知らせ、暗転、復帰はまだ無い。
func _on_player_died(_position: Vector3) -> void:
	if _player == null:
		return
	var ground := _player.get_safe_ground()
	GameState.drop_echoes(ground.get_region(), ground.get_position())
	SaveManager.request_autosave(true)


## 通常の敵の残響。ボスの分は、倒した印と同じフレームで、ボスの側が足す（save.md 2 章）。
func _on_enemy_died(enemy: EnemyBase, echoes: int) -> void:
	if not enemy is BossBase:
		GameState.add_echoes(echoes)


func _on_screen_changed(top: StringName) -> void:
	if _menu_open and top == &"":
		finish_rest()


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
