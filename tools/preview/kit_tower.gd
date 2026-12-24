extends "res://tools/preview/kit_crypt.gd"
## kit_preview.gd の --shots=tower で撮る場面: 区域 D「大鐘楼」の部品 4 (KIT-5)。光は art.md 4 章の区域 D。
## --views= で選ぶ。部品ごと: bell,gears,table,bed,tower_hits。組んだ 3 か所: hall (大鐘の間)・works (歯車の間)・rest (控えの間と寝所)

const TOWER_VIEWS: PackedStringArray = ["bell", "gears", "table", "bed", "tower_hits", "hall", "works", "rest"]
const King = preload("res://tools/preview/oldren_stage.gd")
const WINDOW := "#C9D8DE"
const ECHO := "#A9E4F0"
const BELL_AT := Vector3(0, 9, 0)      # 口の高さ = 床から 9 m


func shoot(only: PackedStringArray) -> void:
	_light_tower()
	for view: String in TOWER_VIEWS:
		if only.is_empty() or only.has(view):
			p.hero.visible = false
			p.folk.visible = false
			p.suns[0].light_energy = 1.4
			await call("_" + view)


func _light_tower() -> void:
	var e: Environment = p.environment
	var sky := e.sky.sky_material as ProceduralSkyMaterial        # 金属は空を映して明るくなる。反射を切ると、鐘も歯車も真っ黒になる
	sky.sky_top_color = Color("#0E1922")
	sky.sky_horizon_color = Color("#5F777E")
	sky.ground_horizon_color = Color("#5F777E")
	sky.ground_bottom_color = Color("#1D252D")
	e.ambient_light_color = Color("#8E979F")
	e.ambient_light_energy = 0.42
	e.tonemap_exposure = 1.15
	e.fog_light_color = Color("#1D252D")
	e.fog_density = 0.95
	e.fog_sky_affect = 0.0
	e.fog_depth_begin = 15.0
	e.fog_depth_end = 60.0
	e.fog_depth_curve = 1.1
	e.glow_enabled = true
	e.glow_intensity = 0.35
	e.glow_hdr_threshold = 1.0
	p.suns[0].light_color = Color("#DFE4E6")
	p.suns[0].sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	p.suns[0].directional_shadow_max_distance = 60.0
	p.suns[1].light_color = Color("#A3AFB8")
	p.suns[1].light_energy = 0.25
	var kit := load("res://assets/world/shared/kit.tres") as ShaderMaterial
	for pair: Array in [["wet", 0.1], ["salt", 0.4], ["moss", 0.15], ["tide_top", -100.0]]:
		kit.set_shader_parameter(pair[0], pair[1])


## 大鐘を .glb の場面のまま置く。swing = 鐘の揺れ、tongue = 舌の揺れ (度。鐘から見て)、glow = 舌の光 0〜1、out = 抜けた楔の数。
func bell(at: Vector3, swing: float = 0.0, tongue: float = 0.0, glow: float = 0.0, out: int = 0, rope: bool = false) -> Node3D:
	var note: Dictionary = p.table["great_bell"]
	var model := (load(str(note["scene"])) as PackedScene).instantiate() as Node3D
	p.root.add_child(model)
	model.position = at
	var find := func(id: String) -> MeshInstance3D: return model.find_child(id, true, false) as MeshInstance3D
	(find.call("great_bell_bell") as Node3D).rotation_degrees.x = swing
	(find.call("great_bell_clapper") as Node3D).rotation_degrees.x = tongue
	(find.call("great_bell_rope") as Node3D).visible = rope
	var shine := find.call("great_bell_clapper_glow") as MeshInstance3D
	shine.visible = glow > 0.0
	if glow > 0.0:
		var hot := shine.mesh.surface_get_material(0).duplicate() as ShaderMaterial
		hot.set_shader_parameter("energy", 1.5 * glow)
		shine.material_override = hot
		var marks := find.call("great_bell_bell_marks") as MeshInstance3D
		var lit := marks.mesh.surface_get_material(0).duplicate() as ShaderMaterial
		lit.set_shader_parameter("glow", 0.8 * glow)
		marks.material_override = lit
		var light: Dictionary = note["light"]
		lamp(at + _vec(light["at"]), str(light["color"]), float(light["energy"]) * glow, float(light["range"]))
	for i: int in out:                                       # 床に落ちた楔
		var row: Dictionary = note["wedges"][i]
		var wedge := find.call(row["node"]) as Node3D
		var away := _vec(row["out"])
		wedge.basis = Basis(Vector3.UP, 0.5 * i) * Basis(_vec(row["lie_axis"]).normalized(), deg_to_rad(float(row["lie_degrees"])))
		wedge.position = Vector3(away.x * 3.6, float(row["rest_y"]), away.z * 3.6)
	return model


