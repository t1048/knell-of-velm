class_name BellWave
extends MeshInstance3D
## 鐘が鳴ったとき、音の輪が 1 度だけ床と壁を伝って広がる。鐘の子に置き、play を呼ぶ。出ていない間は描かない。
## 当たりは無い。ボスの避ける輪（RingWave）とは別の物で、こちらは床の上の線だけが光る。

const SHADER := "res://src/world/objects/bell_wave.gdshader"  ## preload にしない。区域は裏で読むので、終了時に 1 個漏れる
const MARGIN := 1.15  ## 輪を包む球の、輪に対する大きさ（球は角ばっているので、その分も含む）

var _look: ShaderMaterial
var _age: float = INF
var _seconds: float = 1.0
var _reach: float = 1.0
var _strength: float = 1.0


func _ready() -> void:
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 16
	ball.rings = 8
	mesh = ball
	_look = ShaderMaterial.new()
	_look.shader = load(SHADER)
	_look.set_meta(&"flat_ok", "計算だけで描く鐘の音の輪")
	material_override = _look
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	hide()
	set_process(false)


## reach m まで、seconds 秒で広がる。strength は明るさ 0〜1。
func play(color: Color, reach: float, seconds: float, strength: float) -> void:
	_look.set_shader_parameter(&"color", color)
	_look.set_shader_parameter(&"center", global_position)
	_reach = reach
	_seconds = seconds
	_strength = strength
	_age = 0.0
	_spread()
	show()
	set_process(true)


func _process(delta: float) -> void:
	_age += delta
	if _age >= _seconds:
		hide()
		set_process(false)
	else:
		_spread()


func _spread() -> void:
	var done := _age / _seconds
	var front := _reach * (1.0 - pow(1.0 - done, 1.7))
	scale = Vector3.ONE * maxf(front + 1.0, 1.0) * MARGIN
	_look.set_shader_parameter(&"front", front)
	_look.set_shader_parameter(&"strength", _strength * (1.0 - done) * smoothstep(0.0, 0.06, done))
