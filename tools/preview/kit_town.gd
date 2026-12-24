extends "res://tools/preview/kit_shore.gd"
## kit_preview.gd の --shots=town で撮る場面: 区域 B「沈み街」の部品 11 (KIT-3)。光は art.md 4 章の区域 B。
## --views= で選ぶ: houses,windows,roofs,canal,gate,stalls,forge,cloth,barrels,town_hits と、組んだ 3 か所 street,rooftop,smithy

const TOWN_VIEWS: PackedStringArray = ["houses", "windows", "roofs", "canal", "gate", "stalls", "forge", "cloth", "barrels", "town_hits", "street", "rooftop", "smithy"]
const Measure = preload("res://tools/preview/kit_corner.gd")
const RISE: float = 1.0718        # roof_4 の上の端の高さ
const TIDE: float = 1.35          # 区域 B の潮の線 (1 階の窓の真ん中)
const LETTERS: String = "abcd"


func shoot(only: PackedStringArray) -> void:
	_light_town()
	for view: String in TOWN_VIEWS:
		if only.is_empty() or only.has(view):
			p.hero.visible = false
			p.folk.visible = false
			await call("_" + view)


func _light_town() -> void:
	_light_b()
	var e: Environment = p.environment
	e.ambient_light_color = Color("#8494AC")
	e.ambient_light_energy = 0.50
	e.fog_depth_curve = 1.2
	p.suns[0].light_color = Color("#D6DFE8")
	p.suns[0].light_energy = 1.1
	p.suns[1].light_color = Color("#93A6BE")
	p.suns[1].light_energy = 0.30
	var kit := load("res://assets/world/shared/kit.tres") as ShaderMaterial
	for pair: Array in [["wet", 0.8], ["salt", 0.15], ["moss", 0.5], ["tide_top", TIDE]]:
		kit.set_shader_parameter(pair[0], pair[1])


## 同じ形をまとめて置く。kit_shore.gd と同じ決め方で、形違いを 4 つまで。
func set_part(part: String, variant: int, at: Vector3, yaw: float = 0.0, scale: float = 1.0, tilt: float = 0.0) -> void:
	var mesh: String = part + "_" + LETTERS[variant]
	var data := Color(0.30 + 0.45 * p.pick(at, 3.0), 0.30 + 0.45 * p.pick(at, 4.0), 0.42 + 0.16 * p.pick(at, 5.0), 0.0)
	var turn := Basis(Vector3.UP, deg_to_rad(yaw)) * Basis(Vector3.RIGHT, deg_to_rad(tilt)) * Basis.from_scale(Vector3.ONE * scale)
	for one: String in [mesh, mesh + "_marks"]:
		if p._meshes.has(one):
			if not p._batches.has(one):
				p._batches[one] = []
			p._batches[one].append([Transform3D(turn, at), data])


var _water: StandardMaterial3D


func water(area: Rect2, y: float = -0.3) -> void:
	var node := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = area.size
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(Color("#14303A"), 0.72)
	mat.roughness = 0.12
	mat.normal_enabled = true
	mat.normal_scale = 0.35
	mat.normal_texture = load("res://assets/world/shared/water_normal.png") as Texture2D
	mat.uv1_scale = Vector3(area.size.x / 4.0, area.size.y / 4.0, 1.0)
	_water = mat
	plane.material = mat
	node.mesh = plane
	node.position = Vector3(area.get_center().x, y, area.get_center().y)
	p.root.add_child(node)


func lamp(at: Vector3, color: String, energy: float, reach: float) -> void:
	var one := OmniLight3D.new()
	one.position = at
	one.light_color = Color(color)
	one.light_energy = energy
	one.omni_range = reach
	p.root.add_child(one)


