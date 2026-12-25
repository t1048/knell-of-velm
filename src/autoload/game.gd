extends Node
## 進行の流れ（architecture.md 3.3・8.2）。タイトル・開始・死亡・休息・移動・結末・ポーズ。
## 時間の掛かる流れは _begin_run の番号を持つ。新しい流れが始まったら、古いほうは await の後で番号の違いに気づいてやめる。

signal mode_changed(mode: Mode)

enum Mode { TITLE, LOADING, PLAYING, PAUSED, SCRIPTED, DEAD, ENDING }

const LEVEL_ARG := "--level="  ## 区域の ID か test_room。debug ビルドだけ
const SPOT_ARG := "--at="  ## 始める所。Markers の下の名前か、灯鐘の ID。書かなければ区域の開始点
const PLAYER_SCENE := "res://src/player/player.tscn"
const START := &"start"  ## 開始点の印の、いつもの名前
const FADE_SECONDS := 0.4
const JOURNEY_FADE := Vector2(0.8, 1.2)  ## 旅の始まり。暗くなる秒と、明ける秒
const RESPAWN_FADE := Vector2(0.5, 0.7)
const TRAVEL_FADE := Vector2(0.7, 0.8)  ## 灯鐘を渡る
const TITLE_FADE := Vector2(0.5, 0.5)
const DARK_SECONDS := 0.25  ## 置いてから明け始めるまで。敵とカメラが落ち着くのを待つ
const WARM_LIMIT := 60  ## 用意を待つ上限 フレーム。終わらなくても必ず明ける
const DEATH_WAIT := 1.0  ## 倒れてから、死亡の画面まで。残りの長さは DeathScreen が決める
const DEATH_SCREEN := &"death"
const REST_SCREEN := &"rest"
const ENDING_FADE := 1.0  ## 結末の始め。全部の音が消える秒と同じ（story.md 9.4）
const ENDING_REGION := &"d_tower"
const ENDING_SPOT := &"ending_resume"  ## 結末の後の「続きから」で立つ印。大鐘の間の前
const ENDING_SPOT_OLD := &"read_stairs"  ## その印がまだ無い間の代わり（大階段の上）
const ENDING_FLAG := &"d.ending.resume"  ## 立っている間は、最後の灯鐘でなく ENDING_SPOT から始まる。灯鐘を打つか渡るか、別の区域に入ると下りる

var _mode := Mode.TITLE
var _main: Node
var _player: Player
var _resting: bool = false  ## 灯鐘を打ってから、立ち始めるまで
var _menu_open: bool = false  ## 休息のメニューを開いている
var _run: int = 0  ## 今の流れの番号
var _ending: EndingStage  ## 流れている結末の場面。無ければ null
var _debug_start: Array[StringName] = []  ## --level で始めた区域と場所。灯鐘を打つまでは、倒れてもここへ戻る


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	Events.player_died.connect(_on_player_died)
	Events.enemy_died.connect(_on_enemy_died)
	# 拾得・扉・近道・ボス・区域の移動。写すのは次のフレームなので、同じフレームで変えた物は全部入る（save.md 2 章）。
	Events.item_gained.connect(SaveManager.request_autosave.unbind(2))
	Events.flag_changed.connect(SaveManager.request_autosave.unbind(2))
	Events.boss_ended.connect(SaveManager.request_autosave.unbind(2))
	Events.region_entered.connect(SaveManager.request_autosave.unbind(1))
	Events.region_entered.connect(_on_region_entered)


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


## 新しい旅。枠にあった物は消える。最初の記録が書けなくても始まり、SaveManager が後で書き直す。タイトルからだけ。
func new_game(slot: int) -> void:
	if _mode == Mode.TITLE:
		SaveManager.start_slot(slot)
		_start_journey()


## 続きから。読めなければ何も起きず、枠（SaveManager.get_active_slot）も替わらない。タイトルからだけ。
func continue_game(slot: int) -> void:
	if _mode == Mode.TITLE and SaveManager.load_slot(slot):
		_start_journey()


