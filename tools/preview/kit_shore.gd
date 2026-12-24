extends "res://tools/preview/kit_props.gd"
## kit_preview.gd の --shots=shore で撮る場面: 区域 A「弔いの岸」の部品 10 (KIT-2)。
## --views= で選ぶ: graves,post,net,boats,wreck,pier,aqueduct,hut,gate,beach,hits (当たりの形を重ねる)

const VIEWS: PackedStringArray = ["graves", "post", "net", "boats", "wreck", "pier", "aqueduct", "hut", "gate", "beach", "hits"]
const CELL: Vector2i = Vector2i(960, 600)


func shoot(only: PackedStringArray) -> void:
	for view: String in VIEWS:
		if only.is_empty() or only.has(view):
			p.suns[0].visible = true
			p.environment.fog_enabled = true
			p.hero.visible = false
			p.folk.visible = false
			await call("_" + view)


## 同じ形をまとめて置く (本番と同じ MultiMesh)。turn = 度 (X・Y・Z)。
func set_part(part: String, variant: int, at: Vector3, yaw: float = 0.0, scale: float = 1.0, tilt: float = 0.0) -> void:
	var mesh: String = part + "_" + "abc"[variant]
	var data := Color(0.30 + 0.45 * p.pick(at, 3.0), 0.30 + 0.45 * p.pick(at, 4.0), 0.42 + 0.16 * p.pick(at, 5.0), 0.0)
	var turn := Basis(Vector3.UP, deg_to_rad(yaw)) * Basis(Vector3.RIGHT, deg_to_rad(tilt)) * Basis.from_scale(Vector3.ONE * scale)
	for one: String in [mesh, mesh + "_marks"]:
		if p._meshes.has(one):
			if not p._batches.has(one):
				p._batches[one] = []
			p._batches[one].append([Transform3D(turn, at), data])


## 起伏のある砂浜。height(x, z) = 高さ。区域の地面の代わり。
func sand(area: Rect2, height: Callable, step: float = 1.0) -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var nx: int = int(area.size.x / step)
	var nz: int = int(area.size.y / step)
	for j: int in nz + 1:
		for i: int in nx + 1:
			var x: float = area.position.x + i * step
			var z: float = area.position.y + j * step
			var y: float = height.call(x, z)
			tool.set_color(Color(1.0, 0.75, 0.10, 0.0))
			tool.set_uv(Vector2(0, 0))
			tool.set_uv2(Vector2(3, 2))
			tool.set_normal(Vector3(height.call(x - 0.2, z) - height.call(x + 0.2, z), 0.4, height.call(x, z - 0.2) - height.call(x, z + 0.2)).normalized())
			tool.set_tangent(Plane(1, 0, 0, 1))
			tool.add_vertex(Vector3(x, y, z))
	for j: int in nz:
		for i: int in nx:
			var a: int = j * (nx + 1) + i
			for k: int in [a, a + 1, a + nx + 1, a + 1, a + nx + 2, a + nx + 1]:
				tool.add_index(k)
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = load("res://assets/world/shared/kit.tres") as Material
	p.root.add_child(node)


func _graves() -> void:
	p.restart(3.0)
	ground(-16, 16, -16, 12, false)
	# 墓地の置き方の見本: 向きを ±35 度、大きさを 0.85〜1.2 倍、傾きを ±6 度、どれも場所から決める
	for i: int in 30:
		var at := Vector3(-9.0 + (i % 6) * 3.4 + 1.2 * p.pick(Vector3(i, 0, 1), 2.0), 0, -10.0 + (i / 6) * 3.0 + 1.0 * p.pick(Vector3(i, 0, 2), 3.0)).snapped(Vector3.ONE * 0.25)
		grave(at)
	p.flush()
	p.stand(p.hero, Vector3(0.6, 0, 5.4), 0.0)
	p.look(Vector3(0.2, 2.6, 9.4), Vector3(0, 0.7, -3.0))
	p.save(await p.shot(), "graves_30")
	p.look(Vector3(-13.5, 3.4, 4.0), Vector3(0, 0.3, -4.0))
	p.save(await p.shot(), "graves_30_side")
	var cells: Array[Image] = []
	p.restart(3.0)
	ground(-8, 8, -8, 8, false)
	for v: int in 3:
		set_part("grave_a", v, Vector3(-3.0 + v * 1.5, 0, 0))
	for v: int in 2:
		set_part("grave_b", v, Vector3(1.75 + v * 1.75, 0, 0))
	p.flush()
	p.stand(p.hero, Vector3(-4.6, 0, 0.2), 160.0)
	for v: Array in [[Vector3(-0.9, 1.7, 3.6), Vector3(-1.4, 0.7, 0)], [Vector3(2.8, 1.8, 3.4), Vector3(2.5, 0.75, 0)], [Vector3(-3.4, 1.6, -3.4), Vector3(-1.2, 0.7, 0)], [Vector3(4.6, 1.7, -3.2), Vector3(2.0, 0.75, 0)]]:
		p.look(v[0], v[1], 55.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "graves_near")


