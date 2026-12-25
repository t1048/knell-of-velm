class_name RegionGateDoor
extends Node3D
## 境の通路の端の扉。RegionGate が開け閉めする。見た目は部品（door_2・door_4 など）の .glb をそのまま使う。
## 開いている間は当たりが無い。扉は人から離れる側へ開くので、開くときに押されない。
## rise を書くと、葉を回さずに真上へ上げる（潮門 tide_gate_4）。鎖車があれば、上がった分だけ回す。

const OPEN_DEGREES := 82.0  ## 通路の壁より、葉の先が少し内側に残る角度
const THICKNESS := 0.3
const SEAL_COLOR := Color(0.012, 0.016, 0.02)
const WHEEL_TURNS := 1.273  ## 門が 1 m 上がる間の、鎖車の回転（parts.json の tide_gate_4）
const BODY_MASK := 0b1100  ## 主人公と敵の体

@export var part: PackedScene  ## 名前が _door・_door_l・_door_r で終わるメッシュを持つ .glb
@export var open_seconds: float = 0.8
@export var close_seconds: float = 0.6
@export var sound: StringName = &"door_stone"
@export var rise: float = 0.0  ## 上へ開く高さ m。0 なら回して開く
@export var hides: PackedStringArray = []  ## 見せないメッシュ（使わない印、天井のある所の枠と鎖車）

var _look: Node3D
var _leaves: Array[Node3D] = []
var _turns: Array[float] = []  ## 葉ごとの回る向き。1 か -1
var _rest_y: Array[float] = []  ## 葉ごとの、閉じているときの高さ
var _wheel: Node3D
var _shape: CollisionShape3D
var _seal: MeshInstance3D  ## 閉じている間、葉のすき間から向こう（入れ替え中の区域）が見えないようにする板
var _wanted: bool = false
var _amount: float = 0.0  ## 0 = 閉、1 = 開
var _side: float = 1.0  ## 開く側。1 なら扉の −Z の側


func _ready() -> void:
	_look = part.instantiate() as Node3D
	add_child(_look)
	for mesh_name: String in hides:
		(_look.find_child(mesh_name, true, false) as Node3D).hide()
	_wheel = _look.find_child("*_wheel", true, false) as Node3D
	var box := AABB()
	for node: Node in _look.find_children("*_door*", "MeshInstance3D", true, false):
		var leaf := node as MeshInstance3D
		_leaves.append(leaf)
		_rest_y.append(leaf.position.y)
		_turns.append(-1.0 if leaf.name.ends_with("_r") else 1.0)
		SeeThrough.watch(leaf)
		var place := leaf.transform * leaf.get_aabb()
		box = place if box.size == Vector3.ZERO else box.merge(place)
	var body := StaticBody3D.new()
	body.set_meta(&"surface", &"wood")
	var shape := BoxShape3D.new()
	shape.size = Vector3(box.size.x + 0.1, box.size.y, THICKNESS)
	_shape = CollisionShape3D.new()
	_shape.shape = shape
	_shape.position = Vector3(box.get_center().x, box.get_center().y, 0.0)
	body.add_child(_shape)
	add_child(body)
	_seal = MeshInstance3D.new()  # 使わずに捨てる区域で残らないよう、木に入ってから作る
	_seal.mesh = QuadMesh.new()
	(_seal.mesh as QuadMesh).size = Vector2(box.size.x + 0.12, box.size.y + 0.12)  # 縁は口の石の中へ入る
	var dark := StandardMaterial3D.new()
	dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dark.albedo_color = SEAL_COLOR
	dark.cull_mode = BaseMaterial3D.CULL_DISABLED
	dark.set_meta(&"flat_ok", "扉の隙間から入れ替え中の区域を見せないための黒い板")
	_seal.material_override = dark
	_seal.position = box.get_center() * Vector3(1, 1, 0)
	add_child(_seal)
	set_physics_process(false)


## from は開ける人の位置。人から離れる側へ開く。
func open(from: Vector3) -> void:
	if _wanted:
		return
	if _amount <= 0.0:
		_side = 1.0 if to_local(from).z >= 0.0 else -1.0
		AudioManager.play_sfx_at(sound, global_position)
	_wanted = true
	_shape.disabled = true
	set_physics_process(true)


## 手で押して、開き始めの角度（度）だけ回す。閉じている間だけ効く。続きは open が開く。上へ開く門には使わない。
func push(degrees: float, from: Vector3) -> void:
	if _wanted or degrees <= 0.0:
		return
	if _amount <= 0.0:
		_side = 1.0 if to_local(from).z >= 0.0 else -1.0
		AudioManager.play_sfx_at(sound, global_position)
	# _pose の smoothstep を逆に解く
	_amount = 0.5 - sin(asin(1.0 - 2.0 * minf(degrees / OPEN_DEGREES, 1.0)) / 3.0)
	_pose()


func get_leaf_count() -> int:
	return _leaves.size()


## 部品の場面。鐘の印（BellMarks）が、中のメッシュを灯す。
func get_look() -> Node3D:
	return _look


## 間に誰かがいる間は待つ。
func close() -> void:
	_wanted = false
	set_physics_process(_amount > 0.0)


## 動きも音も無しで、すぐその形にする。
func snap(opened: bool) -> void:
	_wanted = opened
	_amount = 1.0 if opened else 0.0
	_pose()
	_shape.disabled = opened
	set_physics_process(false)


func is_shut() -> bool:
	return _amount <= 0.0 and not _wanted


func get_amount() -> float:
	return _amount


func _physics_process(delta: float) -> void:
	if not _wanted and _amount >= 1.0 and _is_occupied():
		return
	_amount = move_toward(_amount, 1.0 if _wanted else 0.0, delta / (open_seconds if _wanted else close_seconds))
	_pose()
	if _amount == (1.0 if _wanted else 0.0):
		_shape.disabled = _wanted
		set_physics_process(false)


func _pose() -> void:
	var share := smoothstep(0.0, 1.0, _amount)
	_seal.visible = _amount <= 0.0
	if rise > 0.0:
		for index: int in _leaves.size():
			_leaves[index].position.y = _rest_y[index] + rise * share
		if _wheel != null:
			_wheel.rotation.x = rise * share * WHEEL_TURNS * TAU
		return
	var angle := deg_to_rad(OPEN_DEGREES) * share * _side
	for index: int in _leaves.size():
		_leaves[index].rotation.y = angle * _turns[index]


func _is_occupied() -> bool:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _shape.shape
	query.transform = _shape.global_transform
	query.collision_mask = BODY_MASK
	return not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()