func king(number: int, at: Vector3, yaw: float, clip: String, time: float = 0.0) -> Node3D:
	var body: Node3D = actor("oldren", at, yaw, clip, time)
	King.phase(body, number)
	return body


func spun(yaw: float, tilt: float, size: float, at: Vector3) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)) * Basis(Vector3.RIGHT, deg_to_rad(tilt)) * Basis.from_scale(Vector3.ONE * size), at)


## 抜けた歯車を寝かせる。真ん中が at に来る。
func flat_gear(at: Vector3, yaw: float, size: float) -> void:
	var turn := spun(yaw, 90.0, size, Vector3.ZERO)
	raw("gear_6_b", Transform3D(turn.basis, at - turn.basis * Vector3(0, 3, 0)))


# --- 部品ごと --------------------------------------------------------------------

func _bell() -> void:
	p.restart(0.0)
	ground(-16, 16, -16, 16, false)
	bell(BELL_AT)
	p.flush()
	king(1, Vector3(0, 0, -2.5), 0.0, "idle")
	p.stand(p.hero, Vector3(1.6, 0, 1.0), 0.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(0, 13.0, 15.0), Vector3(0, 13.2, 0), 46.0], [Vector3(0.4, 1.9, 3.6), Vector3(0, 9.6, 0), 62.0],
			[Vector3(-5.6, 8.2, 6.4), Vector3(-1.4, 9.8, 1.2), 50.0], [Vector3(0, 2.3, 17.0), Vector3(0, 7.0, 0), 60.0]]:
		p.look(v[0], v[1], v[2])
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "bell")
	# 歯車の間 D-c の高さから。鐘は 21 m 上、横へ 19 m
	p.restart(0.0)
	bell(Vector3(-15, 27, 3))
	_bell_lights(Vector3(-15, 27, 3))
	flat_gear(Vector3(-1.5, 9.0, -1.35), 30.0, 1.5)
	p.flush()
	p.look(Vector3(3, 1.7, 0), Vector3(-15, 32.0, 3), 50.0)
	p.save(await p.shot(), "bell_from_gears")


func _gears() -> void:
	p.restart(3.0)
	ground(-20, 20, -12, 12, false)
	set_part("gear_6", 0, Vector3(-11.0, 0, 0))
	set_part("gear_6", 0, Vector3(-1.0, 0, -2.0), 10.0, 2.0)
	set_part("gear_6", 1, Vector3(8.0, 0, -3.0))
	set_part("gear_6", 1, Vector3(15.0, 0, -6.0), 0.0, 2.0)
	p.flush()
	p.stand(p.hero, Vector3(-1.4, 1.2, 1.4), 0.0)
	p.look(Vector3(0, 6.0, 17.0), Vector3(1.0, 2.6, -2.0), 60.0)
	p.save(await p.shot(), "gears")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-1.2, 3.3, 5.0), Vector3(-1.2, 1.6, 0)], [Vector3(3.6, 2.4, 3.2), Vector3(2.4, 1.0, 0.6)], [Vector3(-7.4, 1.9, 2.8), Vector3(-9.4, 0.4, 0.6)], [Vector3(11.0, 2.2, 0.6), Vector3(12.6, 3.6, -6)]]:
		p.look(v[0], v[1])
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "gears_near")


