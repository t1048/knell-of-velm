class_name BearerLamp
extends Node
## 灯持ちの提灯の灯: 革・炎・暈の光と、光源 1 つ。強さは技とクリップの events の lamp（"強さ,かける秒"）で移り、いつも小さく揺らぐ。
## ふだん 1.0、投げる前 2.4、消えると 0。灯の点は霧に沈まないので、遠くからも見える（characters-notes.md 15 章）。

const SKIN := Color("#FF6420")  ## 革を透けた火。灯鐘より赤い
const HEAT: Dictionary[String, Array] = {  ## 素材の名前 → [色, 強さ]
	"lantern_skin": [SKIN, 1.9],
	"lantern_flame": [Color("#FFB070"), 3.0],
	"shell_ember": [Color("#FFB070"), 1.6],
}
const BONE := &"Lamp_1"
const FLAME_AT := Vector3(0.0, 0.34, 0.0)  ## 骨から見た、炎の真ん中
const ENERGY := 1.6
const RANGE := 9.0
const HALO := 0.38
const FLICKER := 0.15  ## 揺らぎの幅。強さに対する割合
const FLICKER_TIME := Vector2(0.1, 0.3)
const WARM_FRAMES := 3
const DARK := 0.02  ## これより弱ければ消えている
const LIT_COLOR := Color(0.35, 0.35, 0.35)  ## 光る間は、元の色を沈めて火の色を出す
const DEAD_COLOR := Color(0.30, 0.32, 0.33)

var _level: float = 1.0
var _from: float = 1.0
var _to: float = 1.0
var _time: float = 0.0
var _seconds: float = 0.0
var _waver: float = 0.0
var _waver_to: float = 0.0
var _waver_wait: float = 0.0
var _parts: Array[BaseMaterial3D] = []
var _powers := PackedFloat32Array()
var _halo: StandardMaterial3D
var _light: FireLight
var _warming: bool = false  ## 消えたときの描き方を用意している


func setup(anim: AnimDriver) -> void:
	for node: Node in anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		mesh.layers = FireLight.HOLDER_LAYER
		for surface: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
			if base == null or not HEAT.has(base.resource_name):
				continue
			var own := base.duplicate() as BaseMaterial3D
			ignite(own, base, HEAT[base.resource_name][0], HEAT[base.resource_name][1])
			mesh.set_surface_override_material(surface, own)
			_parts.append(own)
			_powers.append(HEAT[base.resource_name][1])
	var holder := BoneAttachment3D.new()
	holder.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	anim.get_skeleton().add_child(holder)
	holder.bone_name = BONE
	_light = FireLight.new()
	_light.casts = true
	_light.omni_range = RANGE
	_light.position = FLAME_AT
	holder.add_child(_light)
	var halo := make_halo(1.6, HALO)
	_halo = halo.material_override
	halo.position = FLAME_AT
	holder.add_child(halo)
	_warm_up()


## 灯が消えると、体の光る面は霧に沈む描き方へ替わる。倒れた瞬間に用意して止まらないよう、置いてすぐの数フレームだけ使っておき、
## 使う体がいなくなっても捨てられないように、Fx に 1 つ持たせる。置くのは暗転か密室の中なので、見えない。
func _warm_up() -> void:
	_warming = true
	_show()
	for part: BaseMaterial3D in _parts:
		Fx.keep_look("lamp " + part.resource_name, part)
	for frame: int in WARM_FRAMES:
		await get_tree().process_frame
		if not is_inside_tree():
			return
	_warming = false
	_show()


## 体の光る面を、火の色で光らせる。
static func ignite(own: BaseMaterial3D, base: BaseMaterial3D, color: Color, power: float) -> void:
	own.emission_enabled = true
	own.emission_texture = base.albedo_texture  # しみと骨の影が、光にも出る
	own.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	own.emission = color
	own.emission_energy_multiplier = power
	own.albedo_color = LIT_COLOR
	own.disable_fog = true  # 灯の点だけは霧に沈めない。体は霧に溶け、灯が先に見える


## 灯のまわりの暈。いつもカメラを向く 1 枚の板。
static func make_halo(size: float, strength: float) -> MeshInstance3D:
	var fade := Gradient.new()
	fade.set_color(0, Color.WHITE)
	fade.set_color(1, Color(0, 0, 0, 1))
	fade.add_point(0.35, Color(0.30, 0.30, 0.30))
	var image := GradientTexture2D.new()
	image.gradient = fade
	image.fill = GradientTexture2D.FILL_RADIAL
	image.fill_from = Vector2(0.5, 0.5)
	image.fill_to = Vector2(1.0, 0.5)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	look.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	look.disable_fog = true
	look.albedo_texture = image
	look.albedo_color = Color(SKIN, strength)
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	var halo := MeshInstance3D.new()
	halo.mesh = quad
	halo.material_override = look
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return halo


## events の lamp の値。"強さ,かける秒"
func follow(value: String) -> void:
	var pair := value.split_floats(",")
	if pair.size() == 2:
		fade_to(pair[0], pair[1])
	else:
		push_error("BearerLamp: lamp の値が「強さ,秒」でない: " + value)


func fade_to(level: float, seconds: float) -> void:
	_from = _level
	_to = level
	_time = 0.0
	_seconds = maxf(seconds, 0.001)


func reset() -> void:
	_level = 1.0
	fade_to(1.0, 0.0)
	_show()


## 揺らぎを除いた、今の強さ。
func get_level() -> float:
	return _level


func _process(delta: float) -> void:
	_time += delta
	_level = lerpf(_from, _to, clampf(_time / _seconds, 0.0, 1.0))
	_waver_wait -= delta
	if _waver_wait <= 0.0:
		_waver_wait = randf_range(FLICKER_TIME.x, FLICKER_TIME.y)
		_waver_to = randf_range(-FLICKER, FLICKER * 0.5)
	_waver = lerpf(_waver, _waver_to, 1.0 - exp(-delta / 0.05))
	_show()


func _show() -> void:
	if _light == null:
		return
	var shown := _level * (1.0 + _waver)
	for index: int in _parts.size():
		_parts[index].emission_energy_multiplier = _powers[index] * shown
		_parts[index].albedo_color = DEAD_COLOR.lerp(LIT_COLOR, clampf(_level, 0.0, 1.0))
		var clear := _level > DARK and not _warming
		if _parts[index].disable_fog != clear:
			_parts[index].disable_fog = clear
	_halo.albedo_color.a = HALO * shown
	_light.strength = ENERGY * shown if _level > DARK else 0.0
