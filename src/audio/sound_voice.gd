class_name SoundVoice
extends RefCounted
## 声 1 つ。3D か、位置なしのプレイヤーを 1 つ持って使い回す。

var id: StringName  ## 最後に鳴らした音
var priority: int = 0
var distance: float = 0.0  ## 鳴らし始めたときの、聞く位置からの m
var order: int = 0  ## 小さいほど古い

var _flat: AudioStreamPlayer
var _spatial: AudioStreamPlayer3D


func _init(parent: Node, spatial: bool, bus: StringName) -> void:
	if spatial:
		_spatial = AudioStreamPlayer3D.new()
		_spatial.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		_spatial.panning_strength = 0.8
		parent.add_child(_spatial)
	else:
		_flat = AudioStreamPlayer.new()
		_flat.bus = bus
		parent.add_child(_flat)


## 止めている（ポーズ）間も true。
func is_busy() -> bool:
	if _spatial != null:
		return _spatial.playing or _spatial.stream_paused
	return _flat.playing or _flat.stream_paused


## 鳴っている物は、エンジンが次のミックスの区切り（約 10 ミリ秒）で滑らかに消すので、そのまま始めてよい。
func start(stream: AudioStream, volume_db: float, pitch: float) -> void:
	if _spatial != null:
		_spatial.stream_paused = false
		_spatial.stream = stream
		_spatial.volume_db = volume_db
		_spatial.max_db = maxf(volume_db, 0.0)
		_spatial.pitch_scale = pitch
		_spatial.play()
	else:
		_flat.stream_paused = false
		_flat.stream = stream
		_flat.volume_db = volume_db
		_flat.pitch_scale = pitch
		_flat.play()


## start の前に呼ぶ。reach は unit_size と max_distance。
func place(position: Vector3, reach: Vector2, bus: StringName, cutoff_hz: float) -> void:
	_spatial.global_position = position
	_spatial.unit_size = reach.x
	_spatial.max_distance = reach.y
	_spatial.bus = bus
	_spatial.attenuation_filter_cutoff_hz = cutoff_hz


func set_paused(paused: bool) -> void:
	if _spatial != null:
		_spatial.stream_paused = paused and is_busy()
	else:
		_flat.stream_paused = paused and is_busy()


func stop() -> void:
	if _spatial != null:
		_spatial.stop()
		_spatial.stream_paused = false
		_spatial.stream = null
	else:
		_flat.stop()
		_flat.stream_paused = false
		_flat.stream = null


## 声が足りないとき、other より先に止めるか。優先が低い → 遠い → 古い の順。
func yields_before(other: SoundVoice) -> bool:
	if priority != other.priority:
		return priority < other.priority
	if not is_equal_approx(distance, other.distance):
		return distance > other.distance
	return order < other.order
