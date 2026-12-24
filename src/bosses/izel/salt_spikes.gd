class_name SaltSpikes
extends Node3D
## 走る塩柱（combat.md 14 章のイゼル）: 扇に開く、まっすぐな列。床にひびが走って道筋が決まり、その上を先頭が走って、通った所から塩が突き出る。
## 当たるのは先頭だけ（突き出た後の塩には当たらない）。1 回の技で 1 度しか当たらず、無敵で抜けた相手にも、もう当たらない。
## 柱・壁（レイヤー 1）に、列の幅の一部でも掛かれば、そこで止まって砕ける。柱の陰にいる相手には当たらない。
## 使い方: 木に足してから lay（ひび）、判定の時刻に launch（塩柱）。出す前に止められたら cancel。終わると自分で消える。

const HEIGHT := 1.5  ## 当たる高さ m
const DEPTH := 0.5  ## 先頭の前後の幅 m
const CHEST := 0.6  ## 壁を調べる、床からの高さ m
const FEELER := Vector2(0.2, 0.1)  ## 壁を調べる板の、高さと前後の厚み m。幅は列と同じ
const STAND := 0.4  ## 突き出た塩が立っている 秒
const SINK := 0.25  ## 引っ込むまで 秒
const RISE := 0.07
const GAP := 0.6  ## 塩と塩の間 m
const CRACK_FADE := 0.35
const CHIPS := 3  ## 塩 1 本ごとの、飛び散るかけら
const TARGETS := 8

var _hit: HitData
var _length: float = 0.0
var _speed: float = 0.0
var _width: float = 0.0
var _gone: float = 0.0  ## 先頭が進んだ距離 m
var _age: float = 0.0  ## 塩柱が出てからの秒
var _laid: float = 0.0  ## ひびが走り始めてからの秒
var _lead: float = 0.3  ## ひびが端まで走る秒
var _launched: bool = false
var _life: float = 1.0  ## ひびの濃さ
var _ways: Array[Vector3] = []
var _stops := PackedFloat32Array()  ## 列ごとの、壁に着いた距離 m
var _met: Array[bool] = []  ## 列が壁に着いて砕けた
var _struck: Array[Hurtbox] = []
var _crack: MeshInstance3D
var _salt: ShaderMaterial
var _box := BoxShape3D.new()  ## 先頭の当たり。1 組を使い回す
var _query := PhysicsShapeQueryParameters3D.new()


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	process_physics_priority = 100  # 体の動きが決まった後に調べる（Hitbox と同じ）
	_query.shape = _box
	_query.collide_with_areas = true
	_query.collide_with_bodies = false


## _init で切っても、木に入ると自動で戻るので、ここで切る。
func _ready() -> void:
	set_physics_process(false)
	set_process(false)


## 道筋を決めて、ひびを走らせる。from は列の始まりの床。angle は隣の列との間の角度（度）。lead は、ひびが端まで走る秒。
func lay(from: Vector3, way: Vector3, length: float, width: float, rows: int, angle: float, lead: float) -> void:
	_length = length
	_width = width
	_lead = maxf(lead, 0.05)
	global_position = from
	for row: int in rows:
		_ways.append(way.rotated(Vector3.UP, deg_to_rad(angle * (row - (rows - 1) * 0.5))))
		_stops.append(_find_stop(_ways[row]))
		_met.append(false)
	_crack = SaltLook.make_crack(_ways, _stops, _width * 0.5)
	add_child(_crack)
	set_process(true)


## 塩柱が走り出す。speed は先頭の速さ m/秒。
func launch(hit: HitData, speed: float) -> void:
	_hit = hit
	_hit.stops_attacker = false  # 離れた所で当たる。刃を抜いているイゼルは止めない
	_speed = speed
	_launched = true
	_query.collision_mask = Hitbox.get_target_mask(hit.attacker)
	_raise_salt()
	set_physics_process(true)


## 出す前に止められた。ひびが薄れて消える。走り出した後なら何もしない。
func cancel() -> void:
	if not _launched:
		_life = minf(_life, 0.99)


## 列の幅のどこかが壁に着くまでの距離 m。技の間に柱は動かないので、始めに 1 回だけ調べる。
func _find_stop(way: Vector3) -> float:
	var space := get_world_3d().direct_space_state
	var plate := BoxShape3D.new()
	plate.size = Vector3(_width, FEELER.x, FEELER.y)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = plate
	query.transform = Transform3D(Basis.looking_at(way), global_position + Vector3.UP * CHEST)
	query.collision_mask = Hitbox.WALL_MASK
	if not space.intersect_shape(query, 1).is_empty():
		return 0.0  # 刃を突いた所が、もう柱に掛かっている
	query.motion = way * _length
	return _length * space.cast_motion(query)[0]


