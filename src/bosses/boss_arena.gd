class_name BossArena
extends Node3D
## ボスの闘技場（architecture.md 5.3、world.md 11 章）。区域の Zones に、場の中心の床の高さで置く。置き方は src/bosses/README.md。
## 流れ: 入る → 霧が閉じる → 登場 → 戦い → 倒せば 印・残響・撃破の演出・霧が消える／倒れれば、復帰の時に最初へ戻る。
## Events の boss_started・boss_phase_changed・boss_ended を出すのはここだけ。体力の棒・曲・保存は、それを聞いて動く。

enum State {
	EMPTY,  ## 相手がいない（倒した後）
	WAITING,
	INTRO,
	FIGHT,
	LOST,  ## 主人公が倒れてから、復帰まで
	WON,  ## 倒してから、演出の終わりまで
}

const SCENE := "res://src/bosses/%s/%s.tscn"
const RESETTABLE := &"resettable"
const ARENA_LAYER := 1 << 8  ## arena_wall
const INNER := 1.5  ## 霧に触れずに入ったときも、縁からこれだけ入れば始める m
const LEVEL := 4.0  ## その時の、床との高さの差 m
const SKIP_FADE := Vector2(0.15, 0.35)  ## 登場を飛ばすときの、暗くなる秒と明ける秒
const BANNER_AT := 3.0  ## 撃破の演出を data に書いていないときの、知らせと霧の時刻
const OPEN_AT := 4.5
const LATE_BANNER := 2.0  ## 相打ちのとき、復帰してから知らせを出すまで 秒
const WATCH_FROM := 3.0  ## 変わり目の演出の間、主人公がボスから離れて立つ距離 m
const FENCE_SIDES := 32
const FENCE_HEIGHT := 8.0

@export var boss_id: StringName
@export var defeat_flag: StringName  ## 例 &"a.boss.garum"
@export var entry_gate: NodePath  ## 入ると閉じる霧（FogGate）
@export var exit_gate: NodePath  ## 倒すまで通れない霧。無ければ空
@export var player_start: NodePath  ## 登場の間に歩いて行く所（Marker3D。−Z が前）
@export var boss_start: NodePath  ## ボスの立つ所（Marker3D。−Z が前）
@export var radius: float = 13.0  ## 場の半径 m。ボスはこの外へ出ない
@export var fence: bool = false  ## 戦いの間、縁を見えない壁で囲む（胸壁や縁のない場）
@export var keeps_corpse: bool = true  ## 倒した体を残す。入り直しても、倒れた姿で居る。false なら、演出の後に消える
@export var relic: PackedScene  ## 体が消えた所に残す物。無ければ空

static var _met: Dictionary[StringName, bool] = {}  ## 登場を見たボス。覚えるのはゲームを閉じるまで（story.md 9.1）
static var _met_phases: Dictionary[StringName, bool] = {}

var _state := State.EMPTY
var _boss: BossBase
var _player: Player
var _scene: BossScenePlayer  ## _ready で作る。裏で読んで使わずに捨てた区域で残らないように
var _hint: SkipHint
var _held: bool = false  ## 操作を止めている
var _banner: String  ## 撃破の知らせの文
var _bannered: bool = false
var _vanishing: bool = false
var _fade: Tween  ## 倒した体を薄くしている間だけ
var _fence: StaticBody3D


func _ready() -> void:
	add_to_group(RESETTABLE)
	_scene = BossScenePlayer.new()
	add_child(_scene)
	_scene.cue.connect(_on_cue)
	_scene.finished.connect(_on_scene_finished)
	Events.player_died.connect(func(_at: Vector3) -> void: _settle.call_deferred())
	var gate := _get_gate(entry_gate)
	if gate != null:
		gate.entered.connect(_begin)
	if _get_gate(exit_gate) != null:
		_get_gate(exit_gate).passable = false
	if fence:
		_build_fence()
	get_tree().process_frame.connect(_spawn, CONNECT_ONE_SHOT)  # 区域が木に入るコマと重ねない。1 体で 30 ms ほど掛かる


