class_name AmbiencePlayer
extends Node
## 環境音: 風と水の 2 層、時々鳴る音、遠い鐘（audio.md 5 章）。

const FAR_BELL := &"amb_far_bell"  ## 変化の a・b・c が D・F・E♭
const TOLLS: Array[StringName] = [&"a.bell.rung", &"b.bell.rung", &"c.bell.rung"]  ## 打つ順は A → B → C
const LAST_FIRST := 2.5  ## 通路に入ってから、直前の鐘の余韻が初めて届くまで 秒
const LOW_BELL := Vector2(-5.0, 0.5)  ## 壁越しの低い響き: 遠い鐘からの大きさの差 dB と、再生の速さ（半分で 1 オクターブ下、長さ 2 倍）
const LIFT_SPEED := 3.0  ## 高さで変わる風の強さが動く速さ 毎秒 dB。落ちたときも急に変えない
const HEIGHT := Vector2(1.0, 4.0)  ## 時々鳴る音を置く、主人公からの高さ m

var _library: SoundLibrary
var _sfx: SfxPlayer
var _beds: Array[Bed] = []
var _current: Bed  ## 無ければ null
var _id: StringName
var _quiet: bool = false  ## 戦いの間は、時々鳴る音と遠い鐘を出さない
var _waits: Array[float] = []  ## shots ごとの、次に鳴るまでの秒
var _far_wait: float = 0.0
var _far_next: int = -1  ## 続けて鳴らす遠い鐘の番号。鳴らしていなければ -1
var _last_wait: float = 0.0
var _low_wait: float = 0.0
var _hush: float = 0.0


## 風と水 1 組。
class Bed:
	var players: Array[AudioStreamPlayer] = []
	var gain: float = 0.0
	var goal: float = 0.0
	var rate: float = 0.0
	var lift: float = 0.0  ## 高さで風に足す dB

	func _init(parent: Node) -> void:
		for index: int in 2:
			var player := AudioStreamPlayer.new()
			player.bus = AudioMixer.AMBIENCE
			parent.add_child(player)
			players.append(player)

	func step(delta: float) -> void:
		gain = move_toward(gain, goal, rate * delta)
		if gain <= 0.0 and goal <= 0.0:
			stop()
		for index: int in players.size():
			var more := lift if index == 0 else 0.0
			players[index].volume_db = maxf(linear_to_db(gain) + more, AudioMixer.SILENT)

	func fade_to(wanted: float, seconds: float) -> void:
		goal = wanted
		rate = 1.0 / maxf(seconds, 0.001)

	func stop() -> void:
		gain = 0.0
		for player: AudioStreamPlayer in players:
			player.stop()
			player.stream = null


func setup(library: SoundLibrary, sfx: SfxPlayer) -> void:
	_library = library
	_sfx = sfx
	for index: int in 2:
		_beds.append(Bed.new(self))
	Events.boss_ended.connect(_on_boss_ended)


func _process(delta: float) -> void:
	for bed: Bed in _beds:
		bed.step(delta)
	if _current == null or get_tree().paused:
		return
	_hush = maxf(_hush - delta, 0.0)
	_current.lift = move_toward(_current.lift, _get_lift(), LIFT_SPEED * delta)
	_step_shots(delta)
	_step_far_bell(delta)
	_step_last_bell(delta)
	_step_low_bell(delta)


## 無い ID なら false。そのときも前の環境音は消える。
func play(id: StringName, fade: float) -> bool:
	if id == _id:
		return true
	_id = id
	if _current != null:
		_current.fade_to(0.0, fade)
	_current = null
	_waits.clear()
	_far_next = -1
	var data := _library.get_ambience(id)
	if data == null:
		return false
	var bed := _beds[0] if _beds[0].gain <= _beds[1].gain else _beds[1]
	bed.stop()
	bed.players[0].stream = _library.load_ambience(data.wind)
	bed.players[1].stream = _library.load_ambience(data.water)
	for player: AudioStreamPlayer in bed.players:
		if player.stream != null:
			player.volume_db = AudioMixer.SILENT
			player.play()
	bed.fade_to(1.0, fade)
	_current = bed
	bed.lift = _get_lift()
	for shot: Dictionary in data.shots:
		_waits.append(_between(shot["wait"]))
	_far_wait = _next_far_wait()
	_last_wait = LAST_FIRST
	_low_wait = _library.mix.victory_hush
	return bed.players[0].stream != null or bed.players[1].stream != null


