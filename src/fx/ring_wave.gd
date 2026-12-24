class_name RingWave
extends Node3D
## 広がる輪の攻撃（architecture.md 5.11）。響撃・鐘割り・ボスの衝撃波で共用する。
## 使い方: 木に足し、位置と向き（−Z が前）と下の値を決めてから start を呼ぶ。広がり切るか、撃った者が倒れると、自分で消える。
## 輪は細かい区切り（Cell）ごとに進む。床の輪は段と坂に沿い、壁に着いた区切りはそこで止まるので、見えている輪と当たる所が同じになる。
## 無敵の間に触れた相手には、もう当たらない（回避で抜けられる）。跳び越えの判定は無い。

signal finished

enum Form {
	FLOOR,  ## 床を伝って横へ広がる。位置は床の上。height は床からの高さ
	UPRIGHT,  ## 前を向いた面の中を、縦に広がる。位置は輪の中心。height は前後の厚み
}

const RESONANCE := Color("5fb8ff")  ## 響きの青（art.md 1 章）
const DANGER := Color("ff4b1f")  ## 防げない攻撃
const SHADER := "res://assets/fx/ring_wave.gdshader"
const STEP := 0.3  ## 床と壁を調べる間隔 m
const CLEAR := 0.5  ## これより低い段は乗り越え、高い段は壁とみなす m
const DROP := 0.5  ## 1 間隔でこれより深く下がる所（縁）では、床に沿わずにまっすぐ進む m
const SKIN := 0.15  ## 壁に着いた輪が、その壁自身（壊れる壁）に届く余裕 m
const CELL := 0.55  ## 区切りの幅の目安 m
const CELLS := Vector2i(8, 96)
const REACH := 0.35  ## 相手を先に絞るときの余裕 m
const MAX_TARGETS := 32
const FADE := 0.18  ## 広がり切った輪・壁に当たった輪が消える秒
const BRIDGE := 0.25  ## 隣の区切りと、床の光をつなぐ高さの差の上限 m
const LIFT := 0.05  ## 床の光を床から浮かせる m
const TAIL := 2.4  ## 輪の後ろに残る光の長さ。厚みに対する倍率
const FLASH_TIME := 0.4
const ENERGY := 1.5

@export var form := Form.FLOOR
@export_range(1.0, 180.0) var arc: float = 180.0  ## 広がり。前（縦の輪では真上）からの片側の度。180 で 1 周
@export var hit_span := Vector2(0.0, INF)  ## 当たる区間。中心からの距離 m の始まりと終わり
@export var ignores_walls: bool = false  ## 壁を抜けて進む（大鐘の衝撃波など）
@export var tint := Color.TRANSPARENT  ## 光の色。透明なら、敵の防げない攻撃は赤橙、ほかは響きの青
@export var glow: float = 1.0  ## 光の強さの倍率
@export var linger: float = FADE  ## 広がり切った輪が、その場に残って消える秒。当たりは無い
@export var flash: float = 2.5  ## 出た瞬間に中心で光る強さ。0 なら光らない

var _hit: HitData  ## 雛形。null なら当たらない（見た目だけ）
var _shooter: ActorBase
var _armed: bool = false  ## 撃った者がいる輪か。その者が消えたことを見分ける
var _max: float = 0.0
var _speed: float = 0.0
var _height: float = 0.0
var _thickness: float = 0.0
var _front: float = 0.0  ## 先頭の、中心からの距離 m
var _last: float = 0.0  ## 1 刻み前の _front
var _ending: float = 0.0  ## 消え始めてからの秒
var _over: bool = false
var _axis: Vector3  ## height の向き
var _half: float = 0.0  ## 区切り 1 つの片側の角度（ラジアン）
var _cells: Array[Cell] = []
var _struck: Array[Hurtbox] = []
var _strip: ImmediateMesh
var _light: OmniLight3D


