class_name AnimDriver
extends Node3D
## アニメーションの再生（architecture.md 4.6）。ActorBase の子 Visual に付け、この下に .glb を置く。
## 時計はこの部品が持ち、物理の刻みごとに 姿勢 → 上半身の重ね → 布の揺れ → 知らせ の順に 1 回ずつ進める。
## 描画の fps が揺れても、判定の知らせが抜けたり、知らせと姿勢がずれたりしない。

signal action_event(event_name: StringName, value: String)  ## 技とクリップの events（9.2）
signal action_finished(clip: StringName)  ## 1 回再生が data の length まで進んだ。姿勢は最後のまま止まる
signal active_started(index: int)  ## 技の active の index 番目が始まった。姿勢はその時刻のもの
signal active_ended(index: int)  ## 終わった。途中で別の動きに変わったときも必ず出る

const MODEL_PATH := "res://assets/characters/%s/%s.glb"
const FALLBACK := &"idle"  ## 無いクリップの代わりに見せる動き
const TIME_EPSILON := 0.0001
const FILLED := &"tracks_filled"  ## 足りないトラックを足し終えたクリップの印
const END_MARGIN := 0.001  ## 終わりまで進めると AnimationPlayer が止まるので、その手前で保つ

enum Phase { WAITING, OPEN, DONE }

var _sparse: bool = false
var _owed: float = 0.0  ## まだ姿勢に入れていない秒
var _character: StringName
var _clips: Dictionary = {}  ## DataDB.get_clips
var _player: AnimationPlayer
var _skeleton: Skeleton3D
var _upper: AnimUpperLayer
var _hit: AnimHitLayer
var _sway: AnimSwayLayer
var _weapons: Dictionary[StringName, BoneAttachment3D] = {}
var _reported: Dictionary[StringName, bool] = {}

var _clip: StringName  ## 求められたクリップ。見せているものは _shown
var _shown: Animation
var _move: MoveData  ## 技のときだけ
var _loop: bool = false
var _length: float = 0.0  ## data の長さ。.glb の長さはコマに丸めてあるので使わない
var _speed: float = 1.0
var _time: float = 0.0  ## data の秒。ループでは 1 周の中の秒
var _start_rate: float = 1.0  ## play に渡した速さ
var _blend: float = 0.0  ## 今の動きへつなぐ秒
var _events: Array[Dictionary] = []  ## 時刻の順
var _next_event: int = 0
var _windows: Array[Phase] = []
var _finished: bool = false
var _held: bool = false
var _frozen: bool = false
var _upper_clip: StringName  ## play_upper_body のクリップ。その events を出す間だけ
var _upper_time: float = 0.0
var _upper_event: int = 0
var _serial: int = 0  ## 再生のたびに増える。知らせを聞いた側が次の動きを始めたことを見分ける


## モデルを読み、クリップのループと揺れ骨を data のとおりにする。.glb が下に無ければここで置く。
func setup(character_id: StringName) -> void:
	_character = character_id
	_clips = DataDB.get_clips(character_id)
	rotation.y = PI  # .glb は +Z、体は -Z が前（architecture.md 1 章）
	_player = _find_player()
	if _player == null:
		var path := MODEL_PATH % [character_id, character_id]
		var scene := load(path) as PackedScene if ResourceLoader.exists(path) else null
		if scene == null:
			push_error("AnimDriver: モデルが読めない: " + path)
			return
		add_child(scene.instantiate())
		_player = _find_player()
	var skeletons := find_children("*", "Skeleton3D", true, false)
	if _player == null or skeletons.is_empty():
		push_error("AnimDriver: %s のモデルに AnimationPlayer か Skeleton3D が無い" % character_id)
		_player = null
		return
	_skeleton = skeletons[0]
	_player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	# true にすると、つなぎの重みの合計が 1 に足りない分だけ基準の姿勢へ引き戻され、剣先が跳ぶ。
	_player.deterministic = false
	for clip: StringName in _clips:
		if _player.has_animation(clip):
			var mode := Animation.LOOP_LINEAR if _clips[clip]["loop"] else Animation.LOOP_NONE
			if _player.get_animation(clip).loop_mode != mode:  # 共有なので、裏で組む間に、木にいる体へ知らせを出さない
				_player.get_animation(clip).loop_mode = mode
	_fill_tracks()
	_sway = AnimSwayLayer.new(_skeleton, DataDB.get_sway(character_id))
	_upper = AnimUpperLayer.new(_skeleton, _player, _sway.get_bones())
	_hit = AnimHitLayer.new(_skeleton)


