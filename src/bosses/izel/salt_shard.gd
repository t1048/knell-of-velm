class_name SaltShard
extends Projectile
## 浮く塩片 1 つ（combat.md 14 章のイゼル）。hover で手の上に浮いて並び、launch でまっすぐ飛ぶ。柱・壁・床・盾で砕ける。
## 転がりの無敵で抜けられる。響き（響撃など、共鳴の攻撃）に触れても砕ける。灯持ちの火と同じ決まりで、剣では砕けない。

const HIT_SOUND := &"shard_hit"
const THICKNESS := 0.18  ## 当たる太さ m
const EAR := 0.35  ## 響きに触れる太さ m
const GROW := 0.22  ## 浮き上がって育つ 秒
const TRAIL := 1.5  ## 後ろの筋の長さ m
const CHIPS := 7
const SIZE := 1.4  ## 見た目の大きさ。形は SaltLook の 0.62 m

var _look: MeshInstance3D
var _trail: MeshInstance3D
var _grown: float = 0.0
var _flown: float = 0.0


func _ready() -> void:
	set_physics_process(false)  # _init で切っても、木に入ると自動で戻る。浮いている間は飛ばさない
	radius = THICKNESS
	_look = make_look()
	_look.scale = Vector3.ONE * 0.01
	add_child(_look)
	_trail = SaltLook.make_trail()
	_trail.hide()
	add_child(_trail)
	FirePool.add_ear(self, EAR)


static func make_look() -> MeshInstance3D:
	var shown := MeshInstance3D.new()
	shown.mesh = SaltLook.get_shard()
	var material := SaltLook.make_material(SaltLook.CRYSTAL)
	material.set_shader_parameter(&"shine", 0.5)
	shown.material_override = material
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## 放つ前。at に浮き、先を way へ向ける。side は way と直角の向き。刻みごとに呼ぶ。
func hover(at: Vector3, way: Vector3, side: Vector3) -> void:
	global_transform = Transform3D(Basis.looking_at(way, side), at)


func launch(hit: HitData, from: Vector3, velocity: Vector3, homing_deg_per_sec: float, target: ActorBase) -> void:
	super(hit, from, velocity, homing_deg_per_sec, target)
	global_basis = _face(velocity.normalized())
	_grown = GROW
	_trail.show()
	reset_physics_interpolation()


## 放つ前に止められた。その場で粉になる。
func crumble() -> void:
	if not is_broken():
		shatter(global_position, Vector3.DOWN, false)


func _process(delta: float) -> void:
	_grown = minf(_grown + delta, GROW)
	var size := smoothstep(0.0, GROW, _grown)
	_look.scale = Vector3.ONE * maxf(size * SIZE, 0.01)
	_look.rotation.z += delta * (14.0 if _trail.visible else 2.5)
	if _trail.visible:
		_flown += get_velocity().length() * delta
		_trail.scale = Vector3(1.0, 1.0, clampf(_flown, 0.05, TRAIL))


## Hurtbox が呼ぶ。砕けるのは響きだけ。
func receive_hit(hit: HitData) -> HitResult:
	if hit.damage_type == Defs.DamageType.RESONANCE and not is_broken():
		shatter(global_position, Vector3.UP, false)
	return null


func _on_break(at: Vector3, normal: Vector3, _wet: bool) -> void:
	AudioManager.play_sfx_at(HIT_SOUND, at)
	Fx.spawn_sized(&"salt_burst", at, normal, 0.7)
	var chips := SaltChips.new()
	for index: int in CHIPS:
		chips.add(Vector3.ZERO, normal, 0.0, randf_range(0.4, 0.8), randf_range(0.03, 0.08))
	chips.add_to_group(BossBase.SHOT_GROUP)
	get_parent().add_child(chips)
	chips.global_position = at
	chips.play(Vector2(0.4, 2.4), 1.2, 1.6, maxf(at.y - _find_floor(at), 0.0))


func _find_floor(at: Vector3) -> float:
	var ground := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.1, at + Vector3.DOWN * 5.0, WALL))
	return ground["position"].y if not ground.is_empty() else at.y


static func _face(way: Vector3) -> Basis:
	return Basis.looking_at(way, Vector3.UP if absf(way.y) < 0.95 else Vector3.RIGHT)