func _table() -> void:
	p.restart(3.0)
	ground(-8, 8, -8, 8, false)
	set_part("round_table", 0, Vector3.ZERO)
	p.flush()
	p.stand(p.hero, Vector3(-3.6, 0, 2.2), -40.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-3.6, 2.6, 5.2), Vector3(-0.3, 0.5, 0)], [Vector3(-4.3, 1.6, -0.3), Vector3(-1.8, 0.7, 0.1)], [Vector3(-3.3, 0.9, 1.5), Vector3(-2.3, 0.2, 0.55)], [Vector3(3.6, 2.3, 2.6), Vector3(0.3, 0.4, 0)]]:
		p.look(v[0], v[1], 52.0)
		cells.append(await p.shot(CELL))
		p.hero.visible = false
	p.save_sheet(cells, 2, "table")


func _bed() -> void:
	p.restart(3.0)
	ground(-8, 8, -8, 8, false)
	set_part("bed_child", 0, Vector3.ZERO)
	p.flush()
	p.stand(p.hero, Vector3(1.3, 0, 0.6), 70.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(2.6, 2.0, 2.6), Vector3(0, 0.6, -0.1)], [Vector3(1.9, 1.6, 1.3), Vector3(0, 0.4, -0.1)], [Vector3(1.15, 1.05, -0.15), Vector3(0.38, 0.66, -0.72)], [Vector3(0.1, 1.5, 0.6), Vector3(-0.1, 0.62, -0.9)]]:
		p.look(v[0], v[1], 45.0)
		cells.append(await p.shot(CELL))
		p.hero.visible = false
	p.save_sheet(cells, 2, "bed")


func _tower_hits() -> void:
	var cells: Array[Image] = []
	for one: Array in [["gear_6_a", "gear_6", 9.0], ["gear_6_b", "gear_6", 11.0], ["round_table_a", "round_table", 7.0], ["bed_child_a", "bed_child", 3.6]]:
		p.restart(3.0)
		raw(one[0], Transform3D.IDENTITY)
		p.flush()
		hits(one[1], Vector3.ZERO, one[0])
		var far: float = one[2]
		p.look(Vector3(far * 0.62, far * 0.4 + 0.8, far * 0.72), Vector3(0, far * 0.12, 0), 50.0)
		cells.append(await p.shot(Vector2i(640, 400)))
	p.save_sheet(cells, 2, "hits")


# --- 組んだ 3 か所 ----------------------------------------------------------------

## 大鐘の間 D-j。半径 15 m、天井 18 m。南 (+Z) から入る。上の窓は南西と北。
func _hall_shell() -> void:
	for x: int in range(-14, 15, 4):
		for z: int in range(-14, 15, 4):
			p.put("floor_4", Vector3(x, 0, z))
			p.put("vault_4", Vector3(x, 17.0, z))
	for i: int in 24:
		var a: float = TAU * i / 24.0                         # 0 = 南、西へ回る
		var at := Vector3(-sin(a) * 15.4, 0, cos(a) * 15.4)
		var yaw: float = rad_to_deg(-a) + 180.0
		if i != 0:
			p.put_mesh("wall_4h_" + "ab"[i % 2], at, yaw)
		p.put_mesh("wall_4h_" + "ba"[i % 2], at + Vector3(0, 6, 0), yaw)
		if i % 3 == 2:                                        # 高い窓
			p.put_mesh("arch_4_a", at + Vector3(0, 12, 0), yaw)
		else:
			p.put_mesh("wall_4h_" + "ab"[(i / 2) % 2], at + Vector3(0, 12, 0), yaw)


