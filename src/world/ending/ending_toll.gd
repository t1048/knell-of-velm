extends Node3D
## 街の鐘 B の見た目。大鐘につられて揺れる。原点は台の下の真ん中（TollBell と同じ）。

const PALE := Color("#A9E4F0")
const MARK_GLOW := 1.6
const PERIOD := 2.8
const FADE := 0.16

@export var part: PackedScene  ## toll_bell.glb
@export var kit: Material
@export var letter: String = "b"

var _bell: MeshInstance3D
var _look: ShaderMaterial
var _swing := Pendulum.new(PERIOD, FADE)
var _lit: float = 0.0


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var look := WorldPart.place(self, part, [], kit)
	_bell = WorldPart.find(look, "toll_bell_bell")
	var crack := WorldPart.find(look, "toll_bell_crack")
	_look = WorldPart.own_material(crack)
	for mark: String in ["a", "b", "c"]:
		var mesh := WorldPart.find(look, "toll_bell_mark_" + mark)
		mesh.visible = mark == letter
		mesh.set_surface_override_material(0, _look)
	_show()


## 揺れ始める。swing 度まで振れる（7 度で脚に当たる）。
func ring(swing: float) -> void:
	_swing.angle = 0.0
	_swing.kick(swing)
	_lit = 1.0


func _physics_process(delta: float) -> void:
	_swing.swing_free(delta)
	_lit = maxf(_lit - delta / 6.0, 0.25)
	_show()


func _show() -> void:
	_bell.rotation_degrees.x = _swing.angle
	_look.set_shader_parameter(&"glow", MARK_GLOW * _lit)
