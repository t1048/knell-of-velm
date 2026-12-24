class_name SfxPlayer
extends Node
## 効果音の再生（audio.md 6.3・6.5）。声を使い回し、変化を選び、足りなければ弱い音から譲らせる。
## どの音をいつ鳴らすかは CombatSounds と、各部品の AudioManager の呼び出し。

signal played(id: StringName, file: StringName, volume_db: float)
signal skipped(id: StringName, reason: String)  ## 確認のための知らせ。鳴らさなかった理由

const VOICES_3D := 24
const VOICES_FLAT := 6
const VOICES_UI := 4
const TOP := 5  ## いちばん強い優先順位。奪われない
const RESERVED := 4  ## 3D の声のうち、TOP だけが使える数
const CUE := "cue_"  ## 敵の合図。壁でも弱めず、画面の外からは大きくする
const AMBIENT := "amb_"  ## 環境の時々鳴る音。環境音の音量に従う
const WALL_MASK := 1  ## 音をさえぎる層: world
const OPEN_CUTOFF := 20500.0  ## 距離で高い音を落とす処理を切る値（Godot の決まり）
const FAR_CUTOFF := 5000.0  ## 同じ処理の、ふだんの値
const BODY_STARTS: Array[String] = ["swing_", "step_"]  ## 壁の向こうなら弱める音: 体の声と動き
const BODY_ENDS: Array[String] = ["_idle", "_alert", "_windup", "_voice", "_hurt", "_die", "_wake"]
const CROWD_TAIL := 0.8  ## 振りかぶりの声が鳴ってから、気配と足音を下げておく秒

var _library: SoundLibrary
var _mixer: AudioMixer
var _spatial: Array[SoundVoice] = []
var _flat: Array[SoundVoice] = []
var _ui: Array[SoundVoice] = []
var _last_pick: Dictionary[StringName, int] = {}
var _last_time: Dictionary[StringName, float] = {}
var _clock: float = 0.0
var _crowd_until: float = -1.0
var _count: int = 0


func setup(library: SoundLibrary, mixer: AudioMixer) -> void:
	_library = library
	_mixer = mixer
	for index: int in VOICES_3D:
		_spatial.append(SoundVoice.new(self, true, &""))
	for index: int in VOICES_FLAT:
		_flat.append(SoundVoice.new(self, false, &"SFX"))
	for index: int in VOICES_UI:
		_ui.append(SoundVoice.new(self, false, &"UI"))


func _process(delta: float) -> void:
	_clock += delta


## 位置なし。無い ID なら false。
func play_flat(id: StringName, volume_db: float = 0.0, on_ui: bool = false) -> bool:
	var data := _library.get_sound(id)
	if data == null:
		return false
	var file := _pick(data, -1)
	var stream := _library.load_sfx(file)
	if stream == null:
		return false
	if not _passes_gap(data):
		return true
	var voice := _take(_ui if on_ui else _flat, 0, data, 0.0)
	if voice != null:
		_start(voice, data, file, stream, volume_db, 1.0, 0.0)
	return true


## pick は変化の番号（-1 は選ばせる）。無い ID なら false。
func play_at(id: StringName, position: Vector3, volume_db: float = 0.0, pitch: float = 1.0, pick: int = -1) -> bool:
	var data := _library.get_sound(id)
	if data != null and data.reach == SoundData.FLAT:
		return play_flat(id, volume_db)
	if data == null:
		return false
	var file := _pick(data, pick)
	var stream := _library.load_sfx(file)
	if stream == null:
		return false
	var mix := _library.mix
	var reach: Vector2 = mix.reach.get(data.reach, Vector2(7.0, 32.0))
	var camera := get_viewport().get_camera_3d()
	var ear := camera.global_position if camera != null else position
	var distance := ear.distance_to(position)
	if distance > reach.y:
		skipped.emit(id, "遠い")
		return true
	if not _passes_gap(data):
		return true
	var name_text := String(id)
	var cutoff := FAR_CUTOFF
	if name_text.begins_with(CUE):
		cutoff = OPEN_CUTOFF
		if camera != null and not camera.is_position_in_frustum(position):
			volume_db += mix.cue_offscreen_db
	elif _is_body_sound(name_text) and _is_walled(ear, position):
		cutoff = mix.wall_cutoff
		volume_db += mix.wall_db
	if name_text.ends_with("_windup") or name_text.ends_with("_voice"):
		_crowd_until = _clock + CROWD_TAIL
	elif _clock < _crowd_until and (name_text.ends_with("_idle") or name_text.begins_with("step_")):
		volume_db += mix.crowd_db
	var voice := _take(_spatial, RESERVED, data, distance)
	if voice == null:
		return true
	var bus := &"Room"
	if name_text.begins_with(AMBIENT):
		bus = &"Ambience"
	elif data.reach == SoundData.WIDE:
		bus = &"SFX"  # 大鐘と三つの鐘は、ファイルの中に響きがある
	voice.place(position, reach, bus, cutoff)
	_start(voice, data, file, stream, volume_db, pitch, distance)
	return true


