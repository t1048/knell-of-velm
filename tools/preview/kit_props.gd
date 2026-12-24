extends RefCounted
## kit_preview.gd の --shots=props で撮る場面: 仕掛け・自然・遠景の部品 10 (KIT-1b)。
## --views= で選ぶ: rest,rest_near,rest_use,toll,toll_marks,lift,rubble,rock,fog,echo,far,corner

const KIT_FAR: String = "res://assets/world/shared/kit_far.tres"

var p: Node3D          # kit_preview.gd
var _glow_marks: ShaderMaterial


func _init(preview: Node3D) -> void:
	p = preview
	_glow_marks = (load("res://assets/world/shared/kit_marks.tres") as ShaderMaterial).duplicate()
	_glow_marks.set_shader_parameter("glow", 1.6)


func shoot(only: PackedStringArray) -> void:
	for view: String in ["rest", "rest_near", "rest_use", "toll", "toll_marks", "lift", "rubble", "rock", "fog", "echo", "far", "corner"]:
		if only.is_empty() or only.has(view):
			p.suns[0].visible = true
			p.environment.fog_enabled = true
			p.hero.visible = false
			p.folk.visible = false
			await call("_" + view)


## .glb の場面をそのまま置く。only = 見せるメッシュの名前の終わり (書かなければ全部)。
func place(part: String, at: Vector3, yaw: float = 0.0, only: PackedStringArray = [], scale: float = 1.0) -> Node3D:
	var node := (load(str(p.table[part]["scene"])) as PackedScene).instantiate() as Node3D
	p.root.add_child(node)
	node.position = at
	node.rotation_degrees.y = yaw
	node.scale = Vector3.ONE * scale
	if not only.is_empty():
		for mesh: Node in node.find_children("*", "MeshInstance3D", true, false):
			(mesh as MeshInstance3D).visible = only.has(str(mesh.name).trim_prefix(part + "_"))
	return node


func light(note: Dictionary, at: Vector3) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	var o: Array = note["at"]
	lamp.position = at + Vector3(o[0], o[1], o[2])
	lamp.light_color = Color(str(note["color"]))
	lamp.light_energy = note["energy"]
	lamp.omni_range = note["range"]
	lamp.shadow_enabled = note["shadow"]
	p.root.add_child(lamp)
	return lamp


func rest_bell(at: Vector3, lit: bool, yaw: float = 0.0) -> Node3D:
	var node := place("rest_bell", at, yaw)
	var state: Dictionary = p.table["rest_bell"]["states"]["lit" if lit else "asleep"]
	for mesh_name: String in state["hide"]:
		(node.find_child(mesh_name, true, false) as Node3D).visible = false
	if lit:
		light(p.table["rest_bell"]["light"], at)
	return node


func toll_bell(at: Vector3, mark: String, rung: bool, yaw: float = 0.0) -> Node3D:
	var node := place("toll_bell", at, yaw)
	for v: String in ["a", "b", "c"]:
		(node.find_child("toll_bell_mark_" + v, true, false) as Node3D).visible = v == mark
	if rung:
		for mesh_name: String in p.table["toll_bell"]["glow_nodes"]:
			(node.find_child(mesh_name, true, false) as MeshInstance3D).set_surface_override_material(0, _glow_marks)
		light(p.table["toll_bell"]["light"], at)
	return node


func ground(x0: int, x1: int, z0: int, z1: int, wall: bool = true) -> void:
	for x: int in range(x0, x1 + 1, 4):
		for z: int in range(z0, z1 + 1, 4):
			p.put("floor_4", Vector3(x, 0, z))
		if wall:
			p.put("wall_4h" if absi(x) > 5 else "wall_4", Vector3(x, 0, z0 - 2.25))


# --- 灯鐘 ---------------------------------------------------------------------

func _rest() -> void:
	for lit: bool in [true, false]:
		p.restart(3.0)
		ground(-12, 12, -8, 48)
		for z: int in [4, 16, 28]:
			p.put("wall_broken_4", Vector3(-10, 0, z), 90.0)
			p.put("wall_4", Vector3(12, 0, z + 4), -90.0)
		p.flush()
		rest_bell(Vector3(0, 0, -2), lit)
		for d: float in [5.0, 15.0, 40.0]:
			p.stand(p.hero, Vector3(0.9, 0, -2 + d - 1.6), 4.0)
			p.look(Vector3(0.9 if d > 6 else 2.0, 2.3, -2 + d + (0.0 if d < 6 else 2.0)), Vector3(0.0, 1.5, -2))
			p.save(await p.shot(), "rest_%s_%02d" % ["lit" if lit else "asleep", int(d)])


