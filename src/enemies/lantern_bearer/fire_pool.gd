class_name FirePool
extends Node3D
## 灯持ちが足もとに撒く火だまり（combat.md 13 章）。床に沿って燃え広がり、壁と縁で止まる。見えている炎と、当たる所は同じ。
## 立っている主人公に、決まった間隔でダメージを与える。盾でも回避でも防げない。敵には効かない。
## 水の上では、湯気を上げてすぐ消える。響き（響撃）に触れても消える。同時に LIMIT 個まで。

const GROUP := &"fire_pool"
const LIMIT := 3
const FLAME := "res://assets/fx/flame.gdshader"
const GROUND := "res://assets/fx/fire_floor.gdshader"
const SPOKES := 20  ## 床を調べる向きの数
const STEPS := 5  ## 1 つの向きで調べる点の数
const CLIMB := 0.4  ## 隣の点との高さの差が、これより大きければ、そこで止まる m
const PROBE := 1.0
const FLAMES := 46
const SPREAD_TIME := 0.4  ## 燃え広がる秒
const FADE_TIME := 0.45
const SCORCH_TIME := 1.6  ## 消えた後、焦げが残る秒
const FOOT := 0.12  ## 足の太さ。炎の端から、これだけ外でも焼ける m
const TALL := 0.7  ## 足もとが床からこれより高ければ焼けない m
const LIFT := 0.03
const LIGHT := 1.7
const LIGHT_RANGE := 6.5
const LIGHT_HEIGHT := 0.8
const EAR := 1 << 5  ## 物理レイヤー 6（enemy_hurt）。主人公の攻撃だけが調べる
const SOUND := &"fire_pool"

static var _burnt: Dictionary[int, int] = {}  ## 焼けた体 → 最後に焼けた物理の刻み。重なった 2 つに同時に焼かれない

var _hit: HitData
var _radius: float = 0.0
var _seconds: float = 0.0
var _gap: int = 0  ## 焼ける間隔 刻み
var _age: float = 0.0
var _out: float = -1.0  ## 消え始めてからの秒。負なら燃えている
var _reach := PackedFloat32Array()  ## 向きごとの、燃える所の端 m
var _heights: Array[PackedFloat32Array] = []  ## 向きごと・点ごとの床の高さ（中心から）
var _looks: Array[MeshInstance3D] = []
var _light: FireLight
var _query := PhysicsShapeQueryParameters3D.new()


## parent（区域）の、床の点 at に火だまりを作る。水の上なら湯気だけで、null を返す。
static func pour(parent: Node3D, hit: HitData, at: Vector3, radius: float, seconds: float, interval: float) -> FirePool:
	if is_wet(parent.get_world_3d().direct_space_state, at):
		Fx.spawn(&"douse", at + Vector3.UP * 0.3)
		return null
	var burning := parent.get_tree().get_nodes_in_group(GROUP).filter(func(node: Node) -> bool:
		return (node as FirePool)._out < 0.0)
	if burning.size() >= LIMIT:
		(burning[0] as FirePool).put_out()
	var pool := FirePool.new()
	parent.add_child(pool)
	pool.global_position = at
	pool._start(hit, radius, seconds, interval)
	return pool


## 平らな床の見た目だけ。Fx が、暗転の間に 1 度描いておくために使う。
static func make_sample() -> Node3D:
	var pool := FirePool.new()
	pool._radius = 1.0
	pool._reach.resize(SPOKES)
	pool._reach.fill(1.0)
	var flat := PackedFloat32Array()
	flat.resize(STEPS + 1)
	for spoke: int in SPOKES:
		pool._heights.append(flat)
	var sample := Node3D.new()
	for look: MeshInstance3D in [pool._make_ground(), pool._make_flames(0)]:
		look.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sample.add_child(look)
	pool.free()
	return sample


## at の下の床が、水をかぶっているか。
static func is_wet(space: PhysicsDirectSpaceState3D, at: Vector3) -> bool:
	var ground := space.intersect_ray(PhysicsRayQueryParameters3D.create(
			at + Vector3.UP * 0.5, at + Vector3.DOWN * PROBE, Projectile.WALL_OR_LOW))
	if ground.is_empty():
		return false
	var bed: float = (ground["position"] as Vector3).y
	return WaterFeet.get_water_height(ground["collider"] as Object, bed) > bed