func _process(_delta: float) -> void:
	if _state != State.WAITING:
		return
	var player := Game.get_player()
	if player == null:
		return
	var gap := player.global_position - global_position
	if absf(gap.y) < LEVEL and Vector2(gap.x, gap.z).length() < radius - INNER:
		_begin(player)


func _exit_tree() -> void:
	if is_instance_valid(_hint):
		_hint.queue_free()


func is_cleared() -> bool:
	return GameState.has_flag(defeat_flag)


func get_state() -> State:
	return _state


## 倒した後などで居なければ null。
func get_boss() -> BossBase:
	return _boss if is_instance_valid(_boss) else null


## 読み込みのとき、裏のスレッドで聞かれる。要らなければ ""。
func get_boss_scene() -> String:
	var path := SCENE % [boss_id, boss_id]
	return path if ResourceLoader.exists(path) and (keeps_corpse or not is_cleared()) else ""


## 休息・復帰。倒したボスは戻さない。
func reset() -> void:
	match _state:
		State.EMPTY:
			return
		State.WON:
			_scene.stop()
			_finish_defeat(true)
			return
		State.INTRO, State.FIGHT:
			_lose()
	_boss.reset_to_spawn()
	_boss.set_known(_met.has(boss_id))
	_set_sealed(false)
	_state = State.WAITING


# --- 始まり ---

func _spawn() -> void:
	if not is_inside_tree():
		return
	var cleared := is_cleared()
	if cleared and not keeps_corpse:
		_place_relic()
		return
	var path := get_boss_scene()
	if path == "":
		push_error("BossArena %s: ボスのシーンがない: %s" % [name, SCENE % [boss_id, boss_id]])
		return
	_boss = (load(path) as PackedScene).instantiate() as BossBase
	_boss.name = String(boss_id)
	_boss.transform = global_transform.affine_inverse() * _get_spot(boss_start)
	add_child(_boss)
	_boss.set_bounds(global_position, radius)
	if cleared:
		_boss.lie_dead()
		return
	_boss.set_known(_met.has(boss_id))
	_boss.died.connect(func(_actor: ActorBase) -> void: _settle.call_deferred())
	_boss.phase_changed.connect(_on_phase_changed)
	_state = State.WAITING


func _begin(player: Player) -> void:
	if _state != State.WAITING or not player.is_alive() or Game.get_mode() != Game.Mode.PLAYING:
		return
	_state = State.INTRO
	_player = player
	_set_sealed(true)
	AudioManager.stop_music(1.0)
	var intro := _boss.get_boss_data().intro
	if intro == null or _met.has(boss_id):
		_start_fight()
		return
	_hold_player()
	if not player_start.is_empty():
		player.walk_scripted(_get_spot(player_start))
	_boss.begin_intro(intro.clip)
	_scene.play(intro, _boss, true, true)


func _start_fight() -> void:
	_state = State.FIGHT
	_met[boss_id] = true
	_boss.start_fight(_player)
	Events.boss_started.emit(_boss)


func _end_intro() -> void:
	_release_player()
	_start_fight()


# --- 段階の変わり目 ---

## 初めて見るときだけ、操作を止めて演出を流す。2 回目からは、動ける間にボスが変わる。
func _on_phase_changed(phase: int) -> void:
	Events.boss_phase_changed.emit(_boss, phase)
	var scene := _boss.get_phase_data().scene
	var key := StringName("%s#%d" % [boss_id, phase])
	if scene == null or _met_phases.has(key) or not _player.is_alive():
		return
	_met_phases[key] = true
	_hold_player()
	_player.walk_scripted(_get_watching_spot())
	_scene.play(scene, _boss, true, true)


# --- 終わり ---

## 倒した・倒れたの決着。同じ刻みに両方が起きうるので、刻みの終わりに 1 回だけ決める。
## 相打ちは、どちらが先でも撃破にする（combat.md 14 章）。
func _settle() -> void:
	if not is_inside_tree() or _boss == null:
		return
	if not _boss.is_alive() and _state in [State.INTRO, State.FIGHT, State.LOST]:
		_win()
	elif _state in [State.INTRO, State.FIGHT] and is_instance_valid(_player) and not _player.is_alive():
		_lose()