func grave(at: Vector3) -> void:
	var tall: bool = p.pick(at, 7.0) < 0.30
	var yaw: float = -35.0 + 70.0 * p.pick(at, 2.0) + (180.0 if p.pick(at, 9.0) < 0.25 else 0.0)
	var kind: int = int(p.pick(at, 1.0) * (2 if tall else 3))
	set_part("grave_b" if tall else "grave_a", kind, at, yaw, 0.85 + 0.35 * p.pick(at, 6.0), -5.0 + 10.0 * p.pick(at, 8.0))


func _post() -> void:
	p.restart(0.0)
	_sea()
	ground(-8, 8, -8, 0, false)
	for i: int in 7:
		set_part("post_3", i % 2, Vector3(-4.5 + i * 1.5, -0.5 - 0.25 * (i % 3), 3.0 + 0.25 * (i % 2)), 70.0 * i, 1.0, -4.0 + 3.0 * (i % 3))
	p.flush()
	p.stand(p.hero, Vector3(-0.7, 0, 0.6), 150.0)
	p.look(Vector3(2.6, 1.9, 7.6), Vector3(0.2, 0.9, 2.0), 55.0)
	p.save(await p.shot(), "posts")


func _net() -> void:
	p.restart(3.0)
	ground(-8, 8, -8, 8, false)
	set_part("net_rack", 0, Vector3(-2.0, 0, 0), 12.0)
	set_part("net_rack", 1, Vector3(2.0, 0, 0.5), -14.0)
	p.flush()
	p.stand(p.hero, Vector3(0, 0, 1.6), 150.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(0.4, 2.1, 6.0), Vector3(0, 1.1, 0)], [Vector3(3.6, 1.6, 3.6), Vector3(1.8, 1.2, 0.3)], [Vector3(-3.4, 1.6, 3.2), Vector3(-2.0, 1.2, 0)], [Vector3(-3.0, 2.2, -5.0), Vector3(0, 1.1, 0)]]:
		p.look(v[0], v[1], 55.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "nets")


# --- 舟 -----------------------------------------------------------------------

func _boats() -> void:
	p.restart(3.0)
	sand(Rect2(-14, -14, 28, 28), func(x: float, z: float) -> float: return 0.06 * sin(x * 0.9 + z * 0.4) + 0.05 * sin(z * 1.3))
	set_part("boat_a", 0, Vector3(-2.75, 0, 0), 25.0)
	set_part("boat_a", 1, Vector3(1.0, 0, 0.5), -30.0)
	set_part("boat_a", 1, Vector3(4.0, 0, -1.5), 160.0)
	set_part("boat_a", 0, Vector3(-0.5, 1.0, -4.5), 12.0, 1.0, -78.0)       # 立てて砂に刺した舟
	set_part("boat_a", 0, Vector3(2.5, 0.75, -5.5), -170.0, 1.0, -84.0)
	set_part("boat_a", 0, Vector3(5.0, 1.0, -5.0), 28.0, 0.95, -74.0)
	p.flush()
	p.stand(p.hero, Vector3(-0.6, 0, 1.8), 10.0)
	p.look(Vector3(-1.4, 2.4, 7.2), Vector3(0.6, 0.8, -1.5))
	p.save(await p.shot(), "boats")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-5.0, 1.9, 3.2), Vector3(-2.6, 0.4, 0)], [Vector3(-1.6, 2.4, -2.2), Vector3(-2.9, 0.3, 0.2)], [Vector3(2.6, 1.7, 4.0), Vector3(1.0, 0.4, 0.4)], [Vector3(0.2, 1.8, -0.6), Vector3(1.4, 1.1, -5.0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "boats_near")


func _wreck() -> void:
	p.restart(0.35)
	_sea()
	sand(Rect2(-30, -30, 60, 44), func(x: float, z: float) -> float: return -0.9 * smoothstep(6.0, 12.0, z) + 0.07 * sin(x * 0.7 + z * 0.5) + 0.05 * sin(z * 1.1))
	set_part("wreck_12", 0, Vector3(-3.0, 0, 0), 70.0)
	set_part("wreck_12", 1, Vector3(10.0, 0, 3.0), -65.0)
	p.flush()
	p.stand(p.hero, Vector3(0.6, 0, 9.0), 20.0)
	p.look(Vector3(1.0, 2.4, 13.4), Vector3(0.4, 2.0, 0))
	p.save(await p.shot(), "wreck")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-13.0, 2.4, 6.5), Vector3(-3.0, 1.9, 0)], [Vector3(5.5, 2.2, -8.5), Vector3(-2.4, 1.9, 0)], [Vector3(-9.5, 2.0, -8.0), Vector3(-3.0, 1.9, 0)], [Vector3(15.5, 2.2, 9.5), Vector3(9.5, 1.0, 3.0)]]:
		p.look(v[0], v[1], 60.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "wreck_near")