## 輪の区切り 1 つ。
class Cell:
	var way: Vector3  ## 進む向き
	var edges: Array[Vector3] = []  ## 両端の進む向き
	var share := Vector2.ZERO  ## 輪の中の位置 0〜1（両端）
	var heights := PackedFloat32Array()  ## STEP ごとの床の高さ。中心から
	var stop: float = INF  ## 壁に着いた距離 m
	var fade: float = 1.0

	func get_height(distance: float) -> float:
		var at := clampf(distance / STEP, 0.0, heights.size() - 1.0)
		var index := mini(int(at), heights.size() - 1)
		return lerpf(heights[index], heights[mini(index + 1, heights.size() - 1)], at - index)


## hit は雛形で、相手ごとに position と direction を入れて渡す。null なら見た目だけ。
## speed は m/秒、height は輪の高さ、thickness は前後の幅（この幅の中が当たる）。
func start(hit: HitData, max_radius: float, speed: float, height: float, thickness: float) -> void:
	if max_radius <= 0.0 or speed <= 0.0 or height <= 0.0 or thickness <= 0.0:
		push_error("RingWave: 半径・速さ・高さ・幅は 0 より大きくする")
		_finish()
		return
	_hit = hit
	_shooter = hit.attacker if hit != null else null
	_armed = _shooter != null
	_max = max_radius
	_speed = speed
	_height = height
	_thickness = thickness
	_axis = Vector3.UP if form == Form.FLOOR else global_basis.z.normalized()
	_make_cells()
	_make_look()
	set_physics_process(true)
	set_process(true)


## 先頭の輪の、中心からの距離 m。
func get_front() -> float:
	return _front


## その場で消し始める。もう当たらない。
func fade_out() -> void:
	_hit = null
	_over = true


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	process_physics_priority = 100  # 体の動きが決まった後に調べる（Hitbox と同じ）
	set_physics_process(false)
	set_process(false)


func _physics_process(delta: float) -> void:
	if _armed and (not is_instance_valid(_shooter) or not _shooter.is_alive()):
		_armed = false
		_shooter = null
		fade_out()
	_last = _front
	if _over:
		_ending += delta
		if _ending >= linger:
			_finish()
		return
	_front = minf(_front + _speed * delta, _max)
	for cell: Cell in _cells:
		while cell.stop == INF and (cell.heights.size() - 1) * STEP < _front:
			_advance(cell)
		if cell.stop < _front:
			cell.fade = maxf(cell.fade - delta / FADE, 0.0)
	if _hit != null:
		_strike()
	if _front >= _max:
		_over = true
	elif _cells.all(_is_spent):
		_finish()  # 全部が壁に当たって消えた


func _finish() -> void:
	set_physics_process(false)
	set_process(false)
	finished.emit()
	queue_free()


## 壁に着いて、光も当たりも残っていないか。
func _is_spent(cell: Cell) -> bool:
	return cell.fade <= 0.0 and cell.stop + SKIN + _thickness < _front


# --- 進む ---

func _make_cells() -> void:
	var spread := deg_to_rad(arc)
	var count := clampi(ceili(2.0 * spread * _max / CELL), CELLS.x, CELLS.y)
	_half = spread / count
	var ahead := -global_basis.z if form == Form.FLOOR else global_basis.y
	if form == Form.FLOOR:
		ahead.y = 0.0
	ahead = ahead.normalized()
	var ground := _find_floor(global_position + Vector3.UP * CLEAR, global_position.y)
	for index: int in count:
		var cell := Cell.new()
		var from := -spread + 2.0 * _half * index
		cell.way = ahead.rotated(_axis, from + _half)
		cell.edges = [ahead.rotated(_axis, from), ahead.rotated(_axis, from + 2.0 * _half)]
		cell.share = Vector2(index, index + 1) / count
		cell.heights.append(ground)
		_cells.append(cell)


## 次の STEP まで、壁と床を調べる。
func _advance(cell: Cell) -> void:
	var walked := (cell.heights.size() - 1) * STEP
	var height := cell.heights[-1]
	var from := _get_point(cell.way, walked, height)
	if form == Form.FLOOR:
		from.y += CLEAR
	var to := from + cell.way * STEP
	if not ignores_walls:
		var wall := _cast(from, to)
		if not wall.is_empty():
			cell.stop = walked + from.distance_to(wall["position"])
			return
	cell.heights.append(_find_floor(to, height) if form == Form.FLOOR else height)