## 印と残響は、同じフレームで入れる（save.md 2 章）。残響は溜まりに落とさず、必ず手元に入る。
func _win() -> void:
	_stop_scene()
	_state = State.WON
	_bannered = false
	_banner = DataDB.get_text("banner_boss_" + _boss.actor_id)
	GameState.set_flag(defeat_flag)
	GameState.add_echoes(_boss.get_echo_reward())
	Events.boss_ended.emit(boss_id, true)
	var scene := _boss.get_boss_data().defeat
	_scene.play(scene if scene != null else _make_plain_defeat(), _boss, _player.is_alive(), false)


func _lose() -> void:
	var fought := _state == State.FIGHT
	_stop_scene()
	_state = State.LOST
	_boss.abort_fight()
	if fought:
		Events.boss_ended.emit(boss_id, false)


## at_once は、演出の途中で復帰か休息をしたとき。
func _finish_defeat(at_once: bool = false) -> void:
	_state = State.EMPTY
	_open()
	if not _bannered:
		_show_banner(LATE_BANNER if at_once else 0.0)
	if not keeps_corpse and (at_once or not _vanishing):
		_vanish(at_once)


func _open() -> void:
	if _fence != null:
		_fence.collision_layer = 0
	for path: NodePath in [entry_gate, exit_gate]:
		var gate := _get_gate(path)
		if gate != null:
			gate.dissolve()


func _show_banner(wait: float) -> void:
	_bannered = true
	if wait > 0.0:
		await get_tree().create_timer(wait, false, true).timeout
	if is_inside_tree() and Game.get_ui() != null:
		Game.get_ui().show_banner(&"boss_down", _banner)


## 体が薄れながら沈む。at_once なら、薄れている途中でもすぐに片付ける（相打ちの後の復帰）。
func _vanish(at_once: bool) -> void:
	if not _vanishing:
		_place_relic()
	_vanishing = true
	if at_once:
		_remove_body()
		return
	var meshes := _boss.find_children("*", "GeometryInstance3D", true, false)
	_boss.begin_vanish(_boss.vanish_time)
	_fade = create_tween()
	_fade.tween_method(_sink.bind(meshes, _boss.global_position.y), 0.0, 1.0, _boss.vanish_time)
	_fade.tween_callback(_remove_body)


func _sink(done: float, meshes: Array[Node], from: float) -> void:
	for mesh: Node in meshes:
		if is_instance_valid(mesh):
			(mesh as GeometryInstance3D).transparency = done
	_boss.global_position.y = from - _boss.vanish_sink * done


## 薄れる動きを先に止める。止めないと、無くなった体を動かし続ける。
func _remove_body() -> void:
	if _fade != null:
		_fade.kill()
		_fade = null
	if is_instance_valid(_boss):
		_boss.queue_free()
	_boss = null


func _place_relic() -> void:
	if relic == null:
		return
	var thing := relic.instantiate() as Node3D
	thing.transform = global_transform.affine_inverse() * (_boss.global_transform if _boss != null else _get_spot(boss_start))
	add_child(thing)
	if _boss != null:  # 消えていく体を、同じ所に置いた物の当たりが横へ押し出さないように
		for body: Node in thing.find_children("*", "PhysicsBody3D", true, false):
			_boss.add_collision_exception_with(body)


func _make_plain_defeat() -> BossSceneData:
	return BossSceneData.from_dict(&"plain", {
		"seconds": OPEN_AT, "cues": [[BANNER_AT, "banner", ""], [OPEN_AT, "open", ""]]})


# --- 演出 ---

func _on_cue(cue_name: StringName, value: String) -> void:
	match cue_name:
		&"banner":
			if not _bannered and _player.is_alive():
				_show_banner(0.0)
		&"open":
			_open()
		&"vanish":
			if not keeps_corpse and not _vanishing:
				_vanish(false)
		_ when _boss != null:
			_boss.play_cue(cue_name, value)