## 響きが触れたことを、owner の receive_hit へ伝える当たりを付ける。
static func add_ear(owner_node: Node3D, radius: float, height: float = 0.0) -> void:
	var ear := Hurtbox.new()
	ear.receiver = owner_node
	ear.collision_layer = EAR
	var shape := CollisionShape3D.new()
	if height > 0.0:
		var disc := CylinderShape3D.new()
		disc.radius = radius
		disc.height = height
		shape.shape = disc
		ear.position.y = height * 0.5
	else:
		var ball := SphereShape3D.new()
		ball.radius = radius
		shape.shape = ball
	ear.add_child(shape)
	owner_node.add_child(ear)


func is_burning() -> bool:
	return _out < 0.0


## 今の燃え広がり 0〜1。
func get_spread() -> float:
	return smoothstep(0.0, 1.0, _age / SPREAD_TIME)


## point が、今燃えている所の中か。
func covers(point: Vector3) -> bool:
	var gap := point - global_position
	var flat := Vector2(gap.x, gap.z)
	var at := fposmod(flat.angle(), TAU) / TAU * SPOKES
	var spoke := int(at) % SPOKES
	var next := (spoke + 1) % SPOKES
	var share := at - floorf(at)
	var edge := lerpf(_reach[spoke], _reach[next], share)
	var step := clampf(flat.length() / _radius * STEPS, 0.0, STEPS)
	var ground := lerpf(_get_height(spoke, step), _get_height(next, step), share)
	return flat.length() <= edge * get_spread() + FOOT and absf(gap.y - ground) <= TALL


func put_out() -> void:
	if _out < 0.0:
		_out = 0.0
		AudioManager.stop_loop(SOUND, self)


## Hurtbox が呼ぶ。消えるのは響きだけ。
func receive_hit(hit: HitData) -> HitResult:
	if hit.damage_type == Defs.DamageType.RESONANCE and _out < 0.0:
		put_out()
		Fx.spawn_sized(&"douse", global_position + Vector3.UP * 0.2, Vector3.UP, 1.5)
	return null


func reset() -> void:
	queue_free()


func _start(hit: HitData, radius: float, seconds: float, interval: float) -> void:
	add_to_group(GROUP)
	add_to_group(LevelRoot.RESETTABLE)
	process_physics_priority = 100
	_hit = hit
	_hit.stops_attacker = false
	_radius = radius
	_seconds = seconds
	_gap = roundi(interval * Engine.physics_ticks_per_second)
	_survey()
	_looks = [_make_ground(), _make_flames(hash(global_position))]
	for look: MeshInstance3D in _looks:
		look.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		look.custom_aabb = AABB(Vector3(-radius, -1.5, -radius), Vector3(radius * 2.0, 4.0, radius * 2.0))
		add_child(look)
	_light = FireLight.new()
	_light.omni_range = LIGHT_RANGE
	_light.position.y = LIGHT_HEIGHT
	add_child(_light)
	add_ear(self, radius * 0.8, 0.8)
	var disc := CylinderShape3D.new()
	disc.radius = radius + 0.4
	disc.height = 3.0
	_query.shape = disc
	_query.transform.origin = global_position + Vector3.UP
	_query.collision_mask = Hitbox.PLAYER_HURT_MASK
	_query.collide_with_areas = true
	_query.collide_with_bodies = false
	AudioManager.start_loop(SOUND, self)
	_show()


func _physics_process(delta: float) -> void:
	_age += delta
	if _out >= 0.0:
		_out += delta
		if _out >= FADE_TIME + SCORCH_TIME:
			queue_free()
	elif _age >= _seconds:
		put_out()
	else:
		_burn()


func _process(_delta: float) -> void:
	_show()


func _burn() -> void:
	var now := Engine.get_physics_frames()
	for entry: Dictionary in get_world_3d().direct_space_state.intersect_shape(_query):
		var target := entry["collider"] as Hurtbox
		var body := target.receiver as ActorBase if target != null else null
		if body == null or not covers(body.global_position):
			continue
		var id := body.get_instance_id()
		if now - _burnt.get(id, -_gap) < _gap:
			continue
		_burnt[id] = now
		var hit := _hit.copy()
		hit.position = body.global_position + Vector3.UP * 0.35
		var away := body.global_position - global_position
		away.y = 0.0
		hit.direction = away.normalized() if away.length_squared() > 0.01 else -body.get_facing()
		target.take_hit(hit)


# --- 形 ---

