class_name SaltPillar
extends Node3D
## 塩の聖女の聖堂に立つ、折れる塩の柱（world.md 11 章の C-k）。塩片・塩柱・塩の輪を防ぎ、イゼルの突進が当たると折れる。
## 折れると、破片 8 つが飛んで床に寝て、低い根元と、天井から下がる継ぎが残る。根元は、体も突進も乗り越える。
## 休息・復帰（グループ resettable）で元に戻る。保存はしない。原点は床。部屋の表の cuts で、柱の所のナビを切っておく。

signal broken

const GROUP := &"salt_pillar"
const RADIUS := 0.6
const HEIGHT := 6.0
const LEVEL := 1.5  ## ぶつかったとみなす、床の高さの差 m
const AHEAD := 0.35  ## 進む向きとの内積がこれより小さければ、脇をかすめただけ
const ROOT := [0.88, 0.34, 0.3]  ## 根元の当たり。下の半径、上の半径、高さ m
const ROOT_SIDES := 8
const HOLE := 1.15  ## 柱の所で切れているナビの、中心から縁まで m
const GRAVITY := 13.0
const SPILL := 0.8  ## 破片が、突進の向きへ余分に転がる m
const HOP := 0.22  ## 落ちてから 1 度跳ねる 秒
const HOP_HEIGHT := 0.1
const LANDED := 0.85  ## 床に着いた時に、行き先までの何割まで進んでいるか
const FALL := Vector2(3.5, 16.0)  ## 残った柱が床へ崩れ落ちる、始めの速さと加速
const CHIPS := 80  ## 飛び散るかけら
## 破片の始まりと、落ち着く所（assets/world/parts.json の salt_pillar の shards と同じ値）。[at, turn, rest_at, rest_turn]
const SHARDS: Array[Array] = [
	[Vector3(0.0547, 1.1, 0.1504), Vector3(12, 20, 0), Vector3(0.6551, 0.2175, 1.4048), Vector3(90, 70, 0)],
	[Vector3(0.08, 2.0, -0.1386), Vector3(16, 150, 0), Vector3(1.6776, 0.1933, -0.892), Vector3(90, 200, 0)],
	[Vector3(-0.16, 2.9, 0.0), Vector3(14, 270, 0), Vector3(-0.5705, 0.2014, -1.2235), Vector3(90, 310, 0)],
	[Vector3(0.1386, 3.8, 0.08), Vector3(18, 60, 0), Vector3(-2.2083, 0.1505, 0.8037), Vector3(90, 20, 0)],
	[Vector3(-0.0918, 0.75, -0.1311), Vector3(25, 215, 0), Vector3(-0.625, 0.143, 1.0825), Vector3(90, 150, 0)],
	[Vector3(-0.1028, 1.6, 0.1226), Vector3(30, 320, 0), Vector3(1.9007, 0.1279, 0.7679), Vector3(90, 100, 0)],
	[Vector3(0.1594, 2.45, -0.0139), Vector3(22, 95, 0), Vector3(0.5814, 0.1129, -1.5975), Vector3(90, 260, 0)],
	[Vector3(-0.0278, 3.35, -0.1576), Vector3(35, 190, 0), Vector3(-2.0777, 0.1053, -1.2983), Vector3(90, 45, 0)],
]

@export var part: PackedScene  ## salt_pillar の .glb
@export_enum("a 太い 1 本", "b 寄り添う 2 本") var look: int = 0
@export var hang: bool = true  ## 天井 9 m へ継ぐ塩。折れても残る。天井の無い場では切る
@export var kit: Material  ## 区域の材質

var _column: MeshInstance3D
var _root: MeshInstance3D
var _wall: StaticBody3D
var _mound: StaticBody3D
var _passage: NavigationRegion3D  ## 折れた後だけある、柱の所の敵の道
var _shards: Array[Shard] = []
var _age: float = 0.0


