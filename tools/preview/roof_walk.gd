extends Node3D
## 屋根の道と水路の段を、本物の主人公の体で歩く検査 (KIT-3)。parts.json の当たりを並べ、操作の代わりに向きを与えて走らせる。
## 1 本ごとに、進んだ速さ・引っかかり・宙に浮いた時間・いちばん急な高さの変わり方・止まったときの滑りを書く。不合格があれば終了コード 1。
##   godot --headless --fixed-fps 60 --quit-after 9000 res://tools/preview/roof_walk.tscn

const RISE: float = 1.0718
const LIMIT_SEC: float = 60.0
const PLAYER: PackedScene = preload("res://src/player/player.tscn")

var table: Dictionary
var body: Player
var bad: int = 0
var _start: int = Time.get_ticks_msec()


func _ready() -> void:
	table = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world/parts.json"))
	# 屋根の道: 5 枚。上がる・下る・上がる・下る・上がる (棟 2 本と谷 2 本をまたぐ)
	for k: int in 5:
		var z: float = -2.0 - 4.0 * k
		var kind: String = "roof_4_c" if k == 0 else ["roof_4_a", "roof_4_b"][k % 2]
		for x: float in [-2.0, 2.0]:
			put("roof_4", kind, Vector3(x, 0, z), 0.0 if k % 2 == 0 else 180.0)
			if k % 2 == 0:
				put("roof_ridge_4", "roof_ridge_4_a", Vector3(x, RISE, z - 2.0), 0.0)
		put("roof_ridge_4", "roof_ridge_4_c", Vector3(4.0, 0, z), 0.0 if k % 2 == 0 else 180.0)
	put("chimney", "chimney_a", Vector3(-2.0, 0.45, -1.5), 0.0)
	# 同じ向きに続く坂 5 枚
	for k: int in 5:
		put("roof_4", "roof_4_a", Vector3(20, RISE * k, -2.0 - 4.0 * k), 0.0)
	# 水路: 岸 → 段 → 底 → 段 → 岸、横に橋
	for z: float in [-2.0, 2.0]:
		put("canal_4", "canal_4_a", Vector3(38, 0, z), 90.0)
		put("canal_4", "canal_4_b", Vector3(42, 0, z), -90.0)
	put("bridge_6", "bridge_6_a", Vector3(40, 0, 8), 90.0)
	solid(Vector3(4, 0.6, 24), Vector3(36, -0.3, 4))
	solid(Vector3(4, 0.6, 24), Vector3(44, -0.3, 4))
	solid(Vector3(4, 0.4, 24), Vector3(40, -0.8, 4))
	await get_tree().physics_frame
	await get_tree().physics_frame
	# 名前、始め、終わり、速さ、落ちる所か
	await walk("屋根 5 枚を上がり下がり (走り)", Vector3(0.6, 0.35, -0.8), Vector3(0.6, 0, -19.0), 4.6)
	await walk("屋根 5 枚を戻る (走り)", Vector3(0.6, 1.0, -19.0), Vector3(0.6, 0, -0.8), 4.6)
	await walk("屋根 5 枚 (歩き)", Vector3(-0.6, 0.35, -0.8), Vector3(-0.6, 0, -19.0), 1.8)
	await walk("屋根を斜めに (走り)", Vector3(-3.0, 0.9, -3.0), Vector3(3.0, 0, -17.0), 4.6)
	await walk("屋根を横に、瓦の列をまたぐ (走り)", Vector3(-3.4, 0.75, -2.6), Vector3(3.0, 0, -2.6), 4.6)
	await walk("棟の上を歩く", Vector3(-3.4, 1.4, -4.0), Vector3(3.4, 0, -4.0), 4.6)
	await walk("続く坂 5 枚を上る (走り)", Vector3(20, 0.35, -0.8), Vector3(20, 0, -19.5), 4.6)
	await walk("続く坂 5 枚を下る (走り)", Vector3(20, 5.4, -19.5), Vector3(20, 0, -0.8), 4.6)
	await walk("水路を渡る: 段 4 つ (走り)", Vector3(35, 0.1, -1.0), Vector3(45, 0, -1.0), 4.6)
	await walk("水路を渡る: 段 4 つ (歩き)", Vector3(35, 0.1, 1.0), Vector3(45, 0, 1.0), 1.8)
	await walk("橋を渡る (走り)", Vector3(35, 0.1, 8.0), Vector3(45, 0, 8.0), 4.6)
	await rest("坂で止まる", Vector3(0.6, 0.6, -1.6))
	await rest("棟で止まる", Vector3(0.6, 1.4, -4.0))
	await rest("横の縁の棟で止まる", Vector3(4.0, 1.0, -2.0))
	await edge("軒先の縁から走って出ると落ちる", Vector3(0.6, 0.5, -1.6), Vector3(0, 0, 1))
	await edge("横の縁から走って出ると落ちる", Vector3(2.6, 0.9, -2.2), Vector3(1, 0, 0))
	print("WALK 不合格 ", bad)
	get_tree().quit(1 if bad > 0 else 0)