## ポーズ。画面の音は止めない。
func set_paused(paused: bool) -> void:
	for voice: SoundVoice in _spatial + _flat:
		voice.set_paused(paused)


## 区域の入れ替え。
func stop_spatial() -> void:
	for voice: SoundVoice in _spatial:
		voice.stop()


func stop_all() -> void:
	for voice: SoundVoice in _spatial + _flat + _ui:
		voice.stop()


## 今鳴っている 3D の声の数。
func count_spatial() -> int:
	return _spatial.filter(func(voice: SoundVoice) -> bool: return voice.is_busy()).size()


func _start(voice: SoundVoice, data: SoundData, file: StringName, stream: AudioStream, volume_db: float,
		pitch: float, distance: float) -> void:
	_count += 1
	voice.id = data.id
	voice.priority = data.priority
	voice.distance = distance
	voice.order = _count
	voice.start(stream, data.volume + volume_db, pitch * (1.0 + randf_range(-data.pitch, data.pitch)))
	if not data.duck.is_empty():
		_mixer.duck(data.duck[0], data.duck[3] if data.duck.size() > 3 else data.duck[0], data.duck[1], data.duck[2])
	played.emit(data.id, file, data.volume + volume_db)


## 直前と同じ物は続けない。
func _pick(data: SoundData, wanted: int) -> StringName:
	var size := data.files.size()
	if size == 0:
		return &""
	var index := clampi(wanted, 0, size - 1)
	if wanted < 0:
		index = randi() % size
		if size > 1 and index == _last_pick.get(data.id, -1):
			index = (index + 1 + randi() % (size - 1)) % size
	_last_pick[data.id] = index
	return data.files[index]


func _passes_gap(data: SoundData) -> bool:
	if _clock - _last_time.get(data.id, -INF) < data.gap:
		skipped.emit(data.id, "直前と重なる")
		return false
	_last_time[data.id] = _clock
	return true


## 使う声。無ければ null。同じ ID が上限なら、その古い物を使い直す。
func _take(pool: Array[SoundVoice], reserved: int, data: SoundData, distance: float) -> SoundVoice:
	var free: SoundVoice = null
	var weakest: SoundVoice = null
	var oldest_same: SoundVoice = null
	var same := 0
	var ordinary := 0
	for voice: SoundVoice in pool:
		if not voice.is_busy():
			free = voice
			continue
		if voice.id == data.id:
			same += 1
			if oldest_same == null or voice.order < oldest_same.order:
				oldest_same = voice
		if voice.priority < TOP:
			ordinary += 1
			if weakest == null or voice.yields_before(weakest):
				weakest = voice
	if same >= data.max:
		return oldest_same
	if free != null and (data.priority >= TOP or ordinary < pool.size() - reserved):
		return free
	if weakest == null or weakest.priority > data.priority \
			or weakest.priority == data.priority and weakest.distance < distance:
		skipped.emit(data.id, "声が足りない")
		return null
	skipped.emit(weakest.id, "%s に譲った" % data.id)
	return weakest


## 扉や仕掛けの音は、置いた点が壁の中になりやすいので調べない。
func _is_body_sound(id: String) -> bool:
	return BODY_STARTS.any(func(part: String) -> bool: return id.begins_with(part)) \
			or BODY_ENDS.any(func(part: String) -> bool: return id.ends_with(part))


func _is_walled(ear: Vector3, position: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(ear, position, WALL_MASK)
	return not get_viewport().world_3d.direct_space_state.intersect_ray(query).is_empty()
