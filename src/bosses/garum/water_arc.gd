class_name WaterArc
extends Node3D
## 掬い波: 水面をまっすぐ走る、三日月形の低い波（combat.md 14 章）。幅は変わらないので、横へ動けば必ず避けられる。
## 係船柱・舟・岩（レイヤー 1）に当たった筋はそこで崩れ、柱の真後ろに居る相手には当たらない。
## 無敵の間に触れた相手には、もう当たらない（RingWave と同じ）。

const SHADER := "res://src/bosses/garum/water_arc.gdshader"
const SPRAY := "res://src/bosses/garum/arc_spray.tscn"
const LANES := 6  ## 壁を調べる筋の数。シェーダーの lanes と同じ
const COLUMNS := 36
const ROWS := 7
const HEIGHT := 1.15  ## 水面から波頭まで m
const DEPTH := 0.8  ## 当たる前後の幅 m
const TAIL := 1.5  ## 波頭の後ろへ引く水の長さ m
const BEND := 0.55  ## 両端が、真ん中より遅れる長さ m
const REACH := 0.32  ## 相手の体の太さ。筋との重なりを調べる m
const RISE := 0.14  ## 立ち上がるまで 秒
const FALL := 0.3  ## 崩れて消えるまで 秒

var _hit: HitData
var _way: Vector3
var _side: Vector3
var _from: Vector3
var _width: float = 0.0
var _speed: float = 0.0
var _range: float = 0.0
var _gone: float = 0.0  ## 進んだ距離 m
var _age: float = 0.0
var _ending: float = 0.0
var _over: bool = false
var _open := PackedFloat32Array()  ## 筋ごとの残り。1 = 進んでいる、0 = 崩れた
var _stopped: Array[bool] = []
var _struck: Array[Hurtbox] = []
var _material := ShaderMaterial.new()
var _spray: GPUParticles3D


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	process_physics_priority = 100  # 体の動きが決まった後に調べる（Hitbox と同じ）
	set_physics_process(false)
	set_process(false)


## from は水面の上の始まり。木に足してから呼ぶ。
func start(hit: HitData, from: Vector3, way: Vector3, distance: float, speed: float, width: float) -> void:
	_hit = hit
	_hit.stops_attacker = false  # 離れた所で当たる。振り終えているガルムは止めない
	_way = way
	_side = way.cross(Vector3.UP)
	_from = from
	_range = distance
	_speed = speed
	_width = width
	_open.resize(LANES)
	_open.fill(1.0)
	_stopped.resize(LANES)
	_stopped.fill(false)
	global_transform = Transform3D(Basis.looking_at(way), from)
	_make_look()
	set_physics_process(true)
	set_process(true)


func _physics_process(delta: float) -> void:
	_age += delta
	if _hit == null or not is_instance_valid(_hit.attacker) or not (_hit.attacker as ActorBase).is_alive():
		_over = true
	if _over:
		_ending += delta
		_spray.emitting = false
		if _ending >= maxf(FALL, _spray.lifetime):
			queue_free()
		return
	var before := _gone
	_gone = minf(_gone + _speed * delta, _range)
	for lane: int in LANES:
		if _stopped[lane]:
			_open[lane] = maxf(_open[lane] - delta / RISE, 0.0)
		else:
			_stopped[lane] = _meets_wall(lane, before)
	_strike(before)
	global_position = _from + _way * _gone
	if _gone >= _range or not _stopped.has(false):
		_over = true


func _meets_wall(lane: int, before: float) -> bool:
	var at := _from + _side * _get_offset(lane) + Vector3.UP * 0.45
	return not _cast(at + _way * maxf(before - 0.3, 0.0), at + _way * (_gone + 0.1)).is_empty()