## 大鐘へ当てる光 2 つ (影なし)。高い窓から胴へ、床の照り返しが口へ。
func _bell_lights(mouth: Vector3 = BELL_AT) -> void:
	for q: Array in [[Vector3(-8.5, 6.5, 9.5), Vector3(0, 3.6, 0), 18.0, 20.0, 24.0], [Vector3(1.5, -8.4, 3.0), Vector3.ZERO, 6.0, 14.0, 30.0]]:
		var one := SpotLight3D.new()
		p.root.add_child(one)
		one.position = mouth + q[0]
		one.look_at(p.root.position + mouth + q[1])
		one.light_color = Color(WINDOW)
		one.light_energy = q[2]
		one.spot_range = q[3]
		one.spot_angle = q[4]


func _windows() -> void:
	for a: float in [-0.5, 0.9, 2.4, 3.9]:
		lamp(Vector3(-sin(a) * 10.5, 14.0, cos(a) * 10.5), WINDOW, 1.0, 9.0)


func _hall() -> void:
	p.restart(0.0)
	_hall_shell()
	bell(BELL_AT)
	p.flush()
	var body: Node3D = king(1, Vector3(0, 0, -4), 180.0, "intro")
	p.stand(p.hero, Vector3(0.3, 0, 11.4), 0.0)
	p.look(Vector3(-0.3, 2.45, 15.3), Vector3(0, 6.2, 0), 60.0)
	p.save(await p.shot(), "hall_enter_dark")                 # 環境光と月だけ
	_windows()
	_bell_lights()
	var img: Image = await p.shot()
	p.save(img, "hall_enter")
	_tones("hall", img, [["胴", Vector3(0.9, 11.6, 2.5), 0.3], ["胴の左", Vector3(-1.9, 11.6, 1.8), 0.25], ["裾", Vector3(0.7, 9.45, 3.35), 0.12], ["口の中", Vector3(1.6, 9.4, -2.6), 0.3],
			["舌", Vector3(0, 9.3, 0.7), 0.25], ["奥の壁 9 m", Vector3(8.0, 9.0, -12.9), 0.6], ["奥の壁 3 m", Vector3(8.0, 3.0, -12.9), 0.6], ["床", Vector3(4.0, 0, 3.0), 0.5]])
	p.stand(p.hero, Vector3(0.5, 0, 2.6), 0.0)
	p.look(Vector3(0.7, 1.1, 5.6), Vector3(0.1, 8.4, -0.6), 65.0)
	img = await p.shot()
	p.save(img, "hall_below")
	_tones("below", img, [["口の中", Vector3(1.7, 9.8, -2.4), 0.3], ["口の奥", Vector3(0.9, 13.0, -1.6), 0.3], ["舌", Vector3(0.1, 9.25, 0.66), 0.25], ["楔", Vector3(-1.95, 9.2, 1.95), 0.1], ["外の壁", Vector3(9.0, 12.0, -11.8), 0.5]])
	p.hero.visible = false
	p.look(Vector3(0.15, 0.7, 0.9), Vector3(0, 9, -0.05), 55.0)
	p.save(await p.shot(), "hall_mouth")
	body.free()
	# 2 段階目: 楔が 4 本とも落ち、鐘が揺れ、舌が光る
	p.restart(0.0)
	_hall_shell()
	bell(BELL_AT, 4.0, -9.0, 1.0, 4)
	p.flush()
	_windows()
	_bell_lights()
	body = king(2, Vector3(0, 0, -3.0), 0.0, "idle")
	p.stand(p.hero, Vector3(-0.6, 0, 6.2), 0.0)
	p.look(Vector3(-0.9, 2.1, 10.4), Vector3(0, 5.6, 0), 62.0)
	p.save(await p.shot(), "hall_second")
	p.stand(p.hero, Vector3(0.5, 0, 2.6), 0.0)
	p.look(Vector3(0.7, 1.1, 5.6), Vector3(0.1, 8.4, -0.6), 65.0)
	p.save(await p.shot(), "hall_second_below")
	body.free()
	# 結末: 綱が下りている
	p.restart(0.0)
	_hall_shell()
	bell(BELL_AT, 0.0, 0.0, 0.0, 4, true)
	p.flush()
	_windows()
	_bell_lights()
	p.stand(p.hero, Vector3(0, 0, 0.4), 0.0)
	var hold: Array[Node] = p.hero.find_children("*", "BoneAttachment3D", true, false)
	for one: Node in hold:
		(one as Node3D).visible = false
	var player := p.hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("ring_great_bell")
	player.seek(0.9, true)                                    # 両手で取った所。綱はまだ動いていない
	player.pause()
	var cells: Array[Image] = []
	for v: Array in [[Vector3(2.6, 1.9, 2.9), Vector3(-0.1, 2.6, 0), 60.0], [Vector3(1.1, 1.75, 0.5), Vector3(0, 1.62, 0.05), 40.0]]:
		p.look(v[0], v[1], v[2])
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "hall_rope")
	for one: Node in hold:
		(one as Node3D).visible = true
	player.play("idle")
	player.seek(0.4, true)
	player.pause()