func _rest_near() -> void:
	var cells: Array[Image] = []
	for lit: bool in [true, false]:
		p.restart(3.0)
		ground(-8, 8, -8, 8)
		p.flush()
		rest_bell(Vector3.ZERO, lit)
		for v: Array in [[Vector3(1.5, 1.55, 2.6), Vector3(0, 1.62, 0)], [Vector3(-0.5, 0.9, 2.3), Vector3(0, 1.45, 0)], [Vector3(-3.2, 2.4, -2.2), Vector3(0, 1.5, 0)], [Vector3(0.6, 3.0, 3.2), Vector3(0, 0.6, 0.7)]]:
			p.look(v[0], v[1])
			cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "rest_near")


func _rest_use() -> void:
	p.restart(3.0)
	ground(-8, 8, -8, 8)
	p.flush()
	rest_bell(Vector3.ZERO, true)
	var cells: Array[Image] = []
	for mark: String in ["strike", "kneel"]:
		var at: Array = p.table["rest_bell"]["markers"][mark]["at"]
		p.stand(p.hero, Vector3(at[0], at[1], at[2]), 0.0)
		for from: Vector3 in [Vector3(4.2, 1.9, 1.4), Vector3(1.4, 2.6, 5.0)]:
			p.look(from, Vector3(0, 1.35, 0.6))
			cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "rest_use")


# --- 打ち直す鐘 ------------------------------------------------------------------

func _toll() -> void:
	var cells: Array[Image] = []
	for rung: bool in [false, true]:
		p.restart(3.0)
		ground(-12, 12, -8, 16)
		p.flush()
		toll_bell(Vector3(0, 0, 0), "a", rung)
		var at: Array = p.table["toll_bell"]["markers"]["strike"]["at"]
		p.stand(p.hero, Vector3(at[0], at[1], at[2]), 0.0)
		for v: Array in [[Vector3(4.6, 2.3, 6.4), Vector3(0, 2.0, 0.2)], [Vector3(-6.5, 1.9, 1.2), Vector3(0, 2.0, 0.6)], [Vector3(1.6, 1.6, 2.7), Vector3(0.3, 1.9, 0)], [Vector3(1.0, 2.45, 16), Vector3(0, 2.0, 0)]]:
			p.look(v[0], v[1])
			cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "toll")


func _toll_marks() -> void:
	p.restart(3.0)
	ground(-12, 12, -8, 12)
	p.flush()
	for i: int in 3:
		toll_bell(Vector3(-5.0 + i * 5.0, 0, -2), ["a", "b", "c"][i], i == 1)
	rest_bell(Vector3(8.6, 0, -1), true)
	p.stand(p.hero, Vector3(-2.4, 0, 2.6), 0.0)
	p.look(Vector3(1.2, 2.3, 8.6), Vector3(1.4, 1.9, -2))
	p.save(await p.shot(), "toll_marks")


# --- 昇降機と鎖 -------------------------------------------------------------------

func lift(at: Vector3, open: bool) -> void:
	var r: float = p.table["lift_6"]["rail_line"]
	place("lift_6", at, 0.0, ["deck"])
	for side: int in 4:
		var yaw: float = side * 90.0
		var out := Vector3(0, 0, 1).rotated(Vector3.UP, deg_to_rad(yaw))
		var along := Vector3(1, 0, 0).rotated(Vector3.UP, deg_to_rad(yaw))
		if side == 0:
			for s: int in [-1, 1]:
				place("lift_6", at + out * r + along * 2.0 * s, yaw, ["rail_2"])
			place("lift_6", at + out * r, yaw, ["jamb"])
			place("lift_6", at + out * r + (Vector3(0, -1.14, 0) if open else Vector3.ZERO), yaw, ["gate"])
		else:
			for s: int in [-1, 0, 1]:
				place("lift_6", at + out * r + along * 2.0 * s, yaw, ["rail_2"])
	place("lift_6", at + Vector3(1.7, 0, 1.9), 0.0, ["lever_base", "lever"])
	for c: Array in p.table["lift_6"]["chain_at"]:
		place("chain_4", at + Vector3(c[0], c[1], c[2]))