# --- 桟橋・水道橋・小屋 ----------------------------------------------------------------

func _pier() -> void:
	p.restart(0.0)
	_sea()
	for i: int in 6:                                      # 縦に 4 枚、先で横へ 2 枚
		var at := Vector3(0, 0, 8.0 - i * 4.0) if i < 4 else Vector3(4.0 * (i - 3), 0, -4.0)
		set_part("pier_4", i % 3, at, 180.0 * (i % 2))
	for z: int in range(-6, 11, 4):
		set_part("post_3", absi(z / 4) % 2, Vector3(-2.25, -1.75, z), 40.0 * z)
		if z > -2:
			set_part("post_3", absi(z / 4 + 1) % 2, Vector3(2.25, -2.0, z + 1.0), 75.0 * z)
	set_part("boat_a", 0, Vector3(4.25, -0.4, 3.0), 14.0)
	p.flush()
	p.stand(p.hero, Vector3(0.3, 0, 4.4), -6.0)
	p.look(Vector3(0.6, 2.45, 8.6), Vector3(0.6, 0.6, -2.0))
	p.save(await p.shot(), "pier_6")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-1.0, 2.2, 6.4), Vector3(0.2, 0, 3.4)], [Vector3(6.4, 0.9, 7.6), Vector3(0.6, 0.2, 1.0)], [Vector3(-0.8, 3.6, 2.6), Vector3(0.4, 0, -1.4)], [Vector3(-5.4, 0.7, 4.0), Vector3(0, -0.1, 0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "pier_near")


func _aqueduct() -> void:
	p.restart(0.0)
	ground(-24, 24, -12, 28, false)
	for i: int in 5:
		set_part("aqueduct_8", 1 if i == 2 else 0, Vector3(-16.0 + i * 8.0, 0, 0))
	p.flush()
	p.stand(p.hero, Vector3(1.4, 0, 12.0), 0.0)
	p.look(Vector3(2.2, 2.45, 16.4), Vector3(-1.0, 4.6, 0))
	p.save(await p.shot(), "aqueduct")
	var cells: Array[Image] = []
	p.stand(p.hero, Vector3(4.4, 9, 0.2), 90.0)
	for v: Array in [[Vector3(8.8, 11.45, 0.4), Vector3(0, 9.6, 0)], [Vector3(-4.0, 11.6, 5.6), Vector3(0.4, 9.2, 0.6)], [Vector3(-2.6, 1.9, 4.4), Vector3(1.2, 5.4, -1.6)], [Vector3(14.5, 3.2, 9.5), Vector3(1.0, 6.2, 0)]]:
		p.look(v[0], v[1], 62.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "aqueduct_near")


## 小屋。open = 戸の角度の割合 0〜1。
func hut(variant: int, at: Vector3, yaw: float, open: float) -> Node3D:
	var letter: String = "ab"[variant]
	var node := place("hut_8", at, yaw, [letter, "door"])
	(node.find_child("hut_8_door", true, false) as Node3D).rotation_degrees.y = float(p.table["hut_8"]["doors"][0]["open_degrees"]) * open
	return node


func _hut() -> void:
	p.restart(3.0)
	sand(Rect2(-16, -14, 32, 30), func(x: float, z: float) -> float: return 0.03 * sin(x * 0.9 + z * 0.4))
	hut(0, Vector3(-5.5, 0, 0), 14.0, 0.75)
	hut(1, Vector3(6.0, 0, -1.5), -16.0, 0.03)
	set_part("net_rack", 1, Vector3(-0.5, 0, 1.5), 20.0)
	p.flush()
	p.stand(p.hero, Vector3(-3.2, 0, 4.6), 10.0)
	p.look(Vector3(-1.0, 2.5, 10.4), Vector3(-0.4, 1.7, 0))
	p.save(await p.shot(), "huts")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-5.6, 2.1, 6.6), Vector3(-5.2, 1.8, 0)], [Vector3(-12.0, 3.4, -5.4), Vector3(-5.5, 2.0, 0)], [Vector3(1.4, 2.2, 5.0), Vector3(6.0, 1.9, -1.0)], [Vector3(-5.4, 1.6, 0.4), Vector3(-7.6, 1.8, -1.6)]]:
		p.look(v[0], v[1], 62.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "huts_near")