## 保存して枠を離れ、区域と主人公を片付けて、題の画面へ。暗くなるまで、世界は止めておく。
func return_to_title() -> void:
	var run := _begin_run()
	var ui := get_ui()
	if _mode != Mode.TITLE:
		get_tree().paused = true
		_set_mode(Mode.LOADING)
		@warning_ignore("redundant_await")
		await ui.fade_out(TITLE_FADE.x)
		if run != _run:
			return
		SaveManager.request_autosave()
		SaveManager.set_active_slot(0)
		_clear_world()
		get_tree().paused = false
	_set_mode(Mode.TITLE)
	if ui != null:
		ui.close_all()
		ui.open_screen(&"title")
		ui.fade_in(TITLE_FADE.y)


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
	var run := _begin_run()
	_resting = true
	set_scripted(true)
	GameState.set_last_bell(bell_id)
	GameState.set_flag(ENDING_FLAG, false)
	GameState.refill()
	_player.restore()
	NpcRoster.settle()
	get_loader().get_current().reset_actors()
	Events.bell_rested.emit(bell_id)
	SaveManager.request_autosave()
	while _player.get_state() == Player.INTERACT and not _player.is_kneeling():
		await get_tree().physics_frame
		if run != _run:
			return
	if not _resting:
		return
	if _player.is_kneeling():
		get_ui().open_screen(REST_SCREEN, {"bell": bell_id})
		_menu_open = true
	else:  # ひざまずく前に、動きが途切れた
		finish_rest()


## 休息の終わり。立ち終わると操作が戻る。画面 rest は閉じるだけでよい（閉じたことは、ここで見ている）。
func finish_rest() -> void:
	if not _resting:
		return
	var run := _run
	_resting = false
	_menu_open = false
	if _player.is_kneeling():
		await _player.stand_up()
	if run == _run:
		set_scripted(false)


## 灯鐘の移動。打ったことのある灯鐘だけ。暗転して、その前に立つ。着いた灯鐘が、次に倒れたときに戻る所になる。
## 開いている画面は、暗くなってから閉じる。明け始めに、着いた灯鐘が小さく鳴る。
func travel_to(bell_id: StringName) -> void:
	if not GameState.is_bell_lit(bell_id):
		push_error("Game: 打っていない灯鐘へは渡れない: " + bell_id)
		return
	if _mode != Mode.LOADING:
		AudioManager.play_sfx(&"travel")
		await _enter(ProgressData.find_region(bell_id), bell_id, TRAVEL_FADE, true)


## 結末の場面を裏で読み始める。選ぶ物が、確認の板を開く時に呼ぶ（初めての起動では読むのに数秒掛かり、その間は暗いままになる）。
## やめても、大鐘楼を離れるまで持っている。呼ばなくても play_ending は動く。
func prepare_ending(ending_id: StringName) -> void:
	var data := DataDB.get_ending(ending_id)
	if data == null or _mode not in [Mode.PLAYING, Mode.SCRIPTED]:
		return
	if not is_instance_valid(_ending):
		_ending = EndingStage.new()
		_get_part(^"World/Levels").add_child(_ending)
	_ending.request(data)


## &"knell"（弔鐘）か &"silence"（沈黙）。暗くして区域を片付け、結末を流し、保存して題へ戻る。遊びか演出の間だけ。
## 始めに書いておくので、途中で落ちても、続きは大鐘の間の前から（save.md 2 章）。
func play_ending(ending_id: StringName) -> void:
	var data := DataDB.get_ending(ending_id)
	if data == null or _mode not in [Mode.PLAYING, Mode.SCRIPTED]:
		return
	prepare_ending(ending_id)  # 暗くなる間にも読み進める
	var stage := _ending
	var run := _begin_run()
	var ui := get_ui()
	_set_mode(Mode.ENDING)
	GameState.set_flag(ENDING_FLAG)
	GameState.set_flag(StringName("d.ending." + ending_id))
	SaveManager.request_autosave(true)
	Events.ending_started.emit(ending_id)
	AudioManager.stop_world(ENDING_FADE)
	@warning_ignore("redundant_await")
	await ui.fade_out(ENDING_FADE)
	if run != _run:
		return
	ui.close_all()
	_ending = null  # 区域と一緒に片付けない
	_clear_world()
	_ending = stage
	get_loader().get_sky().hide()
	var ready: bool = await _ending.prepare(data)
	if run != _run:
		return
	if ready:
		var screen := ui.open_screen(UiRoot.ENDING, {"ending": data, "stage": _ending}) as EndingScreen
		ui.fade_in(0.0)
		await screen.finished
	if run == _run:
		return_to_title()