## from の下の床の高さ。無ければ（縁の先）fallback のまま進む。
func _find_floor(from: Vector3, fallback: float) -> float:
	var ground := _cast(from, from + Vector3.DOWN * (CLEAR + DROP))
	return ground["position"].y if not ground.is_empty() else fallback


func _cast(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, Hitbox.WALL_MASK))


func _get_point(way: Vector3, distance: float, height: float) -> Vector3:
	var point := global_position + way * distance
	if form == Form.FLOOR:
		point.y = height
	return point


# --- 当たる ---

func _strike() -> void:
	var outer := minf(_front, hit_span.y)
	var inner := maxf(minf(_last, _front - _thickness), maxf(hit_span.x, 0.0))
	if outer <= inner or not _is_anyone_near(outer):
		return
	var query := PhysicsShapeQueryParameters3D.new()
	var box := BoxShape3D.new()
	query.shape = box
	query.collision_mask = Hitbox.get_target_mask(_shooter)
	query.collide_with_areas = true
	query.collide_with_bodies = false
	for cell: Cell in _cells:
		var far := minf(outer, cell.stop + SKIN)
		if far <= inner:
			continue
		var middle := (inner + far) * 0.5
		var center := _get_point(cell.way, middle, cell.get_height(middle))
		if form == Form.FLOOR:
			center += _axis * _height * 0.5
		box.size = Vector3(2.0 * tan(_half) * far, _height, far - inner)
		query.transform = Transform3D(Basis(_axis.cross(cell.way), _axis, cell.way), center)
		for entry: Dictionary in get_world_3d().direct_space_state.intersect_shape(query, MAX_TARGETS):
			_touch(entry["collider"] as Hurtbox, cell, center)
			if _hit == null:
				return


## まだ当てていない相手が、輪の届く球の中にいるか。
func _is_anyone_near(distance: float) -> bool:
	var ball := SphereShape3D.new()
	ball.radius = distance + _height + REACH
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.transform.origin = global_position
	query.collision_mask = Hitbox.get_target_mask(_shooter)
	query.collide_with_areas = true
	query.collide_with_bodies = false
	for entry: Dictionary in get_world_3d().direct_space_state.intersect_shape(query, MAX_TARGETS):
		if _is_new(entry["collider"] as Hurtbox):
			return true
	return false


func _is_new(target: Hurtbox) -> bool:
	return target != null and not _struck.has(target) and (not _armed or target.receiver != _shooter)


func _touch(target: Hurtbox, cell: Cell, center: Vector3) -> void:
	if not _is_new(target):
		return
	var body := target.receiver as ActorBase
	var aim := body.get_lock_point() if body != null else target.global_position
	if not ignores_walls and Hitbox.is_blocked(get_world_3d().direct_space_state, center, aim, target):
		return  # 記録しない。壁の陰から出れば当たる
	var hit := _hit.copy()
	var away := aim - global_position
	away.y = 0.0
	hit.direction = away.normalized() if away.length_squared() > 0.0001 else Vector3(cell.way.x, 0.0, cell.way.z).normalized()
	hit.position = aim - hit.direction * 0.3 if body != null else center
	hit.stops_attacker = _struck.is_empty()  # 何体に当たっても、撃った者が止まるのは 1 回
	_struck.append(target)
	target.take_hit(hit)


# --- 見た目 ---

func _make_look() -> void:
	var color := tint
	if color.a <= 0.0:
		var warns := _hit != null and not _hit.guardable and _shooter != null and _shooter.faction == Defs.Faction.ENEMY
		color = DANGER if warns else RESONANCE
	var material := ShaderMaterial.new()
	material.shader = load(SHADER)
	material.set_shader_parameter(&"tint", color)
	material.set_shader_parameter(&"energy", ENERGY * glow)
	material.set_shader_parameter(&"width", 2.0 * deg_to_rad(arc) * _max)
	_strip = ImmediateMesh.new()
	var shown := MeshInstance3D.new()
	shown.mesh = _strip
	shown.material_override = material
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shown.top_level = true
	add_child(shown)
	shown.global_transform = Transform3D.IDENTITY
	if flash > 0.0:
		_light = OmniLight3D.new()
		_light.light_color = color
		_light.light_energy = flash
		_light.light_specular = 0.2
		_light.omni_range = clampf(_max, 3.0, 7.0)
		_light.position.y = 1.0 if form == Form.FLOOR else 0.0
		add_child(_light)