func _tones(title: String, img: Image, spots: Array) -> void:
	var m := Measure.new(p)
	var out: PackedStringArray = []
	for s: Array in spots:
		out.append("%s %.1f" % [s[0], (m._lab(img, s[1], s[2]) as Vector3).x])
	print("MEASURE ", title, " L* | ", " | ".join(out))


## 歯車の間 D-c。20 x 24 m。歯車 9 個 = 足場 4・立てた物 3・頭上 2。
func _works() -> void:
	p.restart(0.0)
	for x: int in range(-8, 9, 4):
		for z: int in range(-10, 11, 4):
			p.put("floor_4", Vector3(x, 0, z))
	for y: int in [0, 6, 12]:
		for x: int in range(-8, 9, 4):
			p.put("wall_4h", Vector3(x, y, -12.25))
		for z: int in range(-10, 11, 4):
			for s: int in [-1, 1]:
				if y < 6 or s > 0:                          # 西の上は、大鐘へ抜けている
					p.put("wall_4h", Vector3(s * 10.25, y, z), -90.0 * s)
	set_part("gear_6", 0, Vector3(5.0, 0, 1.0), 7.0, 1.0)
	set_part("gear_6", 0, Vector3(1.0, 1.3, -4.5), 0.0, 1.25)
	set_part("gear_6", 0, Vector3(-4.5, 2.6, -7.0), 5.0, 1.25)
	set_part("gear_6", 0, Vector3(5.5, 3.9, -8.5), 11.0, 1.0)
	for q: Array in [[Vector3(5.0, -0.2, 1.0), 0.8], [Vector3(1.0, 0.0, -4.5), 1.3], [Vector3(-4.5, 0.0, -7.0), 2.6], [Vector3(5.5, 0.0, -8.5), 3.9]]:
		p.put("pillar_6", q[0], 0.0, 0, q[1] / 6.0 + 0.01)
	raw("gear_6_b", spun(90.0, 0.0, 1.5, Vector3(-9.0, -1.0, 1.0)))
	raw("gear_6_b", spun(0.0, 0.0, 1.75, Vector3(-1.0, 3.6, -11.3)))
	raw("gear_6_b", spun(90.0, 0.0, 1.0, Vector3(9.2, 2.0, -3.0)))
	flat_gear(Vector3(-1.2, 11.0, -3.3), 30.0, 2.0)
	flat_gear(Vector3(6.4, 12.4, -4.5), 6.0, 1.25)
	bell(Vector3(-18, 27, -7))
	_bell_lights(Vector3(-18, 27, -7))
	for y: float in [0.0, 4.0, 8.0]:
		p.put_mesh("chain_4_a" if p._meshes.has("chain_4_a") else "chain_4", Vector3(7.5, y, 4.5))
	p.flush()
	lamp(Vector3(-7.5, 10.0, 4.0), WINDOW, 1.0, 10.0)
	lamp(Vector3(6.0, 7.0, -8.0), WINDOW, 1.0, 9.0)
	p.stand(p.hero, Vector3(2.6, 0, 6.0), 12.0)
	p.look(Vector3(3.8, 2.45, 10.0), Vector3(0.4, 3.4, -4.0), 65.0)
	p.save(await p.shot(), "works")
	p.stand(p.hero, Vector3(1.6, 2.05, -3.4), 20.0)
	p.look(Vector3(2.9, 4.3, 0.4), Vector3(-0.8, 3.2, -6.0), 65.0)
	p.save(await p.shot(), "works_step")
	p.stand(p.hero, Vector3(4.6, 0.6, -0.6), 60.0)
	p.look(Vector3(6.8, 1.4, 2.6), Vector3(-15.0, 29.0, -7.0), 65.0)
	p.save(await p.shot(), "works_up")


