class_name SaltSpikes
extends Node3D
## 走る塩柱（combat.md 14 章のイゼル）: 扇に開く、まっすぐな列。先頭が床を走り、通った所から塩が突き出る。
## 当たるのは先頭だけ（突き出た後の塩には当たらない）。1 回の技で 1 度しか当たらず、無敵で抜けた相手にも、もう当たらない。
## 柱・壁（レイヤー 1）に着いた列は、そこで止まる。使い方: 木に足してから start。終わると自分で消える。

const HEIGHT := 1.5  ## 当たる高さ m
const DEPTH := 0.5  ## 先頭の前後の幅 m
const CHEST := 0.6  ## 壁を調べる、床からの高さ m
const STAND := 0.4  ## 突き出た塩が立っている 秒
const SINK := 0.25  ## 引っ込むまで 秒
const RISE := 0.07
const GAP := 0.6  ## 塩と塩の間 m
const TARGETS := 8

var _hit: HitData
var _length: float = 0.0
var _speed: float = 0.0
var _width: float = 0.0
var _gone: float = 0.0  ## 先頭が進んだ距離 m
var _age: float = 0.0
var _ways: Array[Vector3] = []
var _stops := PackedFloat32Array()  ## 列ごとの、壁に着いた距離 m
var _struck: Array[Hurtbox] = []
var _look: MultiMesh
var _spots: Array[Vector3] = []  ## 塩 1 本ごと。x = 列、y = 始まりからの距離 m、z = 大きさ


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	process_physics_priority = 100  # 体の動きが決まった後に調べる（Hitbox と同じ）
	set_physics_process(false)
	set_process(false)


## from は列の始まりの床。angle は、隣の列との間の角度（度）。
func start(hit: HitData, from: Vector3, way: Vector3, length: float, speed: float, width: float, rows: int, angle: float) -> void:
	_hit = hit
	_hit.stops_attacker = false  # 離れた所で当たる。刃を抜いているイゼルは止めない
	_length = length
	_speed = speed
	_width = width
	global_position = from
	for row: int in rows:
		_ways.append(way.rotated(Vector3.UP, deg_to_rad(angle * (row - (rows - 1) * 0.5))))
		_stops.append(_find_stop(_ways[row]))
	_make_look()
	set_physics_process(true)
	set_process(true)


## 列が壁に着くまでの距離 m。技の間に柱は動かないので、始めに 1 回だけ調べる。
func _find_stop(way: Vector3) -> float:
	var at := global_position + Vector3.UP * CHEST
	var wall := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(at, at + way * _length, Hitbox.WALL_MASK))
	return at.distance_to(wall["position"]) if not wall.is_empty() else _length


func _physics_process(delta: float) -> void:
	_age += delta
	var before := _gone
	_gone = minf(_gone + _speed * delta, _length)
	if _hit != null and before < _length:
		for row: int in _ways.size():
			_strike(row, before)
	if _age > _length / _speed + RISE + STAND + SINK:
		queue_free()


func _strike(row: int, before: float) -> void:
	var near := maxf(before - DEPTH, 0.0)
	var far := minf(_gone, _stops[row])
	if far <= near:
		return
	var box := BoxShape3D.new()
	box.size = Vector3(_width, HEIGHT, far - near)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = box
	query.transform = Transform3D(Basis.looking_at(_ways[row]),
			global_position + _ways[row] * (near + far) * 0.5 + Vector3.UP * HEIGHT * 0.5)
	query.collision_mask = Hitbox.get_target_mask(_hit.attacker if is_instance_valid(_hit.attacker) else null)
	query.collide_with_areas = true
	query.collide_with_bodies = false
	for entry: Dictionary in get_world_3d().direct_space_state.intersect_shape(query, TARGETS):
		var target := entry["collider"] as Hurtbox
		if target == null or _struck.has(target) or not target.receiver is ActorBase:
			continue
		_struck.append(target)
		var hit := _hit.copy()
		hit.direction = _ways[row]
		hit.position = (target.receiver as ActorBase).global_position - _ways[row] * 0.3 + Vector3.UP * 0.7
		target.take_hit(hit)


# --- 見た目 ---

## STUB: BOS-3b … 白い円錐の並びだけ。当たる幅と、先頭の時刻は合っている。
func _make_look() -> void:
	for row: int in _ways.size():
		var at := GAP * 0.5
		while at < _stops[row]:
			_spots.append(Vector3(row, at, randf_range(0.75, 1.15)))
			at += GAP
	var cone := CylinderMesh.new()
	cone.top_radius = 0.0
	cone.bottom_radius = _width * 0.4
	cone.height = 1.0
	cone.radial_segments = 5
	cone.rings = 1
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#C9D1CE")
	material.roughness = 0.6
	cone.material = material
	_look = MultiMesh.new()
	_look.transform_format = MultiMesh.TRANSFORM_3D
	_look.mesh = cone
	_look.instance_count = _spots.size()
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = _look
	shown.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	shown.custom_aabb = AABB(Vector3(-_length, -0.5, -_length), Vector3(_length * 2.0, 3.0, _length * 2.0))
	add_child(shown)
	_process(0.0)


func _process(_delta: float) -> void:
	for index: int in _spots.size():
		var spot := _spots[index]
		var time := _age - spot.y / _speed
		var up := clampf(time / RISE, 0.0, 1.0) * (1.0 - clampf((time - RISE - STAND) / SINK, 0.0, 1.0))
		var tall := maxf(HEIGHT * spot.z * up, 0.001)
		var turn := Basis(Vector3.UP, spot.z * 40.0) * Basis(Vector3.RIGHT, (spot.z - 0.95) * 1.2)
		_look.set_instance_transform(index, Transform3D(turn.scaled_local(Vector3(maxf(up, 0.001), tall, maxf(up, 0.001))),
				_ways[int(spot.x)] * spot.y + Vector3.UP * (tall * 0.5 - 0.02)))
