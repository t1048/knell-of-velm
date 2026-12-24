class_name FireShell
extends Projectile
## 灯持ちの投げる火の玉。壁・柱・床・盾・体に当たると砕ける。響き（響撃）に触れると消え、剣では消えない（combat.md 13 章）。

const MODEL := "res://assets/characters/lantern_bearer/fire_shell.glb"
const FLAME := "res://assets/fx/fire_ball.gdshader"
const EMBER_PART := "shell_ember"  ## 燃える布の素材の名前
const EMBER := Color("#FFB070")
const SPIN := Vector3(9.0, 2.0, 5.0)  ## 転がる速さ rad/s
const LIGHT := 1.5
const LIGHT_RANGE := 5.0
const REACH := 0.35  ## 響きに触れる太さ m
const FLY := &"fire_fly"
const HIT := &"fire_hit"

var _model: Node3D
var _flame: MeshInstance3D
var _light: FireLight


func _init() -> void:
	super()
	linger = 0.18


func _ready() -> void:
	add_to_group(LevelRoot.RESETTABLE)
	var look := make_look()
	_model = look.get_child(0) as Node3D
	_flame = look.get_child(1) as MeshInstance3D
	for part: Node in look.get_children():
		look.remove_child(part)
		add_child(part)
	look.free()
	_light = FireLight.new()
	_light.omni_range = LIGHT_RANGE
	_light.strength = LIGHT
	add_child(_light)
	FirePool.add_ear(self, REACH)
	AudioManager.start_loop(FLY, self)


## 見た目だけ。子は、玉・炎・暈の順。Fx も、暗転の間に 1 度描いておくために使う。
static func make_look() -> Node3D:
	var look := Node3D.new()
	var model := (load(MODEL) as PackedScene).instantiate() as Node3D
	look.add_child(model)
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		_heat(node as MeshInstance3D)
	var flame := MeshInstance3D.new()
	flame.mesh = QuadMesh.new()
	var fire := ShaderMaterial.new()
	fire.shader = load(FLAME)
	flame.material_override = fire
	flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flame.custom_aabb = AABB(Vector3.ONE * -2.5, Vector3.ONE * 5.0)
	look.add_child(flame)
	var halo := BearerLamp.make_halo(1.5, 0.42)
	Fx.keep_look("halo", halo.material_override as BaseMaterial3D)
	look.add_child(halo)
	return look


func _process(delta: float) -> void:
	if _broken:
		var left := clampf(1.0 - _age / linger, 0.0, 1.0)
		_light.strength = LIGHT * left
		return
	_model.rotation += SPIN * delta
	_flame.set_instance_shader_parameter(&"flight", _velocity)


## Hurtbox が呼ぶ。消えるのは響きだけ。
func receive_hit(hit: HitData) -> HitResult:
	if hit.damage_type == Defs.DamageType.RESONANCE and not _broken:
		_broken = true
		_age = 0.0
		_go_dark()
		Fx.spawn_sized(&"douse", global_position, Vector3.UP, 0.7)
	return null


## 休息・復帰で区域が戻るとき。
func reset() -> void:
	queue_free()


func _on_break(at: Vector3, normal: Vector3, wet: bool) -> void:
	_go_dark()
	if wet:
		Fx.spawn(&"splash", at, Vector3.UP)
		Fx.spawn_sized(&"douse", at, Vector3.UP, 0.8)
	else:
		Fx.spawn(&"ember", at + normal * 0.12, normal + Vector3.UP * 0.5)
	AudioManager.play_sfx_at(HIT, at)


func _go_dark() -> void:
	AudioManager.stop_loop(FLY, self)
	for child: Node in get_children():
		if child is MeshInstance3D or child == _model:
			(child as Node3D).hide()


static func _heat(mesh: MeshInstance3D) -> void:
	for surface: int in mesh.mesh.get_surface_count():
		var base := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
		if base != null and base.resource_name == EMBER_PART:
			var own := base.duplicate() as BaseMaterial3D
			BearerLamp.ignite(own, base, EMBER, 1.6)
			mesh.set_surface_override_material(surface, own)
			Fx.keep_look("shell", own)