func _strike(before: float) -> void:
	var query := PhysicsShapeQueryParameters3D.new()
	var box := BoxShape3D.new()
	var back := maxf(before - DEPTH * 0.5, 0.0)
	box.size = Vector3(_width, HEIGHT, _gone + DEPTH * 0.5 - back)
	query.shape = box
	query.transform = Transform3D(global_basis,
			_from + _way * (back + box.size.z * 0.5) + Vector3.UP * HEIGHT * 0.5)
	query.collision_mask = Hitbox.PLAYER_HURT_MASK
	query.collide_with_areas = true
	query.collide_with_bodies = false
	for entry: Dictionary in get_world_3d().direct_space_state.intersect_shape(query):
		var target := entry["collider"] as Hurtbox
		if target != null and not _struck.has(target) and _covers(target):
			_touch(target)


## 相手の幅に、まだ進んでいる筋があり、出た所から相手までが塞がれていないか。
func _covers(target: Hurtbox) -> bool:
	var body := target.receiver as ActorBase
	if body == null:
		return false
	var offset := (body.global_position - _from).dot(_side)
	var half := _width / LANES * 0.5 + REACH
	var open := false
	for lane: int in LANES:
		open = open or not _stopped[lane] and absf(_get_offset(lane) - offset) < half
	var from := _from + _side * clampf(offset, -_width * 0.5, _width * 0.5) + Vector3.UP * 0.6
	var aim := body.global_position + Vector3.UP * 0.6
	return open and not Hitbox.is_blocked(get_world_3d().direct_space_state, from, aim, target)


func _touch(target: Hurtbox) -> void:
	var body := target.receiver as ActorBase
	var hit := _hit.copy()
	hit.direction = _way
	hit.position = body.global_position - _way * 0.3 + Vector3.UP * 0.8
	_struck.append(target)
	target.take_hit(hit)


func _get_offset(lane: int) -> float:
	return ((lane + 0.5) / LANES - 0.5) * _width


func _cast(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, Hitbox.WALL_MASK))


# --- 見た目 ---

## 板は 1 枚。高さと丸みはシェーダーが付ける。UV.x = 幅、UV.y = 前の足もと 0 → 後ろの端 1。
func _make_look() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for row: int in ROWS + 1:
		for column: int in COLUMNS + 1:
			tool.set_uv(Vector2(float(column) / COLUMNS, float(row) / ROWS))
			tool.set_normal(Vector3.UP)
			tool.add_vertex(Vector3((float(column) / COLUMNS - 0.5) * _width, 0.0, 0.0))
	for row: int in ROWS:
		for column: int in COLUMNS:
			var corner := row * (COLUMNS + 1) + column
			for index: int in [corner, corner + 1, corner + COLUMNS + 1, corner + 1, corner + COLUMNS + 2, corner + COLUMNS + 1]:
				tool.add_index(index)
	var shown := MeshInstance3D.new()
	shown.mesh = tool.commit()
	_material.shader = load(SHADER)
	_material.set_shader_parameter(&"height", HEIGHT)
	_material.set_shader_parameter(&"tail", TAIL)
	_material.set_shader_parameter(&"bend", BEND)
	_material.set_shader_parameter(&"width", _width)
	shown.material_override = _material
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shown.custom_aabb = AABB(Vector3(-_width, -0.5, -1.0), Vector3(_width * 2.0, HEIGHT + 1.0, TAIL + 2.0))
	add_child(shown)
	_spray = (load(SPRAY) as PackedScene).instantiate() as GPUParticles3D
	add_child(_spray)
	_spray.position = Vector3(0.0, HEIGHT * 0.7, 0.2)
	_spray.emitting = true
	_process(0.0)


func _process(_delta: float) -> void:
	var ahead := _speed / Engine.physics_ticks_per_second * Engine.get_physics_interpolation_fraction()
	(get_child(0) as Node3D).position.z = 0.0 if _over else -ahead
	_material.set_shader_parameter(&"lanes", _open)
	_material.set_shader_parameter(&"life",
			smoothstep(0.0, RISE, _age) * (1.0 - smoothstep(0.0, FALL, _ending)))