## 王の控えの間 D-e の一角 (円卓。西に小さな口) と、王女の寝所 D-l (6 x 6 m に縮めた)。
func _rest() -> void:
	p.suns[0].light_energy = 0.5
	p.restart(0.0)
	for x: int in range(-10, 11, 4):
		for z: int in range(-6, 7, 4):
			p.put("floor_4", Vector3(x, 0, z))
			p.put("vault_4", Vector3(x, 5.0, z))
	for x: int in range(-10, 11, 4):
		p.put("wall_4h", Vector3(x, 0, -8.25))
	for z: int in [-6, 2, 6]:
		p.put("wall_4h", Vector3(-12.25, 0, z), 90.0)
	p.put("arch_2", Vector3(-12.25, 0, -2), 90.0)
	p.put("wall_4", Vector3(-12.25, 3, -2), 90.0)
	set_part("round_table", 0, Vector3(0, 0, -2))
	p.flush()
	lamp(Vector3(-15.0, 2.0, -2.0), WINDOW, 1.2, 7.0)
	lamp(Vector3(2.0, 5.0, -5.0), WINDOW, 1.0, 8.0)
	p.stand(p.hero, Vector3(0.6, 0, 2.6), 30.0)
	p.look(Vector3(3.6, 2.45, 4.6), Vector3(-2.2, 0.9, -1.8), 60.0)
	p.save(await p.shot(), "rest_table")
	p.restart(0.0)
	for x: int in [-4, 0, 4]:
		for z: int in [-4, 0, 4]:
			p.put("floor_4", Vector3(x, 0, z))
			raw("floor_4_a", spun(0.0, 180.0, 1.0, Vector3(x, 3.0, z)))
	for x: int in [-4, 0, 4]:
		p.put("wall_4", Vector3(x, 0, -6.25))
	p.put("wall_4", Vector3(-6.25, 0, -4), 90.0)
	p.put("arch_2", Vector3(-6.25, 0, 0), 90.0)
	p.put("wall_4", Vector3(-6.25, 0, 4), 90.0)
	for z: int in [-4, 0, 4]:
		p.put("wall_4", Vector3(6.25, 0, z), -90.0)
	set_part("bed_child", 0, Vector3(-1.5, 0, -4.75))
	p.flush()
	lamp(Vector3(-5.0, 2.1, -1.5), WINDOW, 1.2, 8.0)
	p.stand(p.hero, Vector3(1.4, 0, -2.6), 50.0)
	p.look(Vector3(1.6, 2.2, 0.9), Vector3(-0.6, 0.9, -4.4), 60.0)
	p.save(await p.shot(), "rest_bed")
	p.hero.visible = false
	p.look(Vector3(0.6, 1.5, -3.1), Vector3(-1.4, 0.6, -5.0), 50.0)
	p.save(await p.shot(), "rest_bed_near")
