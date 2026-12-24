class_name SoundLibrary
extends RefCounted
## 音の表（data/sounds.json・music.json・audio_mix.json）と、読み込んだ音のファイル。
## 起動の後、毎フレーム少しずつ先に読む。間に合わなかった物は、鳴らすときに読む。無い物は null。

const SFX := "res://assets/audio/sfx/%s.wav"
const MUSIC := "res://assets/audio/music/%s.ogg"
const AMBIENCE := "res://assets/audio/ambience/%s.ogg"
const FORMAT := 1
const LOADS_PER_FRAME := 4

var mix := MixData.new()

var _sounds: Dictionary[StringName, SoundData] = {}
var _musics: Dictionary[StringName, MusicData] = {}
var _ambiences: Dictionary[StringName, AmbienceData] = {}
var _rooms: Dictionary[StringName, RoomData] = {}
var _streams: Dictionary[String, AudioStream] = {}  ## パス → 音。無いファイルは null
var _queue: Array[String] = []


func _init() -> void:
	var mix_file := _read_file("res://data/audio_mix.json", true)
	mix = MixData.from_dict(&"audio_mix.json", _table(mix_file, "mix"))
	_fill(_rooms, _table(mix_file, "rooms"), RoomData.from_dict)
	_fill(_sounds, _table(_read_file("res://data/sounds.json", true), "sounds"), SoundData.from_dict)
	# 曲と環境音の表は AUD-3 が作る。無い間は、どの ID も「無い音」になる。
	var music_file := _read_file("res://data/music.json", false)
	_fill(_musics, _table(music_file, "music"), MusicData.from_dict)
	_fill(_ambiences, _table(music_file, "ambience"), AmbienceData.from_dict)
	for id: StringName in _sounds:
		for file: StringName in _sounds[id].files:
			_queue.append(SFX % file)
	for id: StringName in _musics:
		for stem: StringName in _musics[id].stems:
			_queue.append(MUSIC % stem)
	for id: StringName in _ambiences:
		_queue.append_array([AMBIENCE % _ambiences[id].wind, AMBIENCE % _ambiences[id].water])


## 毎フレーム 1 回。先に読む物が残っていれば進める。
func load_some() -> void:
	for step: int in LOADS_PER_FRAME:
		if _queue.is_empty():
			return
		_load(_queue.pop_front())


## 無ければ null。
func get_sound(id: StringName) -> SoundData:
	return _sounds.get(id)


func get_music(id: StringName) -> MusicData:
	return _musics.get(id)


func get_ambience(id: StringName) -> AmbienceData:
	return _ambiences.get(id)


func get_room(id: StringName) -> RoomData:
	return _rooms.get(id)


func load_sfx(file: StringName, loop: bool = false) -> AudioStream:
	var stream := _load(SFX % file)
	var wave := stream as AudioStreamWAV
	if loop and wave != null and wave.loop_mode == AudioStreamWAV.LOOP_DISABLED:
		wave.loop_end = roundi(wave.get_length() * wave.mix_rate)
		wave.loop_mode = AudioStreamWAV.LOOP_FORWARD
	return stream


## 繰り返す形で返す。
func load_music(file: StringName, loop_from: float = 0.0) -> AudioStream:
	return _looped(_load(MUSIC % file), loop_from)


func load_ambience(file: StringName) -> AudioStream:
	return _looped(_load(AMBIENCE % file), 0.0)


## 終了の前。再生中の音をつかんだままにしない。
func clear() -> void:
	_queue.clear()
	_streams.clear()


func _looped(stream: AudioStream, from: float) -> AudioStream:
	var ogg := stream as AudioStreamOggVorbis
	if ogg != null:
		ogg.loop = true
		ogg.loop_offset = from
	return stream


func _load(path: String) -> AudioStream:
	if not _streams.has(path):
		_streams[path] = load(path) as AudioStream if ResourceLoader.exists(path) else null
	return _streams[path]


func _fill(into: Dictionary, rows: Dictionary, build: Callable) -> void:
	for id: String in rows:
		if rows[id] is Dictionary:
			into[StringName(id)] = build.call(StringName(id), rows[id])
		else:
			push_error("SoundLibrary: %s が { } の形でない" % id)


func _table(root: Dictionary, key: String) -> Dictionary:
	return root[key] if root.get(key) is Dictionary else {}


func _read_file(path: String, required: bool) -> Dictionary:
	if not FileAccess.file_exists(path):
		if required:
			push_error("SoundLibrary: ファイルがない: " + path)
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK:
		push_error("SoundLibrary: %s の %d 行目の近くが読めない: %s" % [path, json.get_error_line() + 1, json.get_error_message()])
		return {}
	var root: Dictionary = json.data if json.data is Dictionary else {}
	if root.get("format") != float(FORMAT):
		push_error("SoundLibrary: %s の format が %d でない" % [path, FORMAT])
	return root
