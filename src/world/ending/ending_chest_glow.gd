extends Node3D
## 主人公の胸の小鐘の光。息のように弱くなって消える。EndingActor（主人公）の子に置く。

const BONE := &"ChestBell1"
const PALE := Color("#A9E4F0")
const BREATH := 1.6  ## ひと息の秒
const ENERGY := 2.6
const RANGE := 4.2
const HALO := 0.9

var _light := OmniLight3D.new()
var _halo: StandardMaterial3D
var _level: float = 1.0
var _step: float = 0.0
var _time: float = 0.0


func _ready() -> void:
	get_parent().ready.connect(_attach)  # 体の骨は、親の用意が済んでから


func _attach() -> void:
	var holder := BoneAttachment3D.new()
	holder.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	(get_parent() as EndingActor).get_anim().get_skeleton().add_child(holder)
	holder.bone_name = BONE
	_light.light_color = PALE
	_light.omni_range = RANGE
	var halo := BearerLamp.make_halo(HALO, 0.5)
	_halo = halo.material_override as StandardMaterial3D
	for part: Node3D in [_light, halo]:
		holder.add_child(part)


## 光をともし、seconds 秒で消えるようにする。
func fade(seconds: float) -> void:
	_level = 1.0
	_step = 1.0 / seconds
	_time = 0.0


func _process(delta: float) -> void:
	if _halo == null:
		return
	_time += delta
	_level = maxf(_level - _step * delta, 0.0)
	var shown := _level * (0.62 + 0.38 * cos(TAU * _time / BREATH))
	_light.light_energy = ENERGY * shown
	_light.visible = shown > 0.005
	_halo.albedo_color = Color(PALE, 0.5 * shown)
