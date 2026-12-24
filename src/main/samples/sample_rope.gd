extends SamplePart
## 大鐘の綱の見本（結末「弔鐘」）。使う間、剣と盾は隠れる（data の weapons: false）。
# STUB: WLD-14・END-1 … 本物の綱と FinalChoice ができたら消す。

const TOP := 5.0
const WORN: Array[float] = [1.73, 1.56]  ## すり減った所の高さ。右手と左手

@onready var _track := PropTrack.find(&"ring_great_bell", &"rope_up")
var _rope: Node3D


func _ready() -> void:
	_rope = Node3D.new()
	_rope.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_rope)
	_add_tube(0.016, TOP - 0.6, (TOP + 0.6) * 0.5, Color("#6E6552"))
	for height: float in WORN:
		_add_tube(0.0175, 0.13, height, Color("#B9B4A2"))


func advance_use(time: float) -> void:
	_rope.position.y = _track.sample(time)


func _add_tube(radius: float, length: float, middle: float, color: Color) -> void:
	var tube := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	mesh.material = material
	tube.mesh = mesh
	tube.position.y = middle
	_rope.add_child(tube)