## 飛ぶ破片 1 つ。当たりは無い。時刻だけから位置が決まり、必ず決めた所に落ち着く。
class Shard:
	var mesh: MeshInstance3D
	var from: Vector3
	var to: Vector3
	var turn: Quaternion
	var rest: Quaternion
	var up: float  ## 始めの、上への速さ m/s
	var fall: float  ## 床に着くまでの秒
	var axis: Vector3
	var spins: int
	var landed: bool = false

	func show_at(age: float) -> void:
		var flown := clampf(age / fall, 0.0, 1.0)
		var hop := clampf((age - fall) / HOP, 0.0, 1.0)
		var along := LANDED * flown + (1.0 - LANDED) * (1.0 - (1.0 - hop) * (1.0 - hop))
		var at := from.lerp(to, along)
		at.y = from.y + up * age - 0.5 * GRAVITY * age * age if age < fall else to.y + HOP_HEIGHT * 4.0 * hop * (1.0 - hop)
		mesh.position = at
		mesh.quaternion = Quaternion(axis, TAU * spins * (1.0 - flown)) * turn.slerp(rest, flown)


func _ready() -> void:
	add_to_group(LevelRoot.RESETTABLE)
	add_to_group(GROUP)
	var names := PackedStringArray(["salt_pillar_b" if look == 1 else "salt_pillar_a"])
	if hang:
		names.append("salt_pillar_hang")
	var model := WorldPart.place(self, part, names, kit)
	_column = WorldPart.find_moving(model, names[0])
	_root = WorldPart.find(model, "salt_pillar_broken")
	for index: int in SHARDS.size():
		_shards.append(_make_shard(WorldPart.find_moving(model, "salt_pillar_shard_%d" % index), index))
	_wall = WorldPart.add_body(self, 1, &"stone")
	var tube := CylinderShape3D.new()
	tube.radius = RADIUS
	tube.height = HEIGHT
	_add_shape(_wall, tube).position.y = HEIGHT * 0.5
	_mound = WorldPart.add_body(self, 0, &"stone")
	_add_shape(_mound, _make_mound())
	_passage = _make_passage()
	set_process(false)


func is_broken() -> bool:
	return _wall.collision_layer == 0


## at にいる体が way（水平、長さ 1）へ突進していて、柱に届くか。reach は体の半径と、かすめても当たりとみなす余裕 m。
func is_rammed(at: Vector3, way: Vector3, reach: float) -> bool:
	var gap := global_position - at
	if is_broken() or absf(gap.y) > LEVEL:
		return false
	gap.y = 0.0
	return gap.length() <= RADIUS + reach and gap.normalized().dot(way) >= AHEAD


## 折れる。way は突進の向き（水平）。
func shatter(way: Vector3) -> void:
	if is_broken():
		return
	_wall.collision_layer = 0  # この刻みから通れる
	_mound.collision_layer = 1
	_passage.enabled = true
	_root.show()
	_age = 0.0
	_throw(way.normalized())
	AudioManager.play_sfx_at(&"pillar_break", global_position + Vector3.UP * 1.5)
	WorldPart.shake(&"pillar_break")
	for height: float in [0.9, 2.4, 4.0]:
		Fx.spawn_sized(&"salt_burst", global_position + Vector3.UP * height, way + Vector3.UP * 0.4, 3.4)
	Fx.spawn_sized(&"salt_fall", global_position + Vector3.UP * 5.2, Vector3.UP, 2.4)
	Fx.spawn_sized(&"dust", global_position + Vector3.UP * 0.1, Vector3.UP, 3.2)
	_scatter(way)
	set_process(true)
	broken.emit()


## 休息・復帰。
func reset() -> void:
	set_process(false)
	_wall.collision_layer = 1
	_mound.collision_layer = 0
	_passage.enabled = false
	_root.hide()
	_column.position.y = 0.0
	_column.show()
	for shard: Shard in _shards:
		shard.mesh.hide()


