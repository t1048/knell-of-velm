extends Node
## 大鐘の綱を、引く人の手に合わせて上下させる。綱の動きは、体と同じ式から書き出した表（PropTrack）。

@export var keeper: NodePath  ## 綱を引く EndingActor
@export var bell: NodePath  ## GreatBell

var _track: PropTrack
var _rope: MeshInstance3D
var _rest: float = 0.0
var _keeper: EndingActor


func _init() -> void:
	process_physics_priority = 10  # 体の姿勢が決まった後


func _ready() -> void:
	set_physics_process(false)
	owner.ready.connect(_tie)  # 鐘と人の用意は、この後で済む


func _tie() -> void:
	set_physics_process(true)
	_keeper = get_node(keeper) as EndingActor
	_track = PropTrack.find(&"ring_great_bell", &"rope_up")
	_rope = (get_node(bell) as GreatBell).get_mesh("rope")
	_rope.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rest = _rope.position.y


func _physics_process(_delta: float) -> void:
	_rope.position.y = _rest + _track.sample(_keeper.get_anim().get_time())