func _lift() -> void:
	p.restart(3.0)
	for x: int in range(-12, 13, 4):
		p.put("floor_4", Vector3(x, 0, 6))
		p.put("floor_4", Vector3(x, 0, 10))
	p.flush()
	lift(Vector3(0, 0, 0.97), true)
	var cells: Array[Image] = []
	p.stand(p.hero, Vector3(-0.6, 0, 1.0), 20.0)
	for v: Array in [[Vector3(4.5, 3.0, 8.5), Vector3(0, 0.8, 0.8)], [Vector3(0.9, 2.3, 4.6), Vector3(0.6, 0.8, -0.4)], [Vector3(3.3, 1.6, 4.2), Vector3(1.6, 0.6, 2.6)], [Vector3(-6.0, -2.8, -7.5), Vector3(0, 0.2, 0.5)]]:
		p.look(v[0], v[1])
		cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "lift")


# --- 瓦礫と岩 ---------------------------------------------------------------------

func _rubble() -> void:
	p.restart(3.0)
	ground(-12, 12, -8, 12)
	for i: int in 10:
		p.put("rubble_2", Vector3(-8.0 + (i % 5) * 4.0 + (1.2 if i > 4 else 0.0), 0, -4.4 + (i / 5) * 4.6), [0, 140, 75, 250, 200, 310, 35, 180, 95, 280][i], i % 3, 1.0)
	p.flush()
	p.stand(p.hero, Vector3(-1.0, 0, 3.4), 0.0)
	p.look(Vector3(0, 3.4, 8.0), Vector3(0, 0.3, -1.6))
	p.save(await p.shot(), "rubble_10")
	p.look(Vector3(-0.8, 1.6, 3.4), Vector3(0.2, 0.2, 0.2))
	p.hero.visible = false
	p.save(await p.shot(), "rubble_near")


func _rock() -> void:
	p.restart(3.0)
	ground(-20, 20, -12, 12, false)
	for i: int in 10:
		var s: float = [1.0, 1.7, 0.8, 2.2, 1.2, 0.7, 1.0, 1.5, 0.9, 1.3][i]
		place("rock_4", Vector3(-14.0 + (i % 5) * 7.0, -0.1, -10.0 + (i / 5) * 9.0), [10, 150, 75, 250, 200, 310, 35, 180, 95, 280][i], [["a", "b", "c"][i % 3]], s)
	p.flush()
	p.stand(p.hero, Vector3(0.6, 0, 5.0), 0.0)
	p.look(Vector3(0, 4.6, 14.0), Vector3(0, 1.0, -4.0), 70.0)
	p.save(await p.shot(), "rock_10")
	var cells: Array[Image] = []
	for v: int in 3:
		p.restart(3.0)
		ground(-8, 8, -8, 8, false)
		p.flush()
		place("rock_4", Vector3.ZERO, 0.0, [["a", "b", "c"][v]])
		p.stand(p.hero, Vector3(-2.9, 0, 1.2), 0.0)
		for side: float in [0.5, -2.2]:
			p.look(Vector3(sin(side) * 7.0, 2.6, cos(side) * 7.0), Vector3(0, 1.1, 0))
			cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "rock_kinds")


# --- 霧の壁と青白い光 ----------------------------------------------------------------

func _fog() -> void:
	p.restart(3.0)
	ground(-8, 8, -16, 12, false)
	p.put("arch_4", Vector3(0, 0, -2), 0.0, 0)
	for x: int in [-5, 5]:
		p.put("wall_4h", Vector3(x, 0, -2), 0.0, 0)
	for x: int in [-8, -4, 0, 4, 8]:
		p.put("wall_4h", Vector3(x, 0, -14), 0.0, 1)
	for x: int in [-3, 3]:
		p.put("pillar_6", Vector3(x, 0, -8), 0.0, 0)
	p.flush()
	var fog := place("fog_gate", Vector3(0, 0, -2), 0.0, ["a"])
	p.stand(p.folk, Vector3(0.9, 0, -8.5), 180.0)
	p.stand(p.hero, Vector3(-0.3, 0, 3.0), 0.0)
	p.look(Vector3(-0.1, 2.45, 7.2), Vector3(0, 1.7, -2))
	p.save(await p.shot(), "fog_front")
	var mesh := fog.find_child("fog_gate_a", true, false) as MeshInstance3D
	var mat := (mesh.mesh.surface_get_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
	mesh.set_surface_override_material(0, mat)
	var cells: Array[Image] = []
	mat.set_shader_parameter("part", 1.0)
	mat.set_shader_parameter("part_at", p.root.position + Vector3(-0.3, 1.0, -1.9))
	p.stand(p.hero, Vector3(-0.3, 0, -1.9), 0.0)
	p.look(Vector3(0.6, 2.2, 2.4), Vector3(-0.2, 1.4, -2))
	cells.append(await p.shot(Vector2i(960, 600)))
	mat.set_shader_parameter("part", 0.0)
	mat.set_shader_parameter("sealed", 1.0)
	p.stand(p.hero, Vector3(0.6, 0, -6.0), 200.0)
	p.look(Vector3(-1.2, 2.2, -9.5), Vector3(0.2, 1.7, -2))
	cells.append(await p.shot(Vector2i(960, 600)))
	mat.set_shader_parameter("sealed", 0.0)
	p.stand(p.hero, Vector3(0.6, 0, 10.0), 0.0)
	p.look(Vector3(1.0, 2.4, 14.0), Vector3(0, 1.9, -2))
	cells.append(await p.shot(Vector2i(960, 600)))
	p.stand(p.hero, Vector3(4.0, 0, 1.0), 60.0)
	p.look(Vector3(5.6, 2.2, 2.6), Vector3(0, 1.6, -2))
	cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "fog_use")