func _process(_delta: float) -> void:
	if Time.get_ticks_msec() - _start > LIMIT_SEC * 1000.0:
		push_error("時間切れ")
		get_tree().quit(1)


func put(part: String, mesh: String, at: Vector3, yaw: float) -> void:
	for row: Dictionary in table[part]["collision"]:
		if row.has("only_for") and not (row["only_for"] as Array).has(mesh) or (row.get("not_for", []) as Array).has(mesh):
			continue
		var shape: Shape3D
		match str(row["shape"]):
			"box":
				shape = BoxShape3D.new()
				(shape as BoxShape3D).size = vec(row["size"])
			"cylinder":
				shape = CylinderShape3D.new()
				(shape as CylinderShape3D).radius = row["radius"]
				(shape as CylinderShape3D).height = row["height"]
			"hull":
				shape = ConvexPolygonShape3D.new()
				var points: PackedVector3Array = []
				for q: Array in row["points"]:
					points.append(vec(q))
				(shape as ConvexPolygonShape3D).points = points
		var turn := Basis(Vector3.UP, deg_to_rad(yaw))
		var layer: int = 0
		for one: float in row["layers"]:
			layer |= 1 << (int(one) - 1)
		add(shape, Transform3D(turn, at + turn * vec(row.get("at", [0, 0, 0]))), layer)


func solid(size: Vector3, at: Vector3) -> void:
	var shape := BoxShape3D.new()
	shape.size = size
	add(shape, Transform3D(Basis.IDENTITY, at), 1)


func add(shape: Shape3D, at: Transform3D, layer: int) -> void:
	var node := StaticBody3D.new()
	var hold := CollisionShape3D.new()
	hold.shape = shape
	node.collision_layer = layer
	node.add_child(hold)
	node.transform = at
	add_child(node)


static func vec(v: Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])


## 主人公を置き直し、床に着くまで待つ。操作と状態は止め、移動の部品だけを使う。
func place(at: Vector3) -> PlayerMotor:
	if body != null:
		body.free()
	body = PLAYER.instantiate() as Player
	body.position = at
	add_child(body)
	body.set_physics_process(false)
	for child: Node in body.get_children():
		child.set_physics_process(false)
		child.set_process(false)
	var motor := body.find_children("*", "PlayerMotor", true, false)[0] as PlayerMotor
	motor.reset()
	for i: int in 40:
		await step(motor, Vector3.ZERO)
	return motor


func step(motor: PlayerMotor, wanted: Vector3) -> void:
	await get_tree().physics_frame
	var delta: float = 1.0 / Engine.physics_ticks_per_second
	motor.drive(wanted, delta)
	body.move_and_slide()
	motor.after_move(delta)


func walk(title: String, from: Vector3, to: Vector3, speed: float) -> void:
	var motor := await place(from)
	var way := Vector3(to.x - body.position.x, 0, to.z - body.position.z)
	var dir := way.normalized()
	var length: float = way.length()
	var delta: float = 1.0 / Engine.physics_ticks_per_second
	var time: float = 0.0
	var stuck: float = 0.0
	var air: float = 0.0
	var jump: float = 0.0
	var side: float = 0.0
	var origin := body.position
	while (body.position - origin).dot(dir) < length and time < length / speed * 2.0 + 1.0:
		var before := body.position
		await step(motor, dir * speed)
		time += delta
		var moved := body.position - before
		if time > 0.4 and Vector2(moved.x, moved.z).length() < speed * delta * 0.35:
			stuck += delta
		if not motor.is_grounded():
			air += delta
		jump = maxf(jump, absf(moved.y))
		side = maxf(side, absf((body.position - origin).cross(dir).y))
	var done: float = (body.position - origin).dot(dir)
	var mean: float = done / time
	var fine: bool = done >= length and stuck <= 0.05 and air <= 0.12 and mean > speed * 0.80 and side < 0.10
	report(fine, "%s: %.1f m を %.2f m/s、引っかかり %.2f 秒、宙 %.2f 秒、1 刻みの高さの変化 最大 %.3f m、横ずれ %.3f m" % [title, done, mean, stuck, air, jump, side])


func rest(title: String, at: Vector3) -> void:
	var motor := await place(at)
	var from := body.position
	for i: int in 120:
		await step(motor, Vector3.ZERO)
	var slid: float = from.distance_to(body.position)
	report(slid < 0.02 and motor.is_grounded(), "%s: 2 秒で %.3f m 滑る、床に着いている %s" % [title, slid, motor.is_grounded()])


## 見えない壁で止まらず、はっきり落ちるか。
func edge(title: String, at: Vector3, dir: Vector3) -> void:
	var motor := await place(at)
	var from := body.position
	for i: int in 90:
		await step(motor, dir * 4.6)
	report(body.position.y < from.y - 2.0, "%s: 1.5 秒で %.1f m 下" % [title, from.y - body.position.y])


func report(fine: bool, text: String) -> void:
	bad += int(not fine)
	print("WALK ", "合格 " if fine else "不合格 ", text)