## 家と、その上の屋根。yaw = 通りの向き (家の +Z)。at = 家の原点。屋根は、軒が 2 階の表から 0.5 m 出る。
func house(variant: int, at: Vector3, yaw: float) -> void:
	set_part("house_8", variant, at, yaw)
	var turn := Basis(Vector3.UP, deg_to_rad(yaw))
	var put_at := func(part: String, kind: int, local: Vector3, more: float) -> void:
		set_part(part, kind, at + turn * local, yaw + more)
	if variant < 2:                              # 軒が通りを向く
		for x: float in [-2.0, 2.0]:
			var here: int = int(p.pick(at + turn * Vector3(x, 0, 0), 1.0) * 2.0)
			put_at.call("roof_4", here, Vector3(x, 6, -0.5), 0.0)
			put_at.call("roof_4", 1 - here, Vector3(x, 6, -4.5), 180.0)
			put_at.call("roof_ridge_4", 0, Vector3(x, 6 + RISE, -2.5), 0.0)
	else:                                        # 妻が通りを向く
		for side: float in [-1.0, 1.0]:
			for k: int in 2:
				put_at.call("roof_4", (k + variant + int(side > 0.0)) % 2, Vector3(2.0 * side, 6, -0.5 - 4.0 * k), 90.0 * side)
		put_at.call("roof_ridge_4", 1, Vector3(0, 6 + RISE, -0.5), -90.0)
		put_at.call("roof_ridge_4", 0, Vector3(0, 6 + RISE, -4.5), -90.0)


func _houses() -> void:
	p.restart(0.0)
	ground(-24, 24, -4, 16, false)
	for i: int in 6:
		house([0, 2, 1, 3, 0, 1][i], Vector3(-20.0 + i * 8.0, 0, -6.75), 0.0)
	p.flush()
	p.stand(p.hero, Vector3(-1.0, 0, 5.2), 10.0)
	p.environment.fog_enabled = false
	p.look(Vector3(0, 3.4, 27.0), Vector3(0, 3.0, -6), 44.0)
	p.save(await p.shot(), "houses_6")
	p.environment.fog_enabled = true
	p.look(Vector3(-15, 2.45, 3.6), Vector3(6, 3.6, -5.5), 65.0)
	p.stand(p.hero, Vector3(-11.4, 0, 1.6), -70.0)
	p.save(await p.shot(), "houses_street")
	var cells: Array[Image] = []
	p.hero.visible = false
	for x: float in [-20.0, -4.0, -12.0, 4.0]:
		p.look(Vector3(x + 1.6, 2.9, 3.4), Vector3(x, 3.3, -6), 60.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "houses_near")


func _windows() -> void:
	p.restart(0.0)
	ground(-24, 24, -4, 16, false)
	for i: int in 4:
		house(i, Vector3(-12.0 + i * 8.0, 0, -6.75), 0.0)
	p.flush()
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-5.0, 3.8, -1.6), Vector3(-5.6, 4.3, -6)], [Vector3(13.0, 3.8, -1.6), Vector3(13.6, 4.3, -6)], [Vector3(-7.4, 1.7, -0.6), Vector3(-6.2, 4.2, -6)], [Vector3(-9.6, 1.7, -2.0), Vector3(-11.4, 1.6, -6)]]:
		p.look(v[0], v[1], 55.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "windows")


# --- 屋根 ---------------------------------------------------------------------

## 屋根の区画: 棟が X に沿う。南の軒 z1 から、4 m ずつ上がり下がりする。x は中心の並び。
func roof_field(xs: Array, z1: float, rows: int, y: float, edges: bool) -> void:
	for x: float in xs:
		for k: int in rows:
			var z: float = z1 - 2.0 - 4.0 * k
			var kind: int = int(p.pick(Vector3(x, 0, z), 1.0) * 2.0)
			set_part("roof_4", 2 if edges and k == 0 else kind, Vector3(x, y, z), 0.0 if k % 2 == 0 else 180.0)
			if k % 2 == 0:
				set_part("roof_ridge_4", 0, Vector3(x, y + RISE, z - 2.0), 0.0)
	if edges:
		for k: int in rows:
			for x: float in [xs[0] - 2.0, xs[-1] + 2.0]:
				set_part("roof_ridge_4", 2, Vector3(x, y, z1 - 2.0 - 4.0 * k), 0.0 if k % 2 == 0 else 180.0)


