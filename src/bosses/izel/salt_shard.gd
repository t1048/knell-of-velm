class_name SaltShard
extends Projectile
## 浮く塩片 1 つ（combat.md 14 章のイゼル）。まっすぐ飛び、柱・壁・床・盾で砕ける。転がりの無敵で抜けられる。

const HIT_SOUND := &"shard_hit"
const THICKNESS := 0.18  ## 当たる太さ m
const LENGTH := 0.5


func _ready() -> void:
	radius = THICKNESS
	_make_look()


func launch(hit: HitData, from: Vector3, velocity: Vector3, homing_deg_per_sec: float, target: ActorBase) -> void:
	super(hit, from, velocity, homing_deg_per_sec, target)
	var up := Vector3.UP if absf(velocity.normalized().y) < 0.95 else Vector3.RIGHT
	global_basis = Basis.looking_at(velocity.normalized(), up)
	reset_physics_interpolation()


## STUB: BOS-3b … 細い八面体だけ。
func _make_look() -> void:
	var form := SphereMesh.new()
	form.radius = 0.07
	form.height = LENGTH
	form.radial_segments = 5
	form.rings = 1
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#C9D1CE")
	material.emission_enabled = true
	material.emission = Color("#A9BCC2")
	material.emission_energy_multiplier = 0.5
	var shown := MeshInstance3D.new()
	shown.mesh = form
	shown.material_override = material
	shown.rotation.x = PI * 0.5
	add_child(shown)


## STUB: BOS-3b … 共用の塩の粉だけ。
func _on_break(at: Vector3, normal: Vector3, _wet: bool) -> void:
	AudioManager.play_sfx_at(HIT_SOUND, at)
	Fx.spawn_sized(&"salt_burst", at, normal, 0.7)
