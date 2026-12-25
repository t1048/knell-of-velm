class_name LancerSeam
extends Node
## 塩の槍兵の、関節の目地の青い光。強さは技とクリップの events の seam（"強さ,かける秒"）で移る。
## ふだん 1.0、突進の構えで 4.0、死亡で 0。光源は置かない。点の並びは霧に沈まず、遠くから先に見える（characters-notes.md 17 章）。

const MATERIAL := "lancer_seam"  ## 光る面の、素材の名前
const COLOR := Color("#5FB8FF")
const ENERGY := 3.0  ## 強さ 1.0 のときの光
const TINT := Color(0.4, 0.4, 0.4)  ## 元の色を沈めて、光の色を出す
const DARK := 0.02  ## これより弱ければ消えている

var _parts: Array[BaseMaterial3D] = []
var _level: float = 1.0
var _from: float = 1.0
var _to: float = 1.0
var _time: float = 0.0
var _seconds: float = 0.0


func _ready() -> void:
	set_process(false)


## モデルと着せ方が決まった後に 1 回。
func setup(anim: AnimDriver) -> void:
	for node: Node in anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for surface: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
			if base == null or base.resource_name != MATERIAL:
				continue
			var own := make_look(base, true)
			mesh.set_surface_override_material(surface, own)
			_parts.append(own)
	if _parts.is_empty():
		push_error("LancerSeam: 素材 %s が無い" % MATERIAL)
	_show()


## 光る面の材質。lit は、点いている間（霧に沈まない）の描き方。どちらも、初めて区域に立つ暗転の間に用意してある（look_warm.gd）。
static func make_look(base: BaseMaterial3D, lit: bool) -> BaseMaterial3D:
	var own := base.duplicate() as BaseMaterial3D
	own.emission_enabled = true
	own.emission_texture = base.albedo_texture
	own.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	own.emission = COLOR
	own.albedo_color = TINT
	own.disable_fog = lit
	return own


## events の seam の値。"強さ,かける秒"
func follow(value: String) -> void:
	var pair := value.split_floats(",")
	if pair.size() == 2:
		fade_to(pair[0], pair[1])
	else:
		push_error("LancerSeam: seam の値が「強さ,秒」でない: " + value)


func fade_to(level: float, seconds: float) -> void:
	_from = _level
	_to = level
	_time = 0.0
	_seconds = maxf(seconds, 0.001)
	set_process(true)


## 移っている先の強さ。
func get_goal() -> float:
	return _to


func get_level() -> float:
	return _level


func reset() -> void:
	_level = 1.0
	_from = 1.0
	_to = 1.0
	set_process(false)
	_show()


func _process(delta: float) -> void:
	_time += delta
	_level = lerpf(_from, _to, clampf(_time / _seconds, 0.0, 1.0))
	_show()
	if _time >= _seconds:
		set_process(false)


func _show() -> void:
	for part: BaseMaterial3D in _parts:
		part.emission_energy_multiplier = ENERGY * _level
		if part.disable_fog != (_level > DARK):
			part.disable_fog = _level > DARK