func _process(delta: float) -> void:
	if _light != null:
		_light.light_energy = move_toward(_light.light_energy, 0.0, flash * delta / FLASH_TIME)
	var front := lerpf(_last, _front, Engine.get_physics_interpolation_fraction())
	var life := 1.0 - clampf(_ending / linger, 0.0, 1.0)
	_strip.clear_surfaces()
	if front <= 0.0 or life <= 0.0 or _cells.all(func(cell: Cell) -> bool: return cell.fade <= 0.0):
		return
	_strip.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for index: int in _cells.size():
		if _cells[index].fade > 0.0:
			_draw_cell(index, front, life)
	_strip.surface_end()


## 立つ幕（kind 0）と、床に残る光（kind 1）。縦の輪では、幕が前後に、光が輪の面の中に出る。
## 壁に着いた区切りでは、幕は壁で止まって消え、床の光は隣とそろったまま、壁の手前の分だけが残る。
func _draw_cell(index: int, front: float, life: float) -> void:
	var cell := _cells[index]
	var near := minf(front, cell.stop)
	var tail := minf(_thickness * TAIL, front)
	var sides: Array[Cell] = [_get_neighbor(index - 1, cell), _get_neighbor(index + 1, cell)]
	var foot := _get_row(cell, sides, near)
	var tall := _axis * _height * (1.0 if form == Form.FLOOR else 0.5)
	_add_quad(cell, foot, [foot[0] + tall, foot[1] + tall], Vector2(0.0, 1.0), 0.0, life * cell.fade)
	if form == Form.UPRIGHT:
		_add_quad(cell, foot, [foot[0] - tall, foot[1] - tall], Vector2(0.0, 1.0), 0.0, life * cell.fade)
	var far := front - tail
	if near <= far:
		return
	var lift := _axis * (LIFT if form == Form.FLOOR else 0.0)
	var middle := (near + far) * 0.5
	var rows: Array[Array] = []
	for distance: float in [near, middle, far]:
		var row := _get_row(cell, sides, distance)
		rows.append([row[0] + lift, row[1] + lift])
	var first := (front - near) / tail
	_add_quad(cell, rows[0], rows[1], Vector2(first, (front - middle) / tail), 1.0, life)
	_add_quad(cell, rows[1], rows[2], Vector2((front - middle) / tail, 1.0), 1.0, life)


## 区切りの両端の点。隣との高さが近ければつなぐ。
func _get_row(cell: Cell, sides: Array[Cell], distance: float) -> Array:
	var row := []
	for side: int in 2:
		var own := cell.get_height(distance)
		var other := sides[side].get_height(distance)
		row.append(_get_point(cell.edges[side], distance, (own + other) * 0.5 if absf(own - other) < BRIDGE else own))
	return row


## 隣も進んでいれば、床の高さをつなぐ相手。1 周の輪では端どうしが隣。
func _get_neighbor(index: int, cell: Cell) -> Cell:
	if arc < 180.0 and (index < 0 or index >= _cells.size()):
		return cell
	var other := _cells[posmod(index, _cells.size())]
	return other if other.stop == cell.stop else cell


## near と far は、近い辺と遠い辺の左右。UV = 輪に沿った位置、rows の値。UV2.x = kind。COLOR.r = 端の薄れ。
func _add_quad(cell: Cell, near: Array, far: Array, rows: Vector2, kind: float, life: float) -> void:
	for corner: int in [0, 1, 2, 2, 1, 3]:
		var along := cell.share[corner % 2]
		var edge := 1.0 if arc >= 180.0 else smoothstep(0.0, 0.18, minf(along, 1.0 - along))
		_strip.surface_set_color(Color(edge, 0.0, 0.0, life))
		_strip.surface_set_uv(Vector2(along, rows[corner / 2]))
		_strip.surface_set_uv2(Vector2(kind, 0.0))
		_strip.surface_add_vertex(near[corner] if corner < 2 else far[corner - 2])
