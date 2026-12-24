class_name MusicDeck
extends RefCounted
## 曲 1 つの再生。全部の層を同時に鳴らし、層ごとの大きさだけを動かす（audio.md 2.4）。
## 大きさは振幅（0〜1）で動かす。dB で動かすと、長い消え際がほとんど無音になる。

enum Rest { PLAY, OUT, SILENT, IN }

var id: StringName
var data: MusicData

var _player: AudioStreamPlayer
var _sync: AudioStreamSynchronized
var _gains := PackedFloat32Array()  ## 層ごとの今の振幅
var _goals := PackedFloat32Array()
var _rates := PackedFloat32Array()  ## 1 秒に動く量
var _fade: float = 0.0  ## 曲全体の振幅
var _fade_goal: float = 0.0
var _fade_rate: float = 0.0
var _rest := Rest.PLAY
var _rest_left: float = 0.0
var _rest_gain: float = 1.0
var _until_end: float = INF  ## 1 回りするまでの秒


func _init(parent: Node) -> void:
	_player = AudioStreamPlayer.new()
	_player.bus = AudioMixer.MUSIC
	parent.add_child(_player)


## 1 つも読めなければ false。
func start(music_id: StringName, music: MusicData, library: SoundLibrary, layer: int, fade: float) -> bool:
	stop()
	_sync = AudioStreamSynchronized.new()
	_sync.stream_count = music.stems.size()
	var length := 0.0
	for index: int in music.stems.size():
		var stem := library.load_music(music.stems[index], music.loop_from)
		if stem == null:
			continue  # その層だけ無音で続ける
		if length > 0.0 and absf(stem.get_length() - length) > 0.001:
			push_error("MusicDeck: %s の層の長さがそろっていない: %s" % [music_id, music.stems[index]])
		length = maxf(length, stem.get_length())
		_sync.set_sync_stream(index, stem)
	if length <= 0.0:
		_sync = null
		return false
	id = music_id
	data = music
	_gains.resize(music.stems.size())
	_goals.resize(music.stems.size())
	_rates.resize(music.stems.size())
	set_layer(layer, 0.0)
	_rest = Rest.PLAY
	_rest_gain = 1.0
	_until_end = length
	_fade = 0.0
	fade_to(1.0, fade)
	step(0.0)
	_player.stream = _sync
	_player.play()
	return true


func is_playing() -> bool:
	return _sync != null


## 今、耳に届いている所。曲の頭からの秒。まだ音が出始めていなければ -INF（始めの区切りの間は、位置が当てにならない）。
func get_heard() -> float:
	if _player.get_playback_position() <= 0.0:
		return -INF
	return _player.get_playback_position() + AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()


## 曲をその場で止める・続ける。
func set_paused(paused: bool) -> void:
	_player.stream_paused = paused


func seek(seconds: float) -> void:
	_player.seek(seconds)


func is_leaving() -> bool:
	return _fade_goal <= 0.0


## 曲全体の振幅。
func get_loudness() -> float:
	return _fade


func fade_to(goal: float, seconds: float) -> void:
	_fade_goal = goal
	_fade_rate = 1.0 / maxf(seconds, 0.0001)
	if seconds <= 0.0:
		_fade = goal


func set_layer(layer: int, seconds: float) -> void:
	var row := data.layers[clampi(layer, 0, data.layers.size() - 1)]
	for index: int in row.size():
		set_stem(index, row[index], seconds)


func set_stem(index: int, db: float, seconds: float) -> void:
	_goals[index] = db_to_linear(db) if db > AudioMixer.SILENT else 0.0
	_rates[index] = absf(_goals[index] - _gains[index]) / maxf(seconds, 0.0001)
	if seconds <= 0.0:
		_gains[index] = _goals[index]


## 毎フレーム 1 回。消え終わったら止まる。
func step(delta: float) -> void:
	if _sync == null:
		return
	_fade = move_toward(_fade, _fade_goal, _fade_rate * delta)
	if _fade <= 0.0 and is_leaving():
		stop()
		return
	_step_rest(delta)
	for index: int in _gains.size():
		_gains[index] = move_toward(_gains[index], _goals[index], _rates[index] * delta)
		var gain := _gains[index] * (_rest_gain if index == 0 else 1.0)
		_sync.set_sync_stream_volume(index, _to_db(gain))
	_player.volume_db = _to_db(_fade)


func stop() -> void:
	_player.stop()
	_player.stream_paused = false
	_player.stream = null
	_sync = null
	id = &""


## 層ごとの今の dB（確認用）。
func get_levels() -> PackedFloat32Array:
	var levels := PackedFloat32Array()
	for index: int in _gains.size():
		levels.append(_to_db(_gains[index] * _fade * (_rest_gain if index == 0 else 1.0)))
	return levels


## 探索の曲は、1 回りするごとに土台の層が休む。止めずに大きさだけを下げるので、層がずれない。
func _step_rest(delta: float) -> void:
	if not data.is_explore():
		return
	_until_end -= delta
	_rest_left -= delta
	match _rest:
		Rest.PLAY:
			if _until_end <= 0.0:
				_rest = Rest.OUT
				_rest_left = data.rest[0]
		Rest.OUT:
			_rest_gain = clampf(_rest_left / data.rest[0], 0.0, 1.0)
			if _rest_left <= 0.0:
				_rest = Rest.SILENT
				_rest_left = data.rest[1]
		Rest.SILENT:
			if _rest_left <= 0.0:
				_rest = Rest.IN
				_rest_left = data.rest[2]
		Rest.IN:
			_rest_gain = clampf(1.0 - _rest_left / data.rest[2], 0.0, 1.0)
			if _rest_left <= 0.0:
				_rest = Rest.PLAY
	if _until_end <= 0.0:
		_until_end += _sync.get_sync_stream(0).get_length() - data.loop_from if _sync.get_sync_stream(0) != null else INF


func _to_db(gain: float) -> float:
	return maxf(linear_to_db(gain), AudioMixer.SILENT)