# --- 大扉 ----------------------------------------------------------------------

## lit = 灯した印 ("a"・"ab"・"abc")。open = 開き 0〜1。
func gate(at: Vector3, lit: String, open: float) -> Node3D:
	var node := place("great_gate_6", at)
	var note: Dictionary = p.table["great_gate_6"]
	for key: String in note["marks"]:
		var on: bool = lit.length() == 3 if key == "seam" else lit.contains(key)
		for mesh_name: String in note["marks"][key]["nodes"]:
			if on:
				(node.find_child(mesh_name, true, false) as MeshInstance3D).set_surface_override_material(0, _glow_marks)
		if on and open == 0.0:
			light(note["marks"][key]["light"], at)
	for door: Dictionary in note["doors"]:
		(node.find_child(door["node"], true, false) as Node3D).rotation_degrees.y = door["open_degrees"] * open
	return node


func _gate() -> void:
	var cells: Array[Image] = []
	for state: Array in [["", 0.0], ["a", 0.0], ["ab", 0.0], ["abc", 0.0], ["abc", 0.35], ["abc", 1.0]]:
		p.restart(3.0)
		ground(-12, 12, -20, 16, false)
		for x: int in [-10, -6, 6, 10]:
			p.put("wall_4h", Vector3(x, 0, 0), 0.0, absi(x) / 5 - 1)
		for i: int in 3:
			set_part("aqueduct_8", 1 if i == 1 else 0, Vector3(-8.0 + i * 8.0, -3, -2))
		p.flush()
		place("far_tower", Vector3(0, -7, -190), 0.0, ["a"])
		gate(Vector3.ZERO, state[0], state[1])
		p.stand(p.hero, Vector3(0.9, 0, 7.4), 0.0)
		p.look(Vector3(1.2, 2.45, 11.8), Vector3(0, 3.0, 0))
		if state[1] == 0.0 and state[0] in ["", "abc"]:
			p.save(await p.shot(), "gate_dark" if state[0] == "" else "gate_lit")
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "gate_states")
	cells.clear()
	p.restart(3.0)
	ground(-12, 12, -20, 16, false)
	p.flush()
	gate(Vector3.ZERO, "a", 0.0)
	p.stand(p.hero, Vector3(-0.2, 0, 2.6), 0.0)
	for v: Array in [[Vector3(-3.6, 2.0, 4.0), Vector3(-0.8, 1.9, 0)], [Vector3(1.6, 1.2, 3.0), Vector3(0.2, 3.4, 0)], [Vector3(3.4, 2.2, 4.4), Vector3(1.6, 1.6, 0)], [Vector3(-4.0, 2.4, -7.0), Vector3(0, 2.4, 0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "gate_near")


# --- 浜の一角 --------------------------------------------------------------------

## 区域 A の浜 (world.md 3 章の A-b・A-c) の座標。北の崖の上 (y 3) が拠点、南が海。難破船は、見えるように陸へ寄せてある。
func _beach_ground(x: float, z: float) -> float:
	var sea: float = smoothstep(82.0, 92.0, z)
	return -1.3 * sea + (1.0 - sea) * (0.06 * sin(x * 0.8 + z * 0.35) + 0.05 * sin(z * 0.9 - x * 0.3)) + 0.5 * smoothstep(63.0, 59.0, z)


func _build_beach() -> void:
	p.restart(0.0)
	_sea()
	sand(Rect2(-72, 57, 68, 42), _beach_ground)
	# 崖: 岩を 2 段に重ね、上に拠点の縁の壁と墓地の石垣
	var i: int = 0
	for x: float in range(-70, 2, 4):
		var r: float = p.pick(Vector3(x, 0, 0), 2.0)
		var node := place("rock_4", Vector3(x, -0.6 + 0.4 * r, 57.5 - 1.5 * r), 40.0 + 300.0 * r, [["a", "b", "a"][i % 3]], 1.25 + 0.5 * p.pick(Vector3(x, 0, 1), 3.0))
		node.position.y -= 0.2
		i += 1
	for x: int in range(-70, 18, 4):
		for z: int in range(14, 55, 4):
			if x < -50 or z < 50:
				p.put("floor_4", Vector3(x, 3, z))
		if x < -16 or x > -10:
			p.put("parapet_2", Vector3(x - 1, 3, 52.0 if x < -50 else 48.0), 0.0, 0)
			p.put("parapet_2", Vector3(x + 1, 3, 52.0 if x < -50 else 48.0), 0.0, [0, 0, 2, 1][absi(x / 4) % 4])
			p.put("wall_4", Vector3(x, 0, 52.25 if x < -50 else 48.25), 0.0)
	for x: int in [-14, -12]:                                  # 石段 A-d
		p.put("stair_2", Vector3(x, 0, 51), 0.0, 0 if x == -14 else 1)
	hut(0, Vector3(-22, 3, 40), 12.0, 0.7)
	set_part("net_rack", 1, Vector3(-28.5, 3, 43), 8.0)
	rest_bell(Vector3(-6, 3, 36), true, 0.0)
	for i2: int in 6:
		set_part("aqueduct_8", 1 if i2 == 3 else 0, Vector3(-24.0 + i2 * 8.0, 0, -2))
	place("far_tower", TOWER, 0.0, ["a"])
	place("far_tower", Vector3(25, 0, -13), 0.0, ["b"])
	# 難破船と、折れて流れ着いた半分
	set_part("wreck_12", 0, Vector3(-27, -0.15, 70), 62.0)
	set_part("wreck_12", 1, Vector3(-58, -0.45, 84), 118.0)
	# 舟の墓場: 立てた舟と伏せた舟
	for q: Array in [[-17.0, 63.0, 14.0, -80.0], [-14.25, 65.5, -12.0, -76.0], [-19.5, 66.0, 40.0, -84.0], [-11.0, 62.5, 160.0, -82.0]]:
		set_part("boat_a", 0, Vector3(q[0], 0.9, q[1]), q[2], 1.0, q[3])
	for q: Array in [[-15.5, 70.0, 35.0], [-11.0, 68.5, -25.0], [-39.0, 80.5, 75.0]]:
		set_part("boat_a", 1, Vector3(q[0], 0, q[1]), q[2])
	# 浜の墓: 崖の下から波打ち際へ、海を向いて並ぶ
	for k: int in 26:
		var at := Vector3(-54.0 + (k % 7) * 2.75 + 1.4 * p.pick(Vector3(k, 0, 1), 2.0), 0, 62.0 + (k / 7) * 3.0 + 1.6 * p.pick(Vector3(k, 0, 2), 3.0)).snapped(Vector3.ONE * 0.25)
		at.y = _beach_ground(at.x, at.z) - 0.04
		if at.x < -36.0 and absf(at.x + 43.5) > 1.5:
			grave(at)
	# 桟橋: 浜から海へ
	for k: int in 5:
		set_part("pier_4", k % 3, Vector3(-44, 0.3, 82.0 + k * 4.0), 180.0 * (k % 2))
	for k: int in 5:
		if k != 2:
			set_part("post_3", k % 2, Vector3(-46.25, -1.5 - 0.1 * (k % 3), 83.0 + k * 4.0), 50.0 * k, 1.0, 3.0 * (k % 2))
		if k != 1:
			set_part("post_3", (k + 1) % 2, Vector3(-41.75, -1.75 + 0.2 * (k % 3), 82.0 + k * 4.0), 80.0 * k, 1.0, -4.0 * (k % 2))
	set_part("boat_a", 0, Vector3(-39.5, -0.38, 91.0), -160.0)
	set_part("post_3", 1, Vector3(-37.0, -1.0, 79.5), 200.0, 1.0, 9.0)
	for q: Array in [[-50.0, 79.0, 1.2, 0.0], [-33.0, 85.5, 1.5, 90.0], [-23.0, 82.0, 1.8, 200.0], [-64.0, 74.0, 1.7, 30.0]]:
		place("rock_4", Vector3(q[0], -0.7, q[1]), q[3], ["c" if q[2] < 1.6 else "a"], q[2])
	p.flush()


func _beach() -> void:
	_build_beach()
	for v: Array in [
			# [名前, カメラ, 見る点, 主人公の位置, 向き]
			["beach_pier", Vector3(-43.2, 2.9, 99.6), Vector3(-37.0, 3.6, 60.0), Vector3(-43.8, 0.3, 95.2), -10.0],
			["beach_wreck", Vector3(-41.6, 2.4, 78.6), Vector3(-24.0, 3.1, 58.0), Vector3(-39.2, 0, 75.6), -42.0],
			["beach_boats", Vector3(-19.8, 2.4, 77.6), Vector3(-12.6, 2.7, 56.0), Vector3(-18.0, 0, 73.6), -16.0],
			["beach_graves", Vector3(-55.5, 2.4, 77.8), Vector3(-42.0, 1.9, 60.0), Vector3(-52.9, 0, 74.4), -36.0],
			["beach_sea", Vector3(-48.6, 2.5, 62.2), Vector3(-41.0, 0.8, 84.0), Vector3(-47.0, 0, 66.4), 200.0]]:
		p.stand(p.hero, v[3], v[4])
		p.look(v[1], v[2])
		p.save(await p.shot(), v[0])


# --- 当たりの形 -------------------------------------------------------------------

## parts.json の当たりを線で重ねる。緑 = レイヤー 1 (カメラも遮る)、黄 = レイヤー 2 (体だけ)。
func hits(part: String, at: Vector3, mesh: String) -> void:
	for row: Dictionary in p.table[part]["collision"]:
		if row.has("only_for") and not (row["only_for"] as Array).has(mesh) or (row.get("not_for", []) as Array).has(mesh):
			continue
		var shape: Shape3D
		match str(row["shape"]):
			"box":
				shape = BoxShape3D.new()
				(shape as BoxShape3D).size = _vec(row["size"])
			"cylinder":
				shape = CylinderShape3D.new()
				(shape as CylinderShape3D).radius = row["radius"]
				(shape as CylinderShape3D).height = row["height"]
			"hull":
				shape = ConvexPolygonShape3D.new()
				var points: PackedVector3Array = []
				for q: Array in row["points"]:
					points.append(_vec(q))
				(shape as ConvexPolygonShape3D).points = points
		var line := MeshInstance3D.new()
		line.mesh = shape.get_debug_mesh()
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color.GREEN if (row["layers"] as Array).has(1.0) else Color.YELLOW
		mat.albedo_color.a = 0.35
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.no_depth_test = true
		line.material_override = mat
		var home := Vector3.ZERO
		for door: Dictionary in p.table[part].get("doors", []):
			if door["node"] == row.get("follows", ""):
				home = _vec(door["axis"])
		line.position = at + home + _vec(row.get("at", [0, 0, 0]))
		p.root.add_child(line)


static func _vec(v: Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])


func _hits() -> void:
	var cells: Array[Image] = []
	for one: Array in [["wreck_12_a", 13.0], ["wreck_12_b", 11.0], ["hut_8_a", 11.0], ["aqueduct_8_b", 15.0], ["great_gate_6_frame", 12.0], ["boat_a_b", 6.0], ["grave_a_c", 3.4], ["net_rack_a", 5.5]]:
		var mesh: String = one[0]
		var part: String = p.table.keys().filter(func(n: String) -> bool: return mesh.begins_with(n + "_"))[0]
		p.restart(3.0)
		ground(-8, 8, -8, 8, false)
		p.flush()
		if part == "great_gate_6":
			place(part, Vector3.ZERO)
		elif part == "hut_8":
			hut(0, Vector3.ZERO, 0.0, 0.0)
		else:
			set_part(part, "abc".find(mesh.right(1)), Vector3.ZERO)
			p.flush()
		hits(part, Vector3.ZERO, mesh)
		var far: float = one[1]
		p.look(Vector3(far * 0.62, far * 0.34 + 0.8, far * 0.72), Vector3(0, far * 0.14, 0), 58.0)
		cells.append(await p.shot(Vector2i(800, 500)))
	p.save_sheet(cells, 2, "hits")