func _throw(way: Vector3) -> void:
	var local := global_basis.inverse() * way
	local.y = 0.0
	for index: int in _shards.size():
		var shard := _shards[index]
		shard.landed = false
		shard.to = SHARDS[index][2] + local * SPILL * (0.6 + 0.1 * index)
		shard.mesh.show()
		shard.show_at(0.0)


## 芯が砕けたかけら。下ほど多い。
func _scatter(way: Vector3) -> void:
	var chips := SaltChips.new()
	for index: int in CHIPS:
		var high := 3.6 * randf() * randf()
		var out := Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU)
		chips.add(out * 0.4 + Vector3.UP * high, out + way * 0.8, 0.0, randf_range(0.7, 1.5), randf_range(0.05, 0.16))
	add_child(chips)
	chips.global_basis = Basis.IDENTITY
	chips.play(Vector2(0.4, 3.4), 2.6, 1.0)


func _process(delta: float) -> void:
	_age += delta
	var sunk := FALL.x * _age + 0.5 * FALL.y * _age * _age
	_column.position.y = -sunk
	_column.visible = sunk < HEIGHT + 0.6
	var moving := _column.visible
	for index: int in _shards.size():
		var shard := _shards[index]
		shard.show_at(_age)
		moving = moving or _age < shard.fall + HOP
		if not shard.landed and _age >= shard.fall:
			shard.landed = true
			if index % 2 == 1:
				Fx.spawn_sized(&"dust", to_global(Vector3(shard.to.x, 0.05, shard.to.z)), Vector3.UP, 0.9)
	if not moving:
		set_process(false)


# --- 中身 ---

func _make_shard(mesh: MeshInstance3D, index: int) -> Shard:
	var row := SHARDS[index]
	var shard := Shard.new()
	shard.mesh = mesh
	shard.from = row[0]
	shard.to = row[2]
	shard.turn = Quaternion.from_euler(_to_radians(row[1]))
	shard.rest = Quaternion.from_euler(_to_radians(row[3]))
	shard.up = 1.2 + 0.45 * (index % 4)
	var drop := shard.from.y - shard.to.y
	shard.fall = (shard.up + sqrt(shard.up * shard.up + 2.0 * GRAVITY * drop)) / GRAVITY
	shard.axis = Vector3(1.0, 0.3 * (index % 3) - 0.3, 0.6 - 0.2 * index).normalized()
	shard.spins = 1 if index % 3 != 0 else -1
	return shard


func _to_radians(degrees: Vector3) -> Vector3:
	return degrees * PI / 180.0


func _add_shape(body: StaticBody3D, form: Shape3D) -> CollisionShape3D:
	var shape := CollisionShape3D.new()
	shape.shape = form
	body.add_child(shape)
	return shape


## 縁が斜めの低い台。
func _make_mound() -> ConvexPolygonShape3D:
	var points := PackedVector3Array()
	for side: int in ROOT_SIDES:
		var way := Vector3.RIGHT.rotated(Vector3.UP, TAU * side / ROOT_SIDES)
		points.append(way * ROOT[0])
		points.append(way * ROOT[1] + Vector3.UP * ROOT[2])
	var form := ConvexPolygonShape3D.new()
	form.points = points
	return form


## 切った穴（部屋の表の cuts は、ワールドの向きにそろった箱）を埋める面。柱を回して置いても、面は回さない。
func _make_passage() -> NavigationRegion3D:
	var mesh := NavigationMesh.new()
	mesh.cell_size = WorldPart.NAV_CELL.x
	mesh.cell_height = WorldPart.NAV_CELL.y
	var lift := WorldPart.NAV_LIFT
	mesh.vertices = PackedVector3Array([Vector3(-HOLE, lift, -HOLE), Vector3(HOLE, lift, -HOLE),
			Vector3(HOLE, lift, HOLE), Vector3(-HOLE, lift, HOLE)])
	mesh.add_polygon(PackedInt32Array([0, 1, 2, 3]))
	var region := NavigationRegion3D.new()
	region.navigation_mesh = mesh
	region.enabled = false
	add_child(region)
	region.global_basis = Basis.IDENTITY
	return region
