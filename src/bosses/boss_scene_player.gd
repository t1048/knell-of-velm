class_name BossScenePlayer
extends Node
## ボスの演出 1 本を、data の時刻のとおりに流す: カメラと合図（BossSceneData）。BossArena の子。
## 操作を止めるか、飛ばせるかは BossArena が決める。書ける合図は src/bosses/README.md。

signal cue(cue_name: StringName, value: String)  ## BossArena とボスが受け取る合図。ここで済む物（音・揺れ・効果）は出さない
signal finished

const WALL_MASK := 1
const CHEST := 1.4  ## ボスの音が鳴る、足元からの高さ m
const NEAR_CENTER := 1.0  ## ボスが場の中心からこれより近ければ、向きは体の正面で決める m
const WALL_ROOM := 0.3  ## 壁から離す m。この太さの球で探る

var _scene: BossSceneData
var _boss: BossBase
var _boss_at: Vector3  ## ボスの足元。撃破では、演出の途中で体が消えるので、最後の場所を覚えておく
var _time: float = 0.0
var _next_cue: int = 0
var _shot: int = -1  ## 今の shot。-1 なら、まだ無い
var _snap: bool = false
var _filming: bool = false  ## カメラを借りている
var _frames: Dictionary[StringName, Transform3D] = {}  ## of → 測る元。演出の始まりの場所と向き。player だけは、その shot の始まり
var _camera: Camera3D
var _ball := SphereShape3D.new()


func _ready() -> void:
	_ball.radius = WALL_ROOM
	_camera = Camera3D.new()
	_camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_camera.top_level = true
	add_child(_camera)
	set_process(false)


## with_camera が false なら、合図だけを流す。snap は、カメラを主人公の真後ろへ返すか（操作を止めた演出だけ）。
func play(scene: BossSceneData, boss: BossBase, with_camera: bool, snap: bool) -> void:
	stop()
	_snap = snap
	_scene = scene
	_boss = boss
	_time = 0.0
	_next_cue = 0
	_shot = -1
	_filming = with_camera and not scene.shots.is_empty()
	if _filming:
		var eye := Game.get_camera().get_camera().global_position
		_frames[&"boss"] = _frame_at(boss.global_position, boss.get_facing())
		_frames[&"view"] = _frame_at(boss.global_position, eye - boss.global_position)
		_frames[&"arena"] = _find_arena_frame()
		_frames[&"player"] = _find_player_frame()
	set_process(true)
	_process(0.0)


func is_playing() -> bool:
	return _scene != null


## 途中でやめる。finished は出さない。カメラは返す。
func stop() -> void:
	_give_back()
	_scene = null
	set_process(false)


func _process(delta: float) -> void:
	_time += delta
	if is_instance_valid(_boss):
		_boss_at = _boss.global_position
	var scene := _scene
	while _scene == scene and _next_cue < scene.cues.size() and scene.cues[_next_cue]["time"] <= _time:
		var now := scene.cues[_next_cue]
		_next_cue += 1
		_do(now["name"], now["value"])
	if _scene != scene:
		return  # 合図を聞いた側が、演出をやめたか、替えた
	if _filming:
		if _time >= _get_camera_end():
			_give_back()
		else:
			_film()
	if _time >= scene.seconds:
		stop()
		finished.emit()


# --- カメラ ---

func _film() -> void:
	var index := _shot
	while index + 1 < _scene.shots.size() and _scene.shots[index + 1].at <= _time:
		index += 1
	if index < 0:
		return
	var shot := _scene.shots[index]
	var until := _scene.shots[index + 1].at if index + 1 < _scene.shots.size() else _get_camera_end()
	var done := smoothstep(0.0, 1.0, inverse_lerp(shot.at, maxf(until, shot.at + 0.01), _time))
	if index != _shot and shot.of == &"player":
		_frames[&"player"] = _find_player_frame()  # 登場の間は歩いているので、その shot の始まりで測り直す
	var frame := _frames[shot.of]
	var look := frame * shot.look.lerp(shot.look_to, done)
	var eye := _keep_out_of_walls(look, frame * shot.eye.lerp(shot.eye_to, done))
	_camera.fov = shot.fov
	_camera.look_at_from_position(eye, look)
	if index != _shot:
		_shot = index
		Game.get_camera().set_override(_camera, shot.blend)


func _get_camera_end() -> float:
	return _scene.camera_until if _scene.camera_until > 0.0 else _scene.seconds


func _give_back() -> void:
	if _filming and _shot >= 0 and Game.get_camera() != null:
		Game.get_camera().set_override(null, _scene.blend_out)
		if _snap:
			Game.get_camera().snap_behind()
	_filming = false


## 足元と向きから、[右, 上, 前] を世界の点へ直す形。
func _frame_at(at: Vector3, forward: Vector3) -> Transform3D:
	forward.y = 0.0
	forward = forward.normalized() if forward.length_squared() > 0.0001 else Vector3.FORWARD
	return Transform3D(Basis(forward.cross(Vector3.UP), Vector3.UP, forward), at)


func _find_player_frame() -> Transform3D:
	var player := Game.get_player()
	return _frame_at(player.global_position, player.get_facing())


## 場の中心の床。前はボスの側。ボスが真ん中にいれば、ボスの正面。
func _find_arena_frame() -> Transform3D:
	var center := (get_parent() as Node3D).global_position
	var way := _boss.global_position - center
	way.y = 0.0
	return _frame_at(center, way if way.length() > NEAR_CENTER else _boss.get_facing())


func _keep_out_of_walls(look: Vector3, eye: Vector3) -> Vector3:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _ball
	query.collision_mask = WALL_MASK
	query.transform.origin = look
	query.motion = eye - look
	return look + query.motion * _camera.get_world_3d().direct_space_state.cast_motion(query)[0]


# --- 合図 ---

func _do(cue_name: StringName, value: String) -> void:
	match cue_name:
		&"sfx":
			AudioManager.play_sfx_at(StringName(value), _boss_at + Vector3.UP * CHEST)
		&"sfx_player":
			AudioManager.play_sfx_at(StringName(value), Game.get_player().get_lock_point())
		&"shake":
			var parts := value.split_floats(",")
			Game.get_camera().shake(parts[0], parts[1] if parts.size() > 1 else 0.3)
		&"fx":
			var parts := value.split(",")
			Fx.spawn_sized(StringName(parts[0]), _boss_at + Vector3.UP * 0.1, Vector3.UP,
					parts[1].to_float() if parts.size() > 1 else 1.0)
		_:
			cue.emit(cue_name, value)
