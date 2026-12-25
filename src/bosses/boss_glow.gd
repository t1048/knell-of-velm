class_name BossGlow
extends Node
## 武器や体の一部を、防げない技の間だけ赤橙に光らせる。ボスの子に Glow の名前で置く。
## 光る所は、.glb の中の素材の名前で選ぶ（characters.md 7 章の GLOW。<ID>_clips.json の glow）。入れる・切るは BossBase。

const HOT := Color("#ff4b1f")
const DARKEN := 0.25  ## 光る間の、元の色の濃さ。残すと赤橙が白っぽくなる
const RISE := 0.12
const FALL := 0.25

@export var materials: Array[StringName] = []  ## 素材の名前。例 oar_glow
@export var energy: float = 0.9  ## 上げすぎると、赤橙が桃色に白ける

var _owned: Array[BaseMaterial3D] = []
var _plain: Array[Color] = []
var _lit: bool = false
var _level: float = 0.0


func _ready() -> void:
	set_process(false)


## モデルが置かれた後に 1 回。素材を写し、始めから光れる形にしておく（光った瞬間に、描き方の用意で止まらない）。
func setup(anim: AnimDriver) -> void:
	for node: Node in anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for surface: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
			if base == null or not materials.has(StringName(base.resource_name)):
				continue
			var own := make_look(base)
			mesh.set_surface_override_material(surface, own)
			_owned.append(own)
			_plain.append(base.albedo_color)
	if _owned.is_empty():
		push_error("BossGlow: 光らせる素材が無い: %s" % [materials])


## 光る面の材質。描き方は、初めて区域に立つ暗転の間に用意してある（look_warm.gd）。
static func make_look(base: BaseMaterial3D) -> BaseMaterial3D:
	var own := base.duplicate() as BaseMaterial3D
	own.emission_enabled = true
	own.emission = HOT
	own.emission_energy_multiplier = 0.0
	return own


func set_lit(lit: bool) -> void:
	if lit != _lit:
		_lit = lit
		set_process(true)


## すぐに消す。休息・復帰の時。
func reset() -> void:
	_lit = false
	_level = 0.0
	_show()
	set_process(false)


func get_level() -> float:
	return _level


func _process(delta: float) -> void:
	_level = move_toward(_level, 1.0 if _lit else 0.0, delta / (RISE if _lit else FALL))
	_show()
	if _level == (1.0 if _lit else 0.0):
		set_process(false)


func _show() -> void:
	for index: int in _owned.size():
		_owned[index].emission_energy_multiplier = energy * _level
		_owned[index].albedo_color = _plain[index].lerp(Color(_plain[index] * DARKEN, _plain[index].a), _level)