## 同じクリップなら速さだけを変える。移動どうしの切り替えでは、足の運びの位置をそろえる。
func play_loop(clip: StringName, speed_scale: float = 1.0, blend: float = 0.15) -> void:
	if _loop and _clip == clip:
		_speed = maxf(speed_scale, 0.0)
		return
	var start := 0.0
	if _loop and _length > 0.0 and _is_stride(_clip) and _is_stride(clip):
		start = _time / _length
	_begin(clip, null, true, maxf(speed_scale, 0.0), blend, start)


## ループの位置を、1 周の中の割合（0〜1）で決める。群れの動きがそろって見えないようにする。
func set_loop_phase(share: float) -> void:
	if not _loop or _length <= 0.0:
		return
	_time = fposmod(share, 1.0) * _length
	_next_event = 0
	while _next_event < _events.size() and _events[_next_event]["time"] <= _time:
		_next_event += 1


func play_action(move: MoveData, blend: float = 0.08) -> void:
	if move != null:
		_begin(move.clip, move, false, 1.0, blend)


## 技でない 1 回再生。from 秒を渡すと、途中から始める（それより前の events は出ない）。
func play_clip(clip: StringName, blend: float = 0.10, from: float = 0.0) -> void:
	var length: float = _clips.get(clip, {}).get("length", 0.0)
	_begin(clip, null, false, 1.0, blend, clampf(from / length, 0.0, 1.0) if length > 0.0 else 0.0)


## クリップの time 秒の姿勢で止める。知らせ（events）は出さない。次の動きを始めると解ける。
## 戦いの前のボスが構えて待つ姿と、倒れたまま残る体に使う。
func hold_pose(clip: StringName, time: float) -> void:
	_begin(clip, null, false, 0.0, 0.0)
	_time = clampf(time, 0.0, _length)
	_events.clear()
	_finished = true


## ガードなどを上半身へ重ねる。毎フレーム呼んでも、1 回だけ呼んでもよい。外すときは weight を 0 にする。
func set_upper_body(clip: StringName, weight: float) -> void:
	if _upper == null:
		return
	if weight > 0.0 and not _check_clip(clip):
		weight = 0.0
	if weight <= 0.0 or clip != _upper_clip:
		_upper_clip = &""
	_upper.set_target(clip, weight, _clips.get(clip, {}))


## 1 回だけの動き（飲む・持ち替え）を上半身へ重ねる。いつも始めから動き、そのクリップの events も出す。
## 終わっても最後の姿勢で残るので、set_upper_body で外すか、別のクリップへ替える。
func play_upper_body(clip: StringName) -> void:
	if _upper == null or not _check_clip(clip):
		return
	_upper.restart()
	_upper.set_target(clip, 1.0, _clips.get(clip, {}))
	_upper_clip = clip
	_upper_time = 0.0
	_upper_event = 0


## 溜めの姿勢（技の hold_at）で止める。その時刻より前に呼べば、着いた所で止まる。振り始めた後は効かない。
func hold(active: bool) -> void:
	_held = active and _move != null and _move.hold_at >= 0.0 \
			and (_move.active.is_empty() or _time < _move.active[0].x)


func set_frozen(frozen: bool) -> void:
	_frozen = frozen


## ひるまない被弾での上体の短い揺れ。クリップと状態は止めない。
func play_hit_twitch(world_direction: Vector3, angle_deg: float, times: Vector2) -> void:
	if _hit != null:
		_hit.trigger(world_direction, angle_deg, times)


func clear_hit_twitch() -> void:
	if _hit != null:
		_hit.reset()


## 今の技（1 回再生）の経過秒。ループでは 1 周の中の秒。
func get_time() -> float:
	return _time


## 求められているクリップ。上半身の重ねは含まない。
func get_clip() -> StringName:
	return _clip


## そのクリップへ、前の動きからつなぐのにかける秒。
func get_blend() -> float:
	return _blend


func has_clip(clip: StringName) -> bool:
	return _player != null and _player.has_animation(clip)


## この刻みで技が進む距離 m（9.2 の lunge）。体を動かす前に ActorBase.apply_lunge が読む。
func get_lunge_step(delta: float) -> float:
	if _move == null or _frozen or _move.lunge.z == 0.0:
		return 0.0
	return _lunge_at(_next_time(delta)) - _lunge_at(_time)


## slot は &"WeaponR" か &"WeaponL"。前の武器は外す。scene が null なら外すだけ。
func attach_weapon(slot: StringName, scene: PackedScene) -> void:
	if _skeleton == null:
		return
	if _weapons.has(slot):
		_skeleton.remove_child(_weapons[slot])
		_weapons[slot].queue_free()
		_weapons.erase(slot)
	if scene == null:
		return
	if _skeleton.find_bone(slot) < 0:
		push_error("AnimDriver: %s に骨 %s が無い" % [_character, slot])
		return
	var holder := BoneAttachment3D.new()
	holder.name = slot
	# 骨は補間されず刻みごとに動く。武器だけを補間すると、速い振りで手から離れて見える。
	holder.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_skeleton.add_child(holder)
	holder.bone_name = slot
	holder.add_child(scene.instantiate())
	_weapons[slot] = holder


