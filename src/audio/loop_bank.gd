class_name LoopBank
extends Node
## 物に付いて鳴り続ける音（火だまり・灯鐘のそばなど）。近い順に決まった数だけ鳴らす（audio.md 6.5）。

const VOICES := 8
const PERIOD := 0.2  ## 近い順を選び直す間隔 秒
const FADE := 0.25

var _library: SoundLibrary
var _loops: Array[Loop] = []
var _free: Array[AudioStreamPlayer3D] = []
var _wait: float = 0.0


class Loop:
	var id: StringName
	var data: SoundData
	var owner: Node3D
	var player: AudioStreamPlayer3D  ## 声が割り当たっていなければ null
	var gain: float = 0.0
	var wanted: bool = false  ## 近い順に入っている
	var ended: bool = false


func setup(library: SoundLibrary) -> void:
	_library = library
	for index: int in VOICES:
		var player := AudioStreamPlayer3D.new()
		player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		player.panning_strength = 0.8
		player.bus = AudioMixer.ROOM
		add_child(player)
		_free.append(player)


## owner についていく。owner が消えれば終わる。無い ID なら false。
func start(id: StringName, owner_node: Node3D) -> bool:
	var data := _library.get_sound(id)
	if data == null or data.files.is_empty() or _library.load_sfx(data.files[0], true) == null:
		return false
	for loop: Loop in _loops:
		if loop.id == id and loop.owner == owner_node:
			loop.ended = false
			return true
	var added := Loop.new()
	added.id = id
	added.data = data
	added.owner = owner_node
	_loops.append(added)
	_wait = 0.0
	return true


func stop(id: StringName, owner_node: Node3D) -> void:
	for loop: Loop in _loops:
		if loop.id == id and loop.owner == owner_node:
			loop.ended = true


func set_paused(paused: bool) -> void:
	for loop: Loop in _loops:
		if loop.player != null:
			loop.player.stream_paused = paused


func stop_all() -> void:
	for loop: Loop in _loops:
		_release(loop)
	_loops.clear()


func _process(delta: float) -> void:
	if _loops.is_empty() or get_tree().paused:
		return
	for loop: Loop in _loops:
		if not is_instance_valid(loop.owner) or not loop.owner.is_inside_tree():
			loop.ended = true
	_wait -= delta
	if _wait <= 0.0:
		_wait = PERIOD
		_choose()
	for loop: Loop in _loops:
		if loop.player == null:
			continue
		if not loop.ended:
			loop.player.global_position = loop.owner.global_position
		loop.gain = move_toward(loop.gain, 0.0 if loop.ended or not loop.wanted else 1.0, delta / FADE)
		loop.player.volume_db = loop.data.volume + maxf(linear_to_db(loop.gain), AudioMixer.SILENT)
		if loop.gain <= 0.0 and (loop.ended or not loop.wanted):
			_release(loop)
	_loops = _loops.filter(func(loop: Loop) -> bool: return not loop.ended or loop.player != null)


func _choose() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var near: Array[Loop] = []
	var distances: Dictionary[Loop, float] = {}
	for loop: Loop in _loops:
		loop.wanted = false
		if loop.ended:
			continue
		distances[loop] = camera.global_position.distance_to(loop.owner.global_position)
		if distances[loop] <= _reach(loop).y:
			near.append(loop)
	near.sort_custom(func(a: Loop, b: Loop) -> bool: return distances[a] < distances[b])
	for loop: Loop in near.slice(0, VOICES):
		loop.wanted = true
		if loop.player == null and not _free.is_empty():
			_assign(loop)


func _assign(loop: Loop) -> void:
	loop.player = _free.pop_back()
	loop.gain = 0.0
	loop.player.stream = _library.load_sfx(loop.data.files[0], true)
	loop.player.unit_size = _reach(loop).x
	loop.player.max_distance = _reach(loop).y
	loop.player.volume_db = AudioMixer.SILENT
	loop.player.global_position = loop.owner.global_position
	loop.player.play()


func _release(loop: Loop) -> void:
	if loop.player == null:
		return
	loop.player.stop()
	loop.player.stream_paused = false
	loop.player.stream = null
	_free.append(loop.player)
	loop.player = null


func _reach(loop: Loop) -> Vector2:
	return _library.mix.reach.get(loop.data.reach, Vector2(7.0, 32.0))