func _echo() -> void:
	var cells: Array[Image] = []
	for dark: bool in [false, true]:
		p.restart(3.0)
		ground(-8, 8, -8, 16)
		p.flush()
		p.suns[0].visible = not dark
		p.suns[1].visible = not dark
		if dark:                                          # 区域 C の光 (art.md 4 章)
			p.environment.ambient_light_energy = 0.30
			p.environment.fog_light_color = Color("#0D151A")
			p.environment.fog_depth_begin = 8.0
			p.environment.fog_depth_end = 40.0
		place("echo_pool", Vector3(-1.4, 0, -2), 0.0, ["a"])
		place("echo_pool", Vector3(1.4, 0, -2), 0.0, ["b"])
		for d: float in [3.2, 15.0]:
			p.stand(p.hero, Vector3(0.0, 0, -2 + d - 3.0 if d > 4.0 else -2.4), 0.0)
			p.look(Vector3(0.6, 2.2, -2 + d), Vector3(0, 0.5, -2))
			cells.append(await p.shot(Vector2i(960, 600)))
	p.save_sheet(cells, 2, "echo")
	p.suns[1].visible = true
	_light_a()


func _light_a() -> void:
	p.environment.ambient_light_energy = 0.55
	p.environment.fog_light_color = Color("#2E434C")
	p.environment.fog_depth_begin = 25.0
	p.environment.fog_depth_end = 110.0


# --- 遠景 -----------------------------------------------------------------------

## 区域の座標のまま置く (world.md 2 章)。TOWER は README 7 章の置き場所。
const TOWER: Vector3 = Vector3(0, -4, -190)


func _far() -> void:
	p.restart(0.0)
	_sea()
	place("far_tower", TOWER, 0.0, ["a"])
	place("far_tower", Vector3(25, 0, -13), 0.0, ["b"])
	place("far_town", Vector3(150, 0, -20), -90.0, ["a"])
	# 拠点 A-e の床と、北の石垣、大扉の前庭
	for x: int in range(-18, 19, 4):
		for z: int in range(14, 47, 4):
			p.put("floor_4", Vector3(x, 3, z))
	for x: int in [-18, -14, -10, -6, 6, 10, 14, 18]:
		p.put("wall_4h", Vector3(x, 3, 11.75))
	p.put("arch_4", Vector3(0, 3, 11.75), 0.0, 0)
	p.flush()
	rest_bell(Vector3(-2, 3, 28), true)
	p.stand(p.hero, Vector3(1.0, 3, 38.0), 0.0)
	p.look(Vector3(1.4, 5.45, 42.2), Vector3(0.4, 6.6, 28.0))
	p.save(await p.shot(), "far_a_base")
	for x: int in range(-52, -20, 4):                    # 浜 A-b
		for z: int in range(62, 84, 4):
			p.put("floor_4", Vector3(x, 0, z))
	p.flush()
	p.stand(p.hero, Vector3(-40, 0, 76), -25.0)
	p.look(Vector3(-41.8, 2.45, 79.8), Vector3(-30, 5.6, 50))
	p.save(await p.shot(), "far_a_beach")
	p.stand(p.hero, Vector3(14, 3, 40), -90.0)
	p.look(Vector3(9.8, 5.45, 40), Vector3(30, 5.6, 36))
	p.save(await p.shot(), "far_a_east")
	# 区域 B の屋根 (B-i) から: 大鐘楼と、岸の灯
	p.restart(0.0)
	_sea()
	_light_b()
	var town := place("far_tower", TOWER, 0.0, ["a"])
	var shore := place("far_town", Vector3(6, 0, 30), 90.0, ["b", "b_light"])
	for node: Node3D in [town, shore]:
		for mesh: Node in node.find_children("*", "MeshInstance3D", true, false):
			if not str(mesh.name).ends_with("light"):
				var mat := (load(KIT_FAR) as ShaderMaterial).duplicate() as ShaderMaterial
				mat.set_shader_parameter("haze", Color("#22344A"))
				mat.set_shader_parameter("lit", Color("#3F5570"))
				mat.set_shader_parameter("shade", Color("#111A28"))
				(mesh as MeshInstance3D).set_surface_override_material(0, mat)
	for x: int in range(84, 108, 4):
		for z: int in range(-40, -12, 4):
			p.put("floor_4", Vector3(x, 9, z))
	p.flush()
	p.stand(p.hero, Vector3(95, 9, -25), 28.0)
	p.look(Vector3(97.2, 11.45, -21.4), Vector3(82, 12.4, -48))
	p.save(await p.shot(), "far_b_roof")
	p.stand(p.hero, Vector3(88, 9, -20), 122.0)
	p.look(Vector3(91.6, 11.45, -22.2), Vector3(70, 11.0, -9))
	p.save(await p.shot(), "far_b_shore")
	var sky := p.environment.sky.sky_material as ProceduralSkyMaterial
	sky.sky_top_color = Color("#0C1720")
	sky.sky_horizon_color = Color("#40565E")
	sky.ground_horizon_color = Color("#40565E")
	_light_a()