func stop_now() -> void:
	_id = &""
	_current = null
	for bed: Bed in _beds:
		bed.goal = 0.0
		bed.stop()


func set_quiet(quiet: bool) -> void:
	_quiet = quiet


## 倒した後の鐘と海の音だけを聞かせる。
func _on_boss_ended(_boss_id: StringName, defeated: bool) -> void:
	if defeated:
		_hush = maxf(_hush, _library.mix.victory_hush)


func _step_shots(delta: float) -> void:
	var shots := _library.get_ambience(_id).shots
	for index: int in shots.size():
		_waits[index] -= delta
		if _waits[index] <= 0.0:
			_waits[index] = _between(shots[index]["wait"])
			if not _quiet and _hush <= 0.0:
				_place(shots[index]["id"], -1)


func _step_far_bell(delta: float) -> void:
	var rung := _count_tolls()
	if rung == 0 or not _library.get_ambience(_id).far_bell:
		return
	_far_wait -= delta
	if _far_wait > 0.0:
		return
	if _far_next < 0 and (_quiet or _hush > 0.0):
		_far_wait = _next_far_wait()
		return
	_far_next = maxi(_far_next, 0)
	_place(FAR_BELL, _far_next)
	_far_next += 1
	_far_wait = _library.mix.far_bell_step
	if _far_next >= rung:
		_far_next = -1
		_far_wait = _next_far_wait()
		if rung == TOLLS.size():
			_hush = _library.mix.far_bell_hush


## 打つ順は決まっているので、打った数の最後が、直前に打った鐘。
func _step_last_bell(delta: float) -> void:
	var waits := _library.get_ambience(_id).last_bell
	var rung := _count_tolls()
	if rung == 0 or waits == Vector2.ZERO:
		return
	_last_wait -= delta
	if _last_wait > 0.0:
		return
	_last_wait = _between(waits)
	if not _quiet and _hush <= 0.0:
		_place(FAR_BELL, rung - 1)


## 墓所の鐘が戻った後だけ、石の中に低い響きが残る。遠い鐘 E♭ を 1 オクターブ下げて使う。
func _step_low_bell(delta: float) -> void:
	var waits := _library.get_ambience(_id).low_bell
	if waits == Vector2.ZERO or not GameState.has_flag(TOLLS[-1]):
		return
	_low_wait -= delta
	if _low_wait > 0.0:
		return
	_low_wait = _between(waits)
	if not _quiet and _hush <= 0.0:
		_place(FAR_BELL, TOLLS.size() - 1, LOW_BELL.x, LOW_BELL.y)


## 主人公から少し離れた、適当な向きに置く。
func _place(id: StringName, pick: int, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var player := Game.get_player()
	if player == null:
		return
	var away := Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU) * _between(_library.mix.shot_distance)
	_sfx.play_at(id, player.global_position + away + Vector3.UP * _between(HEIGHT), volume_db, pitch, pick)


## 塔を登るほど、風が強く聞こえる（大鐘楼）。
func _get_lift() -> float:
	var data := _library.get_ambience(_id)
	var player := Game.get_player()
	if player == null or data.climb.x == data.climb.y:
		return 0.0
	var share := clampf(inverse_lerp(data.climb.x, data.climb.y, player.global_position.y), 0.0, 1.0)
	return lerpf(data.climb_db.x, data.climb_db.y, share)


func _count_tolls() -> int:
	var count := 0
	for flag: StringName in TOLLS:
		if GameState.has_flag(flag):
			count += 1
	return count


func _next_far_wait() -> float:
	var waits := _library.mix.far_bells
	return _between(waits[clampi(_count_tolls(), 1, waits.size()) - 1]) if not waits.is_empty() else INF


func _between(span: Vector2) -> float:
	return randf_range(span.x, span.y)