## 遠い体の姿勢を、2 刻みに 1 回だけ作り直す（骨の計算が半分になる）。時計と知らせは毎刻み進む。技を始めると自分で戻る。
func set_sparse(sparse: bool) -> void:
	_sparse = sparse


## 無ければ null。
func get_skeleton() -> Skeleton3D:
	return _skeleton


func _physics_process(delta: float) -> void:
	if _frozen or _shown == null:
		return
	var wrapped := false
	_time = _next_time(delta)
	while _loop and _length > 0.0 and _time >= _length - TIME_EPSILON:
		_time = maxf(_time - _length, 0.0)
		wrapped = true
	_owed += delta
	if not _sparse or _owed > delta * 1.5:
		_apply_pose(_owed)
		_owed = 0.0
	_report(wrapped)
	_report_upper(delta)


func _begin(clip: StringName, move: MoveData, loop: bool, speed: float, blend: float, start: float = 0.0) -> void:
	_close_windows()
	_serial += 1
	_owed = 0.0
	_sparse = _sparse and move == null
	_clip = clip
	_move = move
	_loop = loop
	_speed = speed
	_blend = maxf(blend, 0.0)
	_held = false
	_finished = false
	if _player == null:
		return
	var shown := clip if _check_clip(clip) else FALLBACK
	_shown = _player.get_animation(shown) if _player.has_animation(shown) else null
	if _shown == null:
		return
	# クリップがまだ無くても、時計と知らせは data のとおりに進める（技の状態が終わらなくなるのを防ぐ）。
	var row: Dictionary = _clips.get(clip, {})
	_length = row.get("length", _shown.length)
	_time = start * _length
	_events.clear()
	_events.append_array(row.get("events", []))
	_windows.clear()
	if move != null:
		_events.append_array(move.events)
		_windows.resize(move.active.size())
		_windows.fill(Phase.WAITING)
	_events.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["time"] < b["time"])
	_next_event = 0
	while start > 0.0 and _next_event < _events.size() and _events[_next_event]["time"] <= _time:
		_next_event += 1
	_start_rate = speed * _pose_rate()
	# play の直後の seek は、重ねと揺れの無い姿勢をその場で書き込む。命中の停止の間それが見えてしまう
	# （受けた瞬間に盾が下がる）ので、次に時計が進むまで今の姿勢を保つ。
	var poses: Array[Transform3D] = []
	for bone: int in _skeleton.get_bone_count():
		poses.append(_skeleton.get_bone_pose(bone))
	_player.play(shown, maxf(blend, 0.0), _start_rate)
	_player.seek(_pose_position())
	for bone: int in poses.size():
		_skeleton.set_bone_pose(bone, poses[bone])


func _next_time(delta: float) -> float:
	var next := _time + delta * _speed
	if _loop:
		return next
	return minf(next, maxf(_move.hold_at, _time) if _held else _length)


## data の 1 秒で、.glb のクリップが何秒進むか。ループだけ、丸めた長さを合わせる。
func _pose_rate() -> float:
	return _shown.length / _length if _loop and _length > 0.0 else 1.0


func _pose_position() -> float:
	var at := _time * _pose_rate()
	if _shown.loop_mode != Animation.LOOP_NONE:
		return fposmod(at, _shown.length)
	return minf(at, _shown.length - END_MARGIN)


func _apply_pose(delta: float) -> void:
	# advance が start_rate × delta だけ進めるので、その分手前に置いて、進めた後に自分の時計と一致させる。
	# つなぎの間、前の動きは AnimationPlayer が続きを再生しながら薄くする。
	var before := _pose_position() - _start_rate * delta
	_player.seek(fposmod(before, _shown.length) if _shown.loop_mode != Animation.LOOP_NONE else maxf(before, 0.0))
	_player.advance(delta)
	_upper.apply(delta)
	if _hit != null:
		_hit.apply(delta, _is_move_active())
	# 1 回再生の踏み込みや転がりは、布の動きもクリップに焼いてある。走り出しと止まりだけを足す。
	_sway.apply(delta, 1.0 if _loop else 0.0)


func _is_move_active() -> bool:
	if _move == null:
		return false
	for span: Vector2 in _move.active:
		if _time >= span.x - TIME_EPSILON and _time <= span.y + TIME_EPSILON:
			return true
	return false