## 中心から外へ、向きごとに床をたどる。壁か、高さの差のある所で止まる。
func _survey() -> void:
	var space := get_world_3d().direct_space_state
	_reach.resize(SPOKES)
	for spoke: int in SPOKES:
		var way := _get_way(spoke)
		var heights := PackedFloat32Array([0.0])
		var edge := _radius
		var chest := global_position + Vector3.UP * 0.5
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(chest, chest + way * _radius, Projectile.WALL_OR_LOW))
		if not wall.is_empty() and (wall["normal"] as Vector3).y < Projectile.FLAT:
			edge = chest.distance_to(wall["position"])
		for step: int in range(1, STEPS + 1):
			var at := global_position + way * _radius * step / STEPS + Vector3.UP * (heights[-1] + PROBE * 0.6)
			var ground := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + Vector3.DOWN * PROBE * 1.6, Projectile.WALL_OR_LOW))
			var height: float = (ground["position"] as Vector3).y - global_position.y if not ground.is_empty() else INF
			if absf(height - heights[-1]) > CLIMB:
				edge = minf(edge, _radius * (step - 0.5) / STEPS)
				height = heights[-1]
			heights.append(height)
		_reach[spoke] = edge
		_heights.append(heights)


func _get_way(spoke: int) -> Vector3:
	var angle := TAU * spoke / SPOKES
	return Vector3(cos(angle), 0.0, sin(angle))


func _get_height(spoke: int, step: float) -> float:
	var low := mini(int(step), STEPS - 1)
	return lerpf(_heights[spoke][low], _heights[spoke][low + 1], step - low)


## COLOR.r は、円の端までの割合。壁や縁で短くなった向きは、その端で 1 になる。
func _make_ground() -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for spoke: int in SPOKES:
		for step: int in STEPS + 1:
			var far := _reach[spoke] * step / STEPS
			var at := _get_way(spoke) * far
			tool.set_color(Color(float(step) / STEPS, 0.0, 0.0))
			tool.set_uv(Vector2(at.x, at.z) / _radius)
			tool.set_normal(Vector3.UP)
			tool.add_vertex(at + Vector3.UP * (_get_height(spoke, far / _radius * STEPS) + LIFT))
	for spoke: int in SPOKES:
		var next := (spoke + 1) % SPOKES
		for step: int in STEPS:
			var a := spoke * (STEPS + 1) + step
			var b := next * (STEPS + 1) + step
			for index: int in [a, a + 1, b, b, a + 1, b + 1]:
				tool.add_index(index)
	return _make_look(tool.commit(), GROUND)


## 炎の板を、ひまわりの種の並びで散らす。端の炎は低い。
func _make_flames(seed_number: int) -> MeshInstance3D:
	var random := RandomNumberGenerator.new()
	random.seed = seed_number
	var turn := random.randf() * TAU
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for index: int in FLAMES:
		var share := sqrt((index + 0.5) / FLAMES)
		var angle := fposmod(index * 2.39996 + turn, TAU)
		var spoke := roundi(angle / TAU * SPOKES) % SPOKES
		var far := _reach[spoke] * share * 0.95
		var at := Vector3(cos(angle), 0.0, sin(angle)) * far
		at.y = _get_height(spoke, far / _radius * STEPS)
		var tall := random.randf_range(0.65, 1.3) * lerpf(1.1, 0.8, share)
		var size := Vector2(tall * random.randf_range(0.5, 0.68), tall)
		var kind := Color(share, random.randf(), 0.0)
		for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			tool.set_color(kind)
			tool.set_uv(corner)
			tool.set_uv2(size)
			tool.add_vertex(at)
	return _make_look(tool.commit(), FLAME)


func _make_look(mesh: Mesh, shader: String) -> MeshInstance3D:
	var look := MeshInstance3D.new()
	look.mesh = mesh
	var material := ShaderMaterial.new()
	material.shader = load(shader)
	look.material_override = material
	return look


func _show() -> void:
	var life := 1.0 if _out < 0.0 else clampf(1.0 - _out / FADE_TIME, 0.0, 1.0)
	var scorch := 0.0 if _out < 0.0 else clampf(1.0 - (_out - FADE_TIME) / SCORCH_TIME, 0.0, 1.0)
	for look: MeshInstance3D in _looks:
		look.set_instance_shader_parameter(&"spread", get_spread())
		look.set_instance_shader_parameter(&"life", life)
	_looks[0].set_instance_shader_parameter(&"scorch", scorch)
	_light.strength = LIGHT * get_spread() * life * (0.92 + 0.08 * sin(_age * 17.0) * sin(_age * 7.3))