func _on_scene_finished() -> void:
	match _state:
		State.INTRO:
			_end_intro()
		State.FIGHT:
			_release_player()
		State.WON when _player.is_alive():
			_finish_defeat()
		# 相打ちなら、続きは復帰の時（reset）。


## 飛ばした。短く暗くして、終わりの姿へ替える。
func _skip() -> void:
	var state := _state
	var ui := Game.get_ui()
	_drop_hint()
	await ui.fade_out(SKIP_FADE.x)
	if is_inside_tree() and _state == state and _scene.is_playing():
		if state == State.INTRO and not player_start.is_empty():
			_player.global_transform = _get_floor_spot(player_start)
			_player.reset_physics_interpolation()
		_scene.stop()
		_boss.finish_act()
		_on_scene_finished()
	ui.fade_in(SKIP_FADE.y)


func _stop_scene() -> void:
	_scene.stop()
	_release_player()


func _hold_player() -> void:
	_held = true
	Game.set_scripted(true)
	_player.set_control_enabled(false)
	_drop_hint()
	_hint = SkipHint.new()
	_hint.skipped.connect(_skip)
	Game.get_ui().add_child(_hint)


func _release_player() -> void:
	_drop_hint()
	if not _held:
		return
	_held = false
	if is_instance_valid(_player):
		_player.set_control_enabled(true)
	Game.set_scripted(false)


func _drop_hint() -> void:
	if is_instance_valid(_hint):
		_hint.queue_free()
	_hint = null


# --- 場 ---

func _set_sealed(sealed: bool) -> void:
	if _fence != null:
		_fence.collision_layer = ARENA_LAYER if sealed else 0
	for path: NodePath in [entry_gate, exit_gate]:
		var gate := _get_gate(path)
		if gate != null and sealed:
			gate.seal()
		elif gate != null:
			gate.unseal()


## 縁に沿った見えない壁。内側の面が半径の所に来る。
func _build_fence() -> void:
	_fence = StaticBody3D.new()
	_fence.collision_layer = 0
	_fence.collision_mask = 0
	add_child(_fence)
	var width := TAU * (radius + 0.5) / FENCE_SIDES + 0.1
	for side: int in FENCE_SIDES:
		var yaw := TAU * side / FENCE_SIDES
		var at := Vector3.BACK.rotated(Vector3.UP, yaw) * (radius + 0.5) + Vector3.UP * FENCE_HEIGHT * 0.5
		WorldPart.add_box(_fence, Vector3(width, FENCE_HEIGHT, 1.0), at, yaw)


func _get_gate(path: NodePath) -> FogGate:
	return get_node_or_null(path) as FogGate if not path.is_empty() else null


func _get_spot(path: NodePath) -> Transform3D:
	var marker := get_node_or_null(path) as Node3D if not path.is_empty() else null
	return marker.global_transform.orthonormalized() if marker != null else global_transform


func _get_way_to_boss() -> Vector3:
	var way := _boss.global_position - _player.global_position
	way.y = 0.0
	return way.normalized() if way.length_squared() > 0.0001 else _player.get_facing()


## 変わり目を見る所。ボスに近すぎれば、絵の中で重ならないように下がる。縁の外へは出ない。
func _get_watching_spot() -> Transform3D:
	var way := _get_way_to_boss()
	var spot := _player.global_position
	var gap := _boss.global_position - spot
	spot -= way * maxf(WATCH_FROM - Vector2(gap.x, gap.z).length(), 0.0)
	var out := (spot - global_position) * Vector3(1.0, 0.0, 1.0)
	spot -= out - out.limit_length(radius - INNER)
	return Transform3D(Basis.looking_at(way), spot)


## 印の xz と、今の足元の高さ。
func _get_floor_spot(path: NodePath) -> Transform3D:
	var spot := _get_spot(path)
	spot.origin.y = _player.global_position.y
	return spot