## 海の代わりの平らな面 (本番の水は区域の担当)。
func _sea() -> void:
	var sea := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(900, 900)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#0E2026")
	mat.roughness = 0.35
	plane.material = mat
	sea.mesh = plane
	sea.position.y = -0.3
	p.root.add_child(sea)


func _light_b() -> void:
	var sky := p.environment.sky.sky_material as ProceduralSkyMaterial
	sky.sky_top_color = Color("#0C1524")
	sky.sky_horizon_color = Color("#33465A")
	sky.ground_horizon_color = Color("#33465A")
	p.environment.fog_light_color = Color("#22344A")
	p.environment.fog_depth_begin = 20.0
	p.environment.fog_depth_end = 80.0


# --- KIT-1a の一角に全部を置く -----------------------------------------------------------

func _corner() -> void:
	p.restart(3.0)
	preload("res://tools/preview/kit_corner.gd").new(p).build()
	p.flush()
	place("far_tower", Vector3(-30, -7, -190), 0.0, ["a"])
	rest_bell(Vector3(-5.2, 0, 1.6), true, 20.0)
	toll_bell(Vector3(3.6, 0, 4.4), "b", false, -20.0)
	place("fog_gate", Vector3(0, 0, -6), 0.0, ["a"])
	place("rubble_2", Vector3(-9.6, 0, 8.4), 30.0, ["a"])
	place("rubble_2", Vector3(6.9, 0, -4.4), 110.0, ["b"])
	place("rubble_2", Vector3(-7.4, 0, -4.2), 200.0, ["c"])
	place("rock_4", Vector3(-15.5, -1.2, -2), 40.0, ["b"], 1.6)
	place("rock_4", Vector3(-14.5, -1.0, 9.5), 200.0, ["a"], 1.2)
	place("rock_4", Vector3(16.5, -1.5, 4), 100.0, ["c"], 2.0)
	place("echo_pool", Vector3(-0.8, 0, 5.4), 0.0, ["a"])
	place("echo_pool", Vector3(-8.2, 0, -2.6), 0.0, ["b"])
	place("chain_4", Vector3(7.6, 2.4, -5.2))
	p.stand(p.folk, Vector3(20, 0, 20), 0.0)
	p.stand(p.hero, Vector3(-2.2, 0, 7.6), -4.0)
	p.look(Vector3(-1.8, 2.45, 11.8), Vector3(-0.8, 2.1, -4.0))
	p.save(await p.shot(), "corner_all")
	p.stand(p.hero, Vector3(-4.2, 0, 4.6), 20.0)
	p.look(Vector3(-1.0, 2.2, 7.2), Vector3(-6.4, 1.6, 0.4))
	p.save(await p.shot(), "corner_rest")
	p.stand(p.hero, Vector3(1.0, 0, 9.0), -10.0)
	p.look(Vector3(-0.8, 2.6, 12.6), Vector3(4.6, 1.9, 1.0))
	p.save(await p.shot(), "corner_toll")