func quit_game() -> void:
	AudioManager.stop_all()
	get_tree().quit()


## 残響は、倒れたその場で落として書く（save.md 2 章）。直後に終了しても取り消せない。
## その後: 倒れるのを見せる → 死亡の画面（ボタンで早められる）→ 暗転 → 戻る所に立つ。
func _on_player_died(_position: Vector3) -> void:
	if _player == null:
		return
	var ground := _player.get_safe_ground()
	GameState.drop_echoes(ground.get_region(), ground.get_position())
	SaveManager.request_autosave(true)
	var run := _begin_run()
	_set_mode(Mode.DEAD)
	var spot := _get_resume_spot()
	get_loader().preload_region(spot[0])  # 別の区域へ戻るなら、待つ間に読んでおく
	if not await _wait(DEATH_WAIT, run):
		return
	var screen := get_ui().open_screen(DEATH_SCREEN) as DeathScreen
	await screen.finished
	if run == _run:
		await _enter(spot[0], spot[1], RESPAWN_FADE)


## 通常の敵の残響。ボスの分は、倒した印と同じフレームで、ボスの側が足す（save.md 2 章）。
func _on_enemy_died(enemy: EnemyBase, echoes: int) -> void:
	if not enemy is BossBase:
		GameState.add_echoes(echoes)


## 大鐘楼を離れた。次からは最後の灯鐘へ戻り、読んでおいた結末も持たない。
func _on_region_entered(region_id: StringName) -> void:
	if region_id != ENDING_REGION:
		GameState.set_flag(ENDING_FLAG, false)
		_drop_ending()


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


## 暗転して、区域 region_id の spot_id（灯鐘の ID か Markers の名前）に主人公を置く。await できる。敵は戻る。開けなければタイトルへ。
func go_to(region_id: StringName, spot_id: StringName) -> void:
	if _mode != Mode.LOADING:
		await _enter(region_id, spot_id, Vector2(FADE_SECONDS, FADE_SECONDS))


func _start_journey() -> void:
	var spot := _get_resume_spot()
	_enter(spot[0], spot[1], JOURNEY_FADE)


## 戻る所の [区域, 場所]。最後の灯鐘。まだ 1 つも打っていなければ、始まりの区域の開始点。結末を見た後は、大鐘の間の前。
func _get_resume_spot() -> Array[StringName]:
	if GameState.has_flag(ENDING_FLAG):
		return [ENDING_REGION, ENDING_SPOT]
	var bell := GameState.get_last_bell()
	if bell == &"" and not _debug_start.is_empty():
		return _debug_start
	var region := GameState.get_resume_region()
	return [region, bell if bell != &"" else DataDB.get_region(region).start_marker]


## 題へ戻った後の「続きから」で始まる所の呼び名。題へ戻る前の文に入れる。
func get_resume_name() -> String:
	return DataDB.get_text(&"slot_ending" if GameState.has_flag(ENDING_FLAG) else &"resume_bell")


## 灯鐘の移動・復帰・続きから・はじめるの共通の道。fade は、暗くなる秒と明ける秒。
## 明け始めると同時に操作を返す。そこから先は、いつ倒れても普段どおりの死亡になる。greets なら、着いた灯鐘が迎えて鳴る。
func _enter(region_id: StringName, spot_id: StringName, fade: Vector2, greets: bool = false) -> void:
	var run := _begin_run()
	var ui := get_ui()
	_set_mode(Mode.LOADING)
	@warning_ignore("redundant_await")
	await ui.fade_out(fade.x)
	if run != _run:
		return
	ui.close_all()
	get_tree().paused = false
	GameState.refill()
	NpcRoster.settle()
	var placed: bool = await _place_player(region_id, spot_id, run)
	if run != _run:
		return
	if not placed:
		return_to_title()
		return
	if GameState.is_bell_lit(spot_id):
		GameState.set_last_bell(spot_id)
		GameState.set_flag(ENDING_FLAG, false)
	SaveManager.request_autosave()
	if await _wait(DARK_SECONDS, run) and await _wait_warm(run):
		_set_mode(Mode.PLAYING)
		var bell := RestBell.find(get_loader().get_current(), spot_id) if greets else null
		if bell != null:
			bell.greet()
		@warning_ignore("redundant_await")
		await ui.fade_in(fade.y)