func _roofs() -> void:
	p.restart(6.0)
	roof_field([-6.0, -2.0, 2.0, 6.0], 6.0, 4, 0.0, true)
	set_part("chimney", 0, Vector3(-3.5, 0.45, 4.0), 90.0)
	set_part("chimney", 1, Vector3(4.0, 0.60, -4.5), 0.0)
	set_part("roof_ridge_4", 1, Vector3(6.0, RISE + 0.02, -6.0), 0.0)
	p.flush()
	p.stand(p.hero, Vector3(-0.6, 0.5, 4.2), 20.0)
	p.look(Vector3(1.4, 3.0, 8.6), Vector3(-0.6, 0.7, 0), 65.0)
	p.save(await p.shot(), "roofs")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-1.6, 2.4, 4.6), Vector3(0.4, 0.5, 2.6)], [Vector3(10.4, 2.0, 7.6), Vector3(5.6, 0.5, 3.0)], [Vector3(-6.6, 2.6, 6.4), Vector3(-3.4, 1.7, 3.4)], [Vector3(8.0, -2.2, 10.4), Vector3(3.4, 0.4, 5.0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "roofs_near")


# --- 水路 ---------------------------------------------------------------------

## 水路: X = ±2 が岸、底 y −0.6。z0〜z1 (4 の倍数)。bridge = 橋の z (4 m 幅)。
func canal(z0: int, z1: int, bridges: Array) -> void:
	for z: int in range(z0 + 2, z1, 4):
		p.put("floor_4", Vector3(0, -0.6, z))
		for s: int in [-1, 1]:
			p.put("floor_4", Vector3(4.0 * s, 0, z))
			set_part("canal_4", 1 if (z / 2 + s) % 4 == 0 else 0, Vector3(2.0 * s, 0, z), -90.0 * s)
	for z: float in bridges:
		set_part("bridge_6", 0, Vector3(0, 0, z), 90.0)
	water(Rect2(-2, z0, 4, z1 - z0))


func _canal() -> void:
	p.restart(0.0)
	canal(-12, 12, [-4.0])
	p.flush()
	p.stand(p.hero, Vector3(0.2, -0.6, 4.6), 0.0)
	p.look(Vector3(0.6, 1.85, 8.8), Vector3(0, 0.0, -4))
	p.save(await p.shot(), "canal")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-0.8, 1.1, 5.0), Vector3(2.2, -0.3, 3.0)], [Vector3(4.6, 1.5, 0.6), Vector3(0, -0.2, -3.4)], [Vector3(-0.6, 0.5, 1.4), Vector3(1.0, -0.4, -3.6)], [Vector3(-5.0, 2.6, 3.0), Vector3(-1.4, -0.3, 0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "canal_near")


## 潮門。mark = "a" 岸の鐘・"b" 街の鐘。lit = 印が光る。open = 上がり 0〜1。
func tide_gate(at: Vector3, mark: String, lit: bool, open: float, yaw: float = 0.0) -> Node3D:
	var node := place("tide_gate_4", at, yaw)
	for other: String in ["a", "b"]:
		var mesh := node.find_child("tide_gate_4_mark_" + other, true, false) as MeshInstance3D
		mesh.visible = other == mark
		if lit:
			mesh.set_surface_override_material(0, _glow_marks)
	var note: Dictionary = p.table["tide_gate_4"]
	(node.find_child("tide_gate_4_door", true, false) as Node3D).position.y = note["slides"][0]["open"][1] * open
	if lit and open == 0.0:
		light(note["light"], at)
	return node


func _gate() -> void:
	var cells: Array[Image] = []
	for state: Array in [["b", false, 0.0], ["b", true, 0.0], ["b", true, 1.0], ["a", false, 0.0]]:
		p.restart(0.0)
		ground(-8, 8, -12, 12, false)
		p.put("arch_4", Vector3(0, 0, 0), 0.0, 0)
		for x: int in [-5, 5]:
			p.put("wall_4h", Vector3(x, 0, 0), 0.0, 0)
		p.flush()
		tide_gate(Vector3.ZERO, state[0], state[1], state[2])
		p.stand(p.hero, Vector3(0.9, 0, 5.4), 0.0)
		if state[0] == "a":
			p.hero.visible = false
			p.look(Vector3(-2.6, 2.6, 4.2), Vector3(0, 2.4, 0), 60.0)
		else:
			p.look(Vector3(1.4, 2.45, 9.8), Vector3(0, 3.6, 0), 65.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "tide_gate")


# --- 小物 ----------------------------------------------------------------------

func _stalls() -> void:
	p.restart(0.0)
	ground(-8, 8, -8, 8, false)
	for v: int in 3:
		set_part("stall_3", v, Vector3(-4.5 + v * 4.5, 0, 0), 12.0 - 12.0 * v)
	p.flush()
	p.stand(p.hero, Vector3(-2.2, 0, 1.6), 160.0)
	p.look(Vector3(0, 2.3, 7.4), Vector3(0, 1.0, 0))
	p.save(await p.shot(), "stalls")
	var cells: Array[Image] = []
	p.hero.visible = false
	for v: Array in [[Vector3(-3.4, 1.9, 3.0), Vector3(-4.5, 0.9, 0)], [Vector3(0.6, 1.8, 2.6), Vector3(-0.1, 1.1, 0)], [Vector3(5.6, 1.9, 3.2), Vector3(4.5, 0.7, 0)], [Vector3(0.6, 2.2, -4.0), Vector3(-1.4, 1.0, 0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "stalls_near")


func tolk(at: Vector3, yaw: float) -> void:
	var model := (load("res://assets/characters/tolk/tolk.glb") as PackedScene).instantiate() as Node3D
	p.root.add_child(model)
	model.position = at
	model.rotation_degrees.y = yaw + 180.0
	(model.find_child("Anvil", true, false) as Node3D).visible = false
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("work")
	player.seek(0.6, true)
	player.pause()


## 炉。lit = 熾火と光。
func forge(variant: int, at: Vector3, yaw: float, lit: bool, smith: bool) -> void:
	var node := place("forge_set", at, yaw, [LETTERS[variant], "ember"] if lit else [LETTERS[variant]])
	var turn := Basis(Vector3.UP, deg_to_rad(yaw))
	var note: Dictionary = p.table["forge_set"]
	if lit:
		var ember := node.find_child("forge_set_ember", true, false) as MeshInstance3D
		var mat := (ember.mesh.surface_get_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
		mat.set_shader_parameter("color", Color(str(note["light"]["color"])))
		mat.set_shader_parameter("energy", 0.8)
		ember.set_surface_override_material(0, mat)
		var one := light(note["light"], Vector3.ZERO)
		one.position = at + turn * one.position
	if smith:
		tolk(at + turn * _vec(note["markers"]["tolk"]["at"]), yaw + float(note["markers"]["tolk"]["yaw"]))


func _forge() -> void:
	var cells: Array[Image] = []
	p.restart(0.0)
	ground(-12, 12, -4, 8, true)
	p.flush()
	forge(0, Vector3(-3.0, 0, -4.75), 0.0, true, true)
	forge(1, Vector3(3.5, 0, -4.75), 0.0, false, false)
	for v: Array in [[Vector3(-1.4, 2.1, 0.6), Vector3(-3.0, 1.0, -4.8)], [Vector3(3.2, 2.1, 0.6), Vector3(3.5, 1.0, -4.8)], [Vector3(-2.0, 1.6, -3.0), Vector3(-1.9, 1.15, -5.5)], [Vector3(-1.2, 1.2, -2.6), Vector3(-2.5, 0.7, -4.4)]]:
		p.look(v[0], v[1], 55.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "forge")


func _cloth() -> void:
	p.restart(0.0)
	ground(-8, 8, -8, 8, false)
	for v: int in 3:
		set_part("cloth_2", v, Vector3(-2.75 + v * 2.75, 0.25, 0), 0.0)
	p.flush()
	p.stand(p.hero, Vector3(-1.4, 0, 1.2), 160.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(0.4, 2.0, 5.6), Vector3(0, 1.6, 0)], [Vector3(-2.0, 2.2, -5.0), Vector3(0.6, 1.6, 0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "cloth")


func _barrels() -> void:
	p.restart(0.0)
	ground(-8, 8, -8, 8, false)
	for i: int in 7:
		set_part("barrel", [0, 1, 2, 0, 2, 0, 1][i], Vector3(-2.5 + (i % 4) * 1.25, 0, 0.0 - 1.25 * (i / 4)), 47.0 * i)
	p.flush()
	p.stand(p.hero, Vector3(-3.6, 0, 0.6), 160.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(0.4, 2.0, 3.8), Vector3(-0.8, 0.5, -0.4)], [Vector3(-1.4, 1.8, 1.8), Vector3(-0.8, 0.6, 0)]]:
		p.look(v[0], v[1], 58.0)
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "barrels")


func _town_hits() -> void:
	var cells: Array[Image] = []
	for one: Array in [["house_8_c", 13.0], ["roof_4_a", 7.0], ["roof_ridge_4_a", 5.0], ["roof_ridge_4_c", 6.0], ["canal_4_b", 5.0], ["bridge_6_a", 9.0], ["chimney_a", 5.0], ["stall_3_a", 5.5], ["tide_gate_4_door", 9.0], ["forge_set_a", 6.5], ["barrel_a", 3.0], ["barrel_c", 3.0]]:
		var mesh: String = one[0]
		var part: String = p.table.keys().filter(func(n: String) -> bool: return mesh.begins_with(n + "_"))[0]
		p.restart(0.0)
		if part in ["tide_gate_4", "forge_set"]:
			place(part, Vector3.ZERO, 0.0, ["a"] if part == "forge_set" else ["door", "mark_b"])
		else:
			set_part(part, LETTERS.find(mesh.right(1)), Vector3.ZERO)
			p.flush()
		hits(part, Vector3.ZERO, mesh)
		var far: float = one[1]
		p.look(Vector3(far * 0.62, far * 0.34 + 0.8, far * 0.72), Vector3(0, far * 0.14, 0), 58.0)
		cells.append(await p.shot(Vector2i(640, 400)))
	p.save_sheet(cells, 3, "hits")


# --- 組んだ 3 か所 ----------------------------------------------------------------

func _town_far(tower: Vector3) -> void:
	var node := place("far_tower", tower, 0.0, ["a"])
	for mesh: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mat := (load(KIT_FAR) as ShaderMaterial).duplicate() as ShaderMaterial
		mat.set_shader_parameter("haze", Color("#22344A"))
		mat.set_shader_parameter("lit", Color("#3F5570"))
		mat.set_shader_parameter("shade", Color("#111A28"))
		(mesh as MeshInstance3D).set_surface_override_material(0, mat)


## 主人公が背景に沈まないかの測定 (art.md 2 章。外套と床の ΔE 15 以上、兜の色相 30〜55、暖色の近くは 20〜55)。
func measure(title: String, at: Vector3, yaw: float) -> void:
	var hero_light: OmniLight3D = p.hero.find_children("*", "OmniLight3D", true, false)[0]
	hero_light.position = Vector3(0, 2.7, 0.35)
	p.stand(p.hero, at, yaw)
	var facing := Vector3(0, 0, 1).rotated(Vector3.UP, deg_to_rad(yaw))
	p.look(at + facing * 4.2 + Vector3(0, 2.45, 0), at + Vector3(0, 1.35, 0) - facing)
	Measure.new(p)._report_hero(title, await p.shot(), at, facing)


## 大水路 B-c の見本。水路は Z、両岸に家、北の端に水門。
func _street() -> void:
	p.restart(0.0)
	canal(-28, 20, [-6.0])
	var kinds: Array = [[1, 3, 0, 2, 1, 3], [2, 0, 3, 1, 2, 0]]
	for i: int in 6:
		house(kinds[0][i], Vector3(-6.75, 0, 16.0 - 8.0 * i), 90.0)
		house(kinds[1][i], Vector3(6.75, 0, 16.0 - 8.0 * i), -90.0)
		house(kinds[1][i], Vector3(-18.0, 4.5, 14.0 - 8.0 * i), 90.0)            # 奥の高い段の家
		house(kinds[0][i], Vector3(18.0, 5.25, 18.0 - 8.0 * i), -90.0)
	for q: Array in [[0, -8.5, 6.6, 6.0], [1, -8.0, 6.5, -14.0], [0, 8.25, 6.6, -10.0], [0, -18.75, 10.9, 9.0], [1, -19.0, 10.9, -8.0], [1, 18.75, 11.7, 2.0]]:
		set_part("chimney", q[0], Vector3(q[1], q[2], q[3]), 0.0)
	p.put("arch_4", Vector3(0, -0.5, -28.5), 0.0, 0)
	for x: int in [-5, 5]:
		p.put("wall_4h", Vector3(x, -0.5, -28.5), 0.0, 1)
	for q: Array in [[0, 0, -4.0, 3.5, 90], [0, 2, 4.0, -13.0, -90], [0, 1, 4.0, 10.0, -90]]:
		set_part("stall_3", q[1], Vector3(q[2], 0, q[3]), q[4])
	for q: Array in [[0, -5.25, 6.75], [1, -4.25, 7.0], [0, 5.25, 5.0], [2, 5.0, 2.75], [0, 5.25, 1.75], [1, -5.0, -10.5], [0, -4.25, -11.25]]:
		set_part("barrel", q[0], Vector3(q[1], 0, q[2]), 60.0 * q[2])
	for q: Array in [[0, -4.75, 2.25, 4.0], [1, 4.75, 2.5, -4.0], [2, -4.75, 2.5, -12.0], [0, 4.75, 2.25, -12.0]]:      # 壁から突き出した棒の布
		set_part("cloth_2", q[0], Vector3(q[1], q[2], q[3]), 0.0)
	set_part("boat_a", 0, Vector3(-0.5, -0.4, -13.0), 24.0)
	for z: float in [7.0, -9.0]:
		set_part("post_3", 0, Vector3(-1.5, -1.75, z), 40.0 * z)
	p.flush()
	tide_gate(Vector3(0, -0.5, -28.5), "b", false, 0.0)
	_town_far(Vector3(-18, -4, -190))
	lamp(Vector3(0.6, 1.0, -17.0), "#FF9440", 1.6, 9.0)                    # 灯持ちの火 (区域の担当が置く)
	p.stand(p.folk, Vector3(0.9, -0.6, -9.5), 180.0)
	p.stand(p.hero, Vector3(0.3, -0.6, 12.0), 0.0)
	p.look(Vector3(0.7, 1.85, 16.2), Vector3(-0.2, 2.1, 0))
	p.save(await p.shot(), "scene_canal")
	for color: String in ["#14303A", "#0B1C24", "#071318"]:                 # 水の色の比べ
		_water.albedo_color = Color(Color(color), 0.72)
		await measure("水路の底、水 " + color, Vector3(0.3, -0.6, 12.0), 0.0)
	_water.albedo_color = Color(Color("#14303A"), 0.72)
	await measure("岸の日なた", Vector3(3.0, 0, 14.5), 0.0)
	await measure("岸の日陰", Vector3(-4.4, 0, -2.0), 0.0)
	p.stand(p.hero, Vector3(-3.4, 0, 8.6), -24.0)
	p.look(Vector3(-5.0, 2.45, 12.6), Vector3(1.6, 2.4, -4))
	p.save(await p.shot(), "scene_bank")
	p.stand(p.hero, Vector3(0.2, -0.6, 4.0), 20.0)
	p.look(Vector3(8.2, 9.6, 15.5), Vector3(-5.2, 2.2, -3.0), 65.0)
	p.save(await p.shot(), "scene_vertical")


## 東の屋根 B-i の見本。南と西の縁が落ちる所。
func _rooftop() -> void:
	p.restart(6.0)
	roof_field([-6.0, -2.0, 2.0, 6.0, 10.0], 6.0, 6, 0.0, true)
	roof_field([-26.0, -22.0, -18.0, -14.0], 2.0, 6, -1.5, false)             # 路地の向こうの屋根
	roof_field([18.0, 22.0, 26.0], -2.0, 6, 0.75, false)
	roof_field([-14.0, -10.0, -6.0, -2.0, 2.0, 6.0, 10.0, 14.0], -22.0, 6, 1.5, false)
	for q: Array in [[0, -3.5, 0.45, 3.75, 90], [1, 5.0, 0.60, -5.5, 0], [0, 1.5, 0.3, -11.5, 0], [0, -20, -1.0, -8, 90], [1, 22.0, 1.2, -12.0, 0], [0, -6.0, 2.0, -26.0, 0], [1, 8.0, 2.2, -28.0, 0]]:
		set_part("chimney", q[0], Vector3(q[1], q[2], q[3]), q[4])
	for i: int in 3:                                                           # 路地の向こうの、家の正面
		set_part("house_8", [3, 1, 2][i], Vector3(-10.0 + i * 8.0, -4.5, -21.25), 0.0)
		set_part("house_8", [0, 3, 2][i], Vector3(-13.25, -7.5, -18.0 + i * 8.0), 90.0)
	for q: Array in [[2, -7.5, 1.0, -6.0, 90], [2, 11.0, 1.0, 2.0, 0]]:           # 旗
		set_part("cloth_2", q[0], Vector3(q[1], q[2], q[3]), q[4])
	p.flush()
	water(Rect2(-60, -60, 120, 120), -6.3)
	_town_far(Vector3(-46, -10, -190))
	p.stand(p.folk, Vector3(3.6, 0.55, -8.0), 200.0)
	p.stand(p.hero, Vector3(1.4, 0.55, 4.0), 14.0)
	p.look(Vector3(3.2, 3.0, 7.9), Vector3(-1.6, 1.9, -6))
	p.save(await p.shot(), "scene_roof")
	await measure("屋根", Vector3(1.4, 0.55, 4.0), 90.0)
	p.stand(p.hero, Vector3(-5.6, 0.45, 4.4), 62.0)
	p.look(Vector3(-2.4, 2.85, 7.2), Vector3(-9.6, 0.3, 0.6))
	p.save(await p.shot(), "scene_roof_edge")


## 鋳掛けの工房 B-b の見本。12 × 10 m、天井 3 m。
func _smithy() -> void:
	p.restart(0.0)
	for x: int in [-4, 0, 4]:
		for z: int in [-4, 0, 4]:
			p.put("floor_4", Vector3(x, 0, z))
			p.put("vault_4", Vector3(x, 3.2, z), 90.0 * ((x + z) / 4 % 2))
		p.put("wall_4h", Vector3(x, 0, -6.25), 0.0, 0)
	for z: int in [-4, 0, 4]:
		p.put("wall_4h", Vector3(6.25, 0, z), -90.0, 1)
		if z != 0:
			p.put("wall_4h", Vector3(-6.25, 0, z), 90.0, 0)
	p.put("arch_2", Vector3(-6.25, 0, 0), 90.0, 0)
	p.put("wall_4", Vector3(-6.25, 3, 0), 90.0, 0)
	for x: int in [-6, 6]:
		p.put("pillar_6", Vector3(x, 0, -6), 0.0, 0, 0.7)
	for q: Array in [[0, 4.75, -4.5], [1, 5.25, -3.25], [2, 3.5, -5.0], [0, -5.25, -3.25]]:
		set_part("barrel", q[0], Vector3(q[1], 0, q[2]), 80.0 * q[2])
	set_part("cloth_2", 0, Vector3(5.75, -0.1, 0.5), 90.0, 0.9)
	set_part("stall_3", 1, Vector3(4.5, 0, 3.25), -90.0)
	p.flush()
	forge(0, Vector3(0, 0, -5.0), 0.0, true, true)
	lamp(Vector3(-4.6, 2.1, 0), "#C9D8DE", 1.0, 7.0)
	p.stand(p.hero, Vector3(-0.2, 0, -1.6), -8.0)
	p.look(Vector3(-1.4, 2.25, 2.4), Vector3(0.5, 1.2, -5))
	p.save(await p.shot(), "scene_forge")
	await measure("工房 (炉の近く)", Vector3(-1.2, 0, -1.8), 0.0)
	p.stand(p.hero, Vector3(-3.4, 0, -1.8), -50.0)
	p.look(Vector3(-4.9, 2.2, 1.0), Vector3(0.8, 1.0, -4.8))
	p.save(await p.shot(), "scene_forge_side")