func _report(wrapped: bool) -> void:
	var serial := _serial
	for i: int in _windows.size():
		var span := _move.active[i]
		if _windows[i] == Phase.WAITING and _time >= span.x - TIME_EPSILON:
			_windows[i] = Phase.OPEN
			active_started.emit(i)
			if _serial != serial:
				return
		# 終わりの時刻ちょうどの姿勢までは判定に入れる。開始と終了が同じ技は、その場で終わる。
		if _windows[i] == Phase.OPEN and (_time > span.y + TIME_EPSILON or span.y <= span.x):
			_windows[i] = Phase.DONE
			active_ended.emit(i)
			if _serial != serial:
				return
	if wrapped:
		if not _fire_events(INF):
			return
		_next_event = 0
	if not _fire_events(_time + TIME_EPSILON):
		return
	if not _loop and not _finished and _time >= _length - TIME_EPSILON:
		_finished = true
		_close_windows()
		if _serial == serial:
			action_finished.emit(_clip)


func _report_upper(delta: float) -> void:
	if _upper_clip == &"":
		return
	_upper_time += delta
	var events: Array = _clips.get(_upper_clip, {}).get("events", [])
	while _upper_event < events.size() and events[_upper_event]["time"] <= _upper_time + TIME_EPSILON:
		var event: Dictionary = events[_upper_event]
		_upper_event += 1
		action_event.emit(event["name"], event["value"])


## until までの events を出す。途中で別の動きが始まったら false。
func _fire_events(until: float) -> bool:
	var serial := _serial
	while _next_event < _events.size() and _events[_next_event]["time"] <= until:
		var event := _events[_next_event]
		_next_event += 1
		action_event.emit(event["name"], event["value"])
		if _serial != serial:
			return false
	return true


func _close_windows() -> void:
	for i: int in _windows.size():
		if _windows[i] == Phase.OPEN:
			_windows[i] = Phase.DONE
			active_ended.emit(i)


func _lunge_at(time: float) -> float:
	var span := _move.lunge
	if span.y <= span.x:
		return span.z if time >= span.x else 0.0
	return span.z * clampf(inverse_lerp(span.x, span.y, time), 0.0, 1.0)


## 移動のクリップ（data に speed がある）か。
func _is_stride(clip: StringName) -> bool:
	return _clips.get(clip, {}).has("speed")


## 無いクリップは 1 回だけ知らせる。
func _check_clip(clip: StringName) -> bool:
	if has_clip(clip):
		return true
	if not _reported.has(clip):
		_reported[clip] = true
		push_error("AnimDriver: %s にクリップ %s が無い。%s を続ける" % [_character, clip, FALLBACK])
	return false


## 動かない骨のトラックは取り込みで消える。そのままだと、前の動きや揺れの足し算の姿勢が残り続けるので、
## 全部のクリップに、基準の姿勢を保つトラックを足す。クリップは同じモデルの体どうしで共有なので、1 回だけ。
func _fill_tracks() -> void:
	var clips: Array[Animation] = []
	for id: StringName in _player.get_animation_list():
		var clip := _player.get_animation(id)
		if not clip.has_meta(FILLED):
			clips.append(clip)
	if clips.is_empty():
		return
	var prefix := "%s:" % _player.get_node(_player.root_node).get_path_to(_skeleton)
	var moving: Dictionary[NodePath, bool] = {}  # どれかのクリップが位置を動かす骨
	for clip: Animation in clips:
		for track: int in clip.get_track_count():
			if clip.track_get_type(track) == Animation.TYPE_POSITION_3D:
				moving[clip.track_get_path(track)] = true
	for bone: int in _skeleton.get_bone_count():
		var path := NodePath(prefix + _skeleton.get_bone_name(bone))
		var rest := _skeleton.get_bone_rest(bone)
		for clip: Animation in clips:
			if clip.find_track(path, Animation.TYPE_ROTATION_3D) < 0:
				var turn := clip.add_track(Animation.TYPE_ROTATION_3D)
				clip.track_set_path(turn, path)
				clip.rotation_track_insert_key(turn, 0.0, rest.basis.get_rotation_quaternion())
			if moving.has(path) and clip.find_track(path, Animation.TYPE_POSITION_3D) < 0:
				var place := clip.add_track(Animation.TYPE_POSITION_3D)
				clip.track_set_path(place, path)
				clip.position_track_insert_key(place, 0.0, rest.origin)
	for clip: Animation in clips:
		clip.set_meta(FILLED, true)


func _find_player() -> AnimationPlayer:
	var found := find_children("*", "AnimationPlayer", true, false)
	return found[0] if not found.is_empty() else null
