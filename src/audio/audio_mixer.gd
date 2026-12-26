class_name AudioMixer
extends Node
## バスの音量・曲と環境音を下げる規則・低域通過・部屋の響き（audio.md 6 章）。
## 下げる規則が重なったら、いちばん深い値を使う（足し算しない）。

const MASTER := &"Master"
const MUSIC := &"Music"
const AMBIENCE := &"Ambience"
const SFX := &"SFX"
const ROOM := &"Room"
const UI := &"UI"
const SETTINGS: Dictionary[StringName, StringName] = {  ## バス → 設定のキー。UI は効果音に従う
	MASTER: &"audio/master", MUSIC: &"audio/music", AMBIENCE: &"audio/ambience",
	SFX: &"audio/sfx", UI: &"audio/sfx",
}
const ATTACK := 0.05  ## 下がりきるまでの秒
const OPEN_CUTOFF := 20000.0  ## 低域通過を切っておく値
const GLIDE := 1.0  ## 屋内と部屋の響きが移る秒
const PAUSE_GLIDE := 0.15
const SILENT := -80.0

var _mix := MixData.new()
var _base: Dictionary[StringName, float] = {}  ## バス → 設定の音量 dB
var _ducks: Array[Duck] = []
var _holds: Dictionary[StringName, Duck] = {}
var _paused: bool = false
var _indoor: bool = false
var _indoor_level: float = 0.0  ## 0 = 屋外、1 = 屋内
var _cutoff: Dictionary[StringName, float] = {MUSIC: OPEN_CUTOFF, AMBIENCE: OPEN_CUTOFF}
var _room := RoomData.new()  ## 今の値。_room_goal へ移っていく
var _room_goal := RoomData.new()
var _room_left: float = 0.0


## 下げる規則 1 つ。level が 0 → 1 → 0 と動く。
class Duck:
	var music: float
	var ambience: float
	var left: float  ## 下げたままにする残りの秒
	var release: float
	var level: float = 0.0

	func _init(music_db: float, ambience_db: float, seconds: float, release_seconds: float) -> void:
		music = music_db
		ambience = ambience_db
		left = maxf(seconds, ATTACK)
		release = maxf(release_seconds, 0.01)

	## 終わったら false。
	func step(delta: float) -> bool:
		if left > 0.0:
			left -= delta
			level = minf(level + delta / ATTACK, 1.0)
			return true
		level -= delta / release
		return level > 0.0


func setup(mix: MixData) -> void:
	_mix = mix
	Settings.changed.connect(_on_setting_changed)
	_read_settings()
	_apply_volumes()


func _process(delta: float) -> void:
	_ducks = _ducks.filter(func(duck_now: Duck) -> bool: return duck_now.step(delta))
	for id: StringName in _holds.keys():
		if not _holds[id].step(delta):
			_holds.erase(id)
	_indoor_level = move_toward(_indoor_level, 1.0 if _indoor else 0.0, delta / GLIDE)
	_apply_volumes()
	_glide_cutoff(MUSIC, _mix.pause_cutoff if _paused else OPEN_CUTOFF, delta)
	var ambience_goal := _mix.indoor_cutoff if _indoor else OPEN_CUTOFF
	_glide_cutoff(AMBIENCE, minf(ambience_goal, _mix.pause_cutoff) if _paused else ambience_goal, delta)
	_glide_room(delta)


## seconds の間だけ下げ、release で戻す。値は負の dB。
func duck(music_db: float, ambience_db: float, seconds: float, release: float) -> void:
	_ducks.append(Duck.new(music_db, ambience_db, seconds, release))


## data の holds にある名前の値で、unhold まで下げておく。
func hold(id: StringName) -> void:
	var depth: Vector2 = _mix.holds.get(id, Vector2.ZERO)
	var before := _holds.get(id) as Duck
	_holds[id] = Duck.new(depth.x, depth.y, INF, _mix.releases.get(id, 0.5))
	if before != null:
		_holds[id].level = before.level


func unhold(id: StringName) -> void:
	if _holds.has(id):
		_holds[id].left = 0.0


func set_paused(paused: bool) -> void:
	_paused = paused
	if paused:
		hold(&"pause")
	else:
		unhold(&"pause")


func set_indoor(indoor: bool) -> void:
	_indoor = indoor


## 3D の音に付く響き。null なら響きなし。
func set_room(room: RoomData) -> void:
	_room_goal = RoomData.new() if room == null else room
	_room_left = GLIDE


## 今の、下げる規則と設定を合わせた大きさ dB。
func get_bus_db(bus: StringName) -> float:
	return AudioServer.get_bus_volume_db(AudioServer.get_bus_index(bus))


func _on_setting_changed(key: StringName) -> void:
	if key in SETTINGS.values():
		_read_settings()
		_apply_volumes()


## つまみの真ん中が、耳にも半分くらいになるように 2 乗する。0 は消音。
func _read_settings() -> void:
	for bus: StringName in SETTINGS:
		var value := clampf(float(Settings.get_value(SETTINGS[bus])), 0.0, 1.0)
		_base[bus] = maxf(linear_to_db(value * value), SILENT)
		AudioServer.set_bus_mute(AudioServer.get_bus_index(bus), value <= 0.0)


func _apply_volumes() -> void:
	var music := 0.0
	var ambience := 0.0
	for one: Duck in _ducks + _holds.values():
		music = minf(music, one.music * one.level)
		ambience = minf(ambience, one.ambience * one.level)
	ambience += _mix.indoor_db * _indoor_level
	for bus: StringName in _base:
		var extra := music if bus == MUSIC else ambience if bus == AMBIENCE else 0.0
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index(bus), maxf(_base[bus] + extra, SILENT))


## 耳には比で聞こえるので、比で動かす。
func _glide_cutoff(bus: StringName, goal: float, delta: float) -> void:
	if is_equal_approx(_cutoff[bus], goal):
		return
	var seconds := PAUSE_GLIDE if _paused or bus == MUSIC else GLIDE
	var octaves := log(OPEN_CUTOFF / _mix.pause_cutoff) / seconds * delta
	_cutoff[bus] = exp(move_toward(log(_cutoff[bus]), log(goal), octaves))
	var index := AudioServer.get_bus_index(bus)
	var filter := AudioServer.get_bus_effect(index, 0) as AudioEffectLowPassFilter
	filter.cutoff_hz = _cutoff[bus]
	AudioServer.set_bus_effect_enabled(index, 0, _cutoff[bus] < OPEN_CUTOFF * 0.99)


func _glide_room(delta: float) -> void:
	if _room_left <= 0.0:
		return
	var share := minf(delta / _room_left, 1.0)
	_room_left -= delta
	_room.size = lerpf(_room.size, _room_goal.size, share)
	_room.damping = lerpf(_room.damping, _room_goal.damping, share)
	_room.predelay = lerpf(_room.predelay, _room_goal.predelay, share)
	_room.amount = lerpf(_room.amount, _room_goal.amount, share)
	var reverb := AudioServer.get_bus_effect(AudioServer.get_bus_index(ROOM), 0) as AudioEffectReverb
	reverb.room_size = _room.size
	reverb.damping = _room.damping
	reverb.predelay_msec = _room.predelay
	reverb.wet = _room.amount