func _physics_process(delta: float) -> void:
	_age += delta
	var before := _gone
	_gone = minf(_gone + _speed * delta, _length)
	if _hit != null and before < _length:
		for row: int in _ways.size():
			_strike(row, before)
			if not _met[row] and _stops[row] < _length and _gone >= _stops[row]:
				_met[row] = true
				Fx.spawn_sized(&"salt_burst", global_position + _ways[row] * (_stops[row] - 0.1) + Vector3.UP * 0.7, -_ways[row] + Vector3.UP, 1.4)


func _strike(row: int, before: float) -> void:
	var near := maxf(before - DEPTH, 0.0)
	var far := minf(_gone, _stops[row])
	if far <= near:
		return
	var size := Vector3(_width, HEIGHT, far - near)
	if not _box.size.is_equal_approx(size):
		_box.size = size  # 変わるのは、出始めと止まる所だけ
	_query.transform = Transform3D(Basis.looking_at(_ways[row]),
			global_position + _ways[row] * (near + far) * 0.5 + Vector3.UP * HEIGHT * 0.5)
	var space := get_world_3d().direct_space_state
	for entry: Dictionary in space.intersect_shape(_query, TARGETS):
		var target := entry["collider"] as Hurtbox
		if target == null or _struck.has(target) or not target.receiver is ActorBase:
			continue
		var body := target.receiver as ActorBase
		if Hitbox.is_blocked(space, global_position + Vector3.UP * CHEST, body.get_lock_point(), target):
			continue  # 柱の陰。刃を突いた所から見えない
		_struck.append(target)
		var hit := _hit.copy()
		hit.direction = _ways[row]
		hit.position = body.global_position - _ways[row] * 0.3 + Vector3.UP * 0.7
		target.take_hit(hit)


# --- 見た目 ---

## 塩の株を並べる。突き出る時刻は、先頭がそこを通る時刻。動かすのはシェーダー。
func _raise_salt() -> void:
	var places: Array[Transform3D] = []
	var births := PackedFloat32Array()
	var chips := SaltChips.new()
	for row: int in _ways.size():
		var side := _ways[row].cross(Vector3.UP)
		var at := GAP * 0.5
		while at < _stops[row]:
			var spot := _ways[row] * at + side * randf_range(-0.05, 0.05)
			var turn := Basis(side, deg_to_rad(randf_range(4.0, 16.0))) * Basis(Vector3.UP, randf() * TAU)  # 走る向きへ、少し傾く
			var size := randf_range(0.8, 1.12)
			places.append(Transform3D(turn.scaled_local(Vector3(size, HEIGHT * size, size)), spot))
			births.append(at / _speed)
			for index: int in CHIPS:
				chips.add(spot + side * randf_range(-0.2, 0.2), _ways[row], at / _speed, randf_range(0.45, 0.85), randf_range(0.03, 0.09))
			at += GAP
	var shown := make_salt(places, births)
	_salt = shown.material_override as ShaderMaterial
	shown.custom_aabb = AABB(Vector3(-_length, -0.5, -_length), Vector3(_length * 2.0, 3.0, _length * 2.0))
	add_child(shown)
	add_child(chips)
	chips.play(Vector2(1.6, 4.6), 1.8, 1.4)


## births は、1 本ずつの突き出る秒。
static func make_salt(places: Array[Transform3D], births: PackedFloat32Array) -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = SaltLook.get_spike()
	multi.instance_count = places.size()
	for index: int in places.size():
		multi.set_instance_transform(index, places[index])
		multi.set_instance_custom_data(index, Color(births[index], 0.0, 0.0, 0.0))
	var material := SaltLook.make_material(SaltLook.CRYSTAL)
	material.set_shader_parameter(&"age", 0.0)
	material.set_shader_parameter(&"rise", RISE)
	material.set_shader_parameter(&"stand", STAND)
	material.set_shader_parameter(&"sink", SINK)
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = multi
	shown.material_override = material
	shown.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	return shown


func _process(delta: float) -> void:
	_laid += delta
	var reach := _length * clampf(_laid / _lead, 0.0, 1.0)
	if _launched:
		_salt.set_shader_parameter(&"age", _age + get_physics_process_delta_time() * Engine.get_physics_interpolation_fraction())
	var ending := _launched and _age > _length / _speed + STAND
	if ending or _life < 1.0:
		_life = maxf(_life - delta / CRACK_FADE, 0.0)
	var material := _crack.material_override as ShaderMaterial
	material.set_shader_parameter(&"reach", maxf(reach, _gone + 0.35 if _launched else 0.0))
	material.set_shader_parameter(&"life", _life)
	if _life <= 0.0 and (not _launched or _age > _length / _speed + RISE + STAND + SINK):
		queue_free()
