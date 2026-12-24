class_name SoundSpot
extends Marker3D
## 置いた所で、間をあけて鳴り続ける物の音（止まりかけた時計、軒の小鐘）。遠ければ鳴らない（音の表の届く距離）。

const BELL := ^"rest_bell_bell"
const SWING := 7.0  ## 鳴った小鐘の振れ幅 度

@export var sound: StringName
@export var wait: Vector2 = Vector2(2.5, 6.0)  ## 次に鳴るまでの秒 [最短, 最長]
@export var breath: float = 0.0  ## 0 より大きければ、抽選せず、この秒をかけて間が最短 → 最長 → 最短と伸び縮みする
@export var bells: Array[NodePath] = []  ## 鳴るたびに、どれか 1 つが揺れる小鐘（part_look.gd で置いた rest_bell）

var _left: float = 0.0
var _clock: float = 0.0
var _meshes: Array[Node3D] = []
var _swings: Array[Pendulum] = []


func _ready() -> void:
	for path: NodePath in bells:
		var mesh := get_node(path).find_child(String(BELL), true, false) as Node3D
		mesh.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		_meshes.append(mesh)
		_swings.append(Pendulum.new(1.3, 0.35))
	_left = _next()


func _process(delta: float) -> void:
	_clock += delta
	_left -= delta
	if _left <= 0.0:
		_left = _next()
		AudioManager.play_sfx_at(sound, global_position)
		if not _swings.is_empty():
			_swings.pick_random().kick(SWING)
	for index: int in _swings.size():
		if _swings[index].speed != 0.0:
			_swings[index].swing_free(minf(delta, 0.05))
			_meshes[index].rotation_degrees.x = _swings[index].angle


func _next() -> float:
	if breath <= 0.0:
		return randf_range(wait.x, wait.y)
	return lerpf(wait.x, wait.y, 0.5 - 0.5 * cos(TAU * _clock / breath))