## 新しい流れを始める。前の流れ（休息・死亡・移動）は、ここで無効になる。
func _begin_run() -> int:
	_run += 1
	_resting = false
	_menu_open = false
	return _run


## 遊びの時間で待つ。その間にほかの流れが始まったら false。
func _wait(seconds: float, run: int) -> bool:
	await get_tree().create_timer(seconds, false, true).timeout
	return run == _run


## 初回の暗転で Fx や主人公の描き方の用意が終わるのを待つ。2 回目からは終わっているので 0 フレームで戻る。
func _wait_warm(run: int) -> bool:
	var waited := 0
	while _is_warming() and waited < WARM_LIMIT:
		await get_tree().process_frame
		if run != _run:
			return false
		waited += 1
	return run == _run


func _is_warming() -> bool:
	return Fx.is_warming() or (is_instance_valid(_player) and _player.get_looks().is_warming())


## 区域と主人公を無くす。暗転の中で呼ぶ。
func _clear_world() -> void:
	get_loader().unload()
	if is_instance_valid(_ending):
		_drop_ending()
		get_loader().get_sky().show()
		get_camera().get_camera().make_current()
	_debug_start = []
	if _player != null:
		_player.free()  # 後回しにすると、同じフレームでカメラが木に無い体を追う
		_player = null


## 結末の場面を手放す。読みかけの物は、場面が自分で受け取ってから消える。
func _drop_ending() -> void:
	if is_instance_valid(_ending):
		_ending.release()
	_ending = null


## 区域を開き、床と敵がそろってから立たせる。その間、体は止めておく（床の無い所で落ちない）。
## 止めた体を戻すと、物理は初めの 1 刻みだけ、元の場所にあるものとして数える。その間は層を外す（外さないと、落下死の領域がもう一度殺す）。
func _place_player(region_id: StringName, spot_id: StringName, run: int) -> bool:
	var actors := _get_part(^"World/Actors")
	await get_tree().process_frame  # 体の _physics_process の途中で止めない
	if run != _run:
		return false
	actors.process_mode = Node.PROCESS_MODE_DISABLED
	await get_loader().enter_region(region_id)
	if run != _run:
		actors.process_mode = Node.PROCESS_MODE_INHERIT
		return false
	var level := get_loader().get_current()
	var opened := level != null and level.region_id == region_id
	if opened:
		if spot_id == ENDING_SPOT and not level.has_marker(spot_id):
			spot_id = ENDING_SPOT_OLD
		var fresh := _player == null
		if fresh:
			_player = _instantiate(PLAYER_SCENE) as Player
			actors.add_child(_player)
		_player.spawn_at(level.find_free_spot(level.get_spawn_point(spot_id)))
		if fresh:
			get_camera().setup(_player)
		get_camera().snap_behind()
		if not fresh:
			var layer := _player.collision_layer
			_player.collision_layer = 0
			actors.process_mode = Node.PROCESS_MODE_INHERIT
			await get_tree().physics_frame
			await get_tree().physics_frame
			if is_instance_valid(_player):
				_player.collision_layer = layer
	actors.process_mode = Node.PROCESS_MODE_INHERIT
	return opened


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
	_debug_start = [level_id, spot if spot != &"" else START]
	await go_to(_debug_start[0], _debug_start[1])


## シーンがまだ無ければ null。
func _instantiate(path: String) -> Node:
	return (load(path) as PackedScene).instantiate() if ResourceLoader.exists(path) else null
