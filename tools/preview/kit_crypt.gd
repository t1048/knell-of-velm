extends "res://tools/preview/kit_town.gd"
## kit_preview.gd の --shots=crypt で撮る場面: 区域 C「塩の墓所」の部品 6 (KIT-4)。
## --views= で選ぶ。明るい所: pillars,clusters,coffins,shelves,lecterns,izel,crypt_hits
## 区域 C の暗さ (art.md 4 章): dark (像・イゼル・槍兵の 8・14 m)、組んだ 3 か所 gallery (塩柱の廊)・ossuary (納骨堂)・chapel (聖堂)

const LIT_VIEWS: PackedStringArray = ["pillars", "clusters", "coffins", "shelves", "lecterns", "izel", "crypt_hits"]
const DARK_VIEWS: PackedStringArray = ["dark", "gallery", "ossuary", "chapel"]
const Lancer = preload("res://tools/preview/lancer_stage.gd")
const Doll = preload("res://tools/preview/character_preview.gd")
const FIRE := "#FF9440"
const HELP := "#A9BCC2"


func shoot(only: PackedStringArray) -> void:
	for view: String in LIT_VIEWS + DARK_VIEWS:
		if view == DARK_VIEWS[0]:
			_light_crypt()
		if only.is_empty() or only.has(view):
			p.hero.visible = false
			p.folk.visible = false
			await call("_" + view)


## 月なし、環境光だけ、霧 8 → 40 m。
func _light_crypt() -> void:
	for sun: DirectionalLight3D in p.suns:
		sun.visible = false
	var e: Environment = p.environment
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("#0A1014")
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	e.ambient_light_color = Color("#86969B")
	e.ambient_light_energy = 0.30
	e.tonemap_exposure = 1.25
	e.fog_light_color = Color("#0D151A")
	e.fog_density = 1.0
	e.fog_depth_begin = 8.0
	e.fog_depth_end = 40.0
	e.fog_depth_curve = 1.0
	e.glow_enabled = true
	e.glow_intensity = 0.35
	e.glow_hdr_threshold = 1.0
	var kit := load("res://assets/world/shared/kit.tres") as ShaderMaterial
	for pair: Array in [["wet", 0.2], ["salt", 0.9], ["moss", 0.1], ["tide_top", -100.0]]:
		kit.set_shader_parameter(pair[0], pair[1])


func raw(mesh: String, at: Transform3D) -> void:
	if not p._batches.has(mesh):
		p._batches[mesh] = []
	p._batches[mesh].append([at, Color(0.55, 0.3, 0.42 + 0.16 * p.pick(at.origin, 5.0), 0.0)])


static func turned(degrees: Array, at: Array) -> Transform3D:
	return Transform3D(Basis.from_euler(_vec(degrees) * PI / 180.0), _vec(at))


## 棺 1 つ。lid = closed・shifted・open・none。fill = salt・wrap・left・空。
func coffin(variant: int, at: Vector3, yaw: float, lid: String, fill: String = "", lid_kind: int = -1) -> void:
	var note: Dictionary = p.table["coffin"]
	var home := Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at)
	set_part("coffin", variant, at, yaw)
	if fill != "":
		raw(note["fills"][fill], home)
	if lid != "none":
		var state: Dictionary = note["lid_states"][lid]
		var one: String = note["lids"][variant if lid_kind < 0 else lid_kind]
		for mesh: String in [one, one + "_marks"]:
			raw(mesh, home * turned(state["turn"], state["at"]))


func pillar(variant: int, at: Vector3, yaw: float, tall: bool = false, broken: bool = false) -> void:
	var home := Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at)
	raw("salt_pillar_broken" if broken else "salt_pillar_" + LETTERS[variant], home)
	if tall:
		raw("salt_pillar_hang", home)
	if broken:
		for shard: Dictionary in p.table["salt_pillar"]["shards"]:
			raw(shard["node"], home * turned(shard["rest_turn"], shard["rest_at"]))


## 人の glb をそのまま置く (正面 +Z)。塩の像と同じ向き。
func actor(id: String, at: Vector3, yaw: float, clip: String = "idle", time: float = 0.0) -> Node3D:
	var folder: String = "res://assets/characters/%s/%s" % [id, id]
	var body := (load(folder + ".glb") as PackedScene).instantiate() as Node3D
	p.root.add_child(body)
	body.position = at
	body.rotation_degrees.y = yaw
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(clip)
	player.seek(time, true)
	player.pause()
	if id == "salt_lancer":
		var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "_clips.json"))
		var wear: Dictionary = table["looks"]["warden"]
		Doll.dress(body, table, str(wear["color"]), PackedStringArray(wear["parts"]))
		Lancer.light_up(body, 1.0)
	if clip == "death":
		(body.find_child("Blades", true, false) as Node3D).visible = false
	return body


# --- 明るい所で並べる --------------------------------------------------------------

func _pillars() -> void:
	p.restart(3.0)
	ground(-12, 12, -8, 8, false)
	for i: int in 3:
		pillar(i, Vector3(-7.0 + 3.0 * i, 0, 0), [0, 40, 30][i])
	pillar(0, Vector3(2.4, 0, 0), 120.0, true)
	pillar(0, Vector3(6.6, 0, 0), 0.0, true, true)
	p.flush()
	p.stand(p.hero, Vector3(4.2, 0, 1.6), 20.0)
	p.look(Vector3(0, 3.6, 13.5), Vector3(0, 3.7, 0), 48.0)
	p.save(await p.shot(), "pillars")
	p.stand(p.hero, Vector3(5.2, 0, 1.0), -60.0)
	p.look(Vector3(5.6, 2.3, 5.6), Vector3(6.6, 0.3, 0))
	p.save(await p.shot(), "pillar_broken")


func _clusters() -> void:
	p.restart(3.0)
	ground(-12, 12, -4, 8, true)
	for i: int in 12:
		var at := Vector3(-7.5 + 1.36 * i, 0, -4.4 + 3.4 * p.pick(Vector3(i, 0, 3), 2.0))
		set_part("salt_cluster", i % 3 if at.z > -3.6 else 1, at, 360.0 * p.pick(at, 7.0) if at.z > -3.6 else 0.0, 0.7 + 0.75 * p.pick(at, 8.0))
	p.flush()
	p.stand(p.hero, Vector3(1.6, 0, -0.6), 0.0)
	p.look(Vector3(0, 2.3, 2.9), Vector3(0, 0.5, -3.0))
	p.save(await p.shot(), "clusters")


func _coffins() -> void:
	p.restart(3.0)
	ground(-12, 12, -8, 8, false)
	var rows: Array = [[0, "closed", ""], [1, "closed", ""], [0, "shifted", "salt"], [1, "open", "salt"], [0, "open", "wrap"], [0, "none", "left"]]
	for i: int in rows.size():
		coffin(rows[i][0], Vector3(-6.25 + 2.5 * i, 0, 0), 0.0, rows[i][1], rows[i][2])
	p.flush()
	p.look(Vector3(0, 4.2, 8.2), Vector3(0, 0.2, 0), 58.0)
	p.save(await p.shot(), "coffins")
	var cells: Array[Image] = []
	for v: Array in [[Vector3(-7.4, 1.9, 2.4), Vector3(-6.0, 0.5, 0)], [Vector3(-0.6, 2.2, 2.0), Vector3(-1.2, 0.5, 0)], [Vector3(2.8, 2.3, 1.7), Vector3(3.8, 0.4, -0.1)], [Vector3(5.2, 2.3, 1.7), Vector3(6.2, 0.4, -0.1)]]:
		p.look(v[0], v[1])
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "coffins_near")


func shelf_row(from: Vector3, step: Vector3, yaw: float, kinds: Array) -> void:
	for i: int in kinds.size():
		set_part("shelf_4", kinds[i], from + step * i, yaw)


func _shelves() -> void:
	p.restart(3.0)
	ground(-16, 16, -4, 12, false)
	shelf_row(Vector3(-14, 0, -2), Vector3(4, 0, 0), 0.0, [0, 2, 1, 0, 1, 2, 0, 1])
	p.flush()
	p.stand(p.hero, Vector3(-1.0, 0, 2.4), 0.0)
	p.look(Vector3(0, 2.6, 15.5), Vector3(0, 1.5, -2), 60.0)
	p.save(await p.shot(), "shelves_8")
	p.look(Vector3(-10.5, 2.3, 2.6), Vector3(0, 1.4, -2.2))
	p.save(await p.shot(), "shelves_side")
	p.hero.visible = false
	p.look(Vector3(-3.4, 1.7, 1.1), Vector3(-2.4, 1.5, -2))
	p.save(await p.shot(), "shelves_near")


func _lecterns() -> void:
	p.restart(3.0)
	ground(-8, 8, -8, 8, false)
	set_part("lectern", 0, Vector3(-1.6, 0, 0))
	for mesh: String in ["lectern_book", "lectern_book_marks"]:
		raw(mesh, Transform3D(Basis.IDENTITY, Vector3(-1.6, 0, 0)))
	set_part("lectern", 1, Vector3(1.4, 0, 0))
	p.flush()
	p.stand(p.hero, Vector3(-1.6, 0, 0.95), 0.0)
	var cells: Array[Image] = []
	for v: Array in [[Vector3(1.6, 2.0, 4.0), Vector3(0, 0.8, 0)], [Vector3(-3.4, 1.9, 2.2), Vector3(-1.5, 0.9, 0)]]:
		p.look(v[0], v[1])
		cells.append(await p.shot(CELL))
	p.hero.visible = false
	for v: Array in [[Vector3(-1.4, 2.0, 1.4), Vector3(-1.6, 1.0, 0)], [Vector3(2.0, 1.4, 1.9), Vector3(1.4, 0.65, 0)]]:
		p.look(v[0], v[1])
		cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "lecterns")


## イゼルの撃破の終わりと、像 4 形。正面・横・後ろ斜め。
func _izel() -> void:
	var cells: Array[Image] = []
	for yaw: float in [0.0, 90.0, 150.0]:
		p.restart(3.0)
		ground(-8, 8, -8, 8, false)
		actor("izel", Vector3(-3.4, 0, 0), yaw, "death", 2.99)
		for i: int in 4:
			raw("statue_choir_" + "dabc"[i], Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), Vector3(-1.7 + 1.7 * i, 0, 0)))
		p.flush()
		p.look(Vector3(0, 1.7, 8.0), Vector3(0, 1.15, 0), 34.0)
		cells.append(await p.shot(Vector2i(1600, 560)))
	p.save_sheet(cells, 1, "statue_izel")
	cells.clear()
	for from: Vector3 in [Vector3(0.35, 1.9, 2.3), Vector3(-1.9, 2.1, 1.4)]:
		for who: int in 2:
			p.restart(3.0)
			ground(-4, 4, -4, 4, false)
			if who == 0:
				actor("izel", Vector3.ZERO, 0.0, "death", 2.99)
			else:
				raw("statue_choir_d", Transform3D.IDENTITY)
			p.flush()
			p.look(from, Vector3(0, 1.6, 0), 45.0)
			cells.append(await p.shot(CELL))
	p.save_sheet(cells, 2, "statue_izel_near")


func _crypt_hits() -> void:
	var cells: Array[Image] = []
	for one: Array in [["salt_pillar_a", 10.0], ["salt_pillar_broken", 4.0], ["salt_cluster_a", 3.4], ["coffin_a", 4.4], ["shelf_4_a", 7.0], ["statue_choir_a", 4.4], ["statue_choir_c", 4.4], ["lectern_a", 3.6], ["lectern_b", 3.6]]:
		var mesh: String = one[0]
		var part: String = p.table.keys().filter(func(n: String) -> bool: return mesh.begins_with(n + "_"))[0]
		p.restart(3.0)
		raw(mesh, Transform3D.IDENTITY)
		if part == "coffin":
			raw("coffin_lid_a", Transform3D(Basis.IDENTITY, Vector3(0, 0.62, 0)))
		p.flush()
		hits(part, Vector3.ZERO, mesh)
		var far: float = one[1]
		p.look(Vector3(far * 0.62, far * 0.34 + 0.8, far * 0.72), Vector3(0, far * 0.2, 0), 58.0)
		cells.append(await p.shot(Vector2i(640, 400)))
	p.save_sheet(cells, 3, "hits")


# --- 区域 C の暗さ ----------------------------------------------------------------

## 遊びのカメラと同じ視野 60 度。1920x1080 の真ん中を、縮めずに切り出す。行 = 像 a・像 d・イゼルの終わり・槍兵。
func _dark() -> void:
	var cells: Array[Image] = []
	for row: String in ["a", "d", "izel", "lancer"]:
		p.restart(0.0)
		ground(-8, 8, -8, 16, false)
		if row == "izel":
			actor("izel", Vector3.ZERO, 0.0, "death", 2.99)
		elif row == "lancer":
			actor("salt_lancer", Vector3.ZERO, 0.0)
		else:
			raw("statue_choir_" + row, Transform3D.IDENTITY)
		p.flush()
		for distance: float in [8.0, 14.0]:
			p.look(Vector3(0, 2.3, distance), Vector3(0, 1.2, 0), 60.0)
			var img: Image = await p.shot()
			cells.append(img.get_region(Rect2i((img.get_size() - Vector2i(640, 420)) / 2, Vector2i(640, 420))))
	p.save_sheet(cells, 2, "statue_dark")


func hall(half_x: int, half_z: int, high: float) -> void:
	for x: int in range(-half_x + 2, half_x, 4):
		for z: int in range(-half_z + 2, half_z, 4):
			p.put("floor_4", Vector3(x, 0, z))
			p.put("vault_4", Vector3(x, high - 1.0, z))
	for x: int in range(-half_x + 2, half_x, 4):
		for s: int in [-1, 1]:
			p.put("wall_4h", Vector3(x, 0, s * (half_z + 0.25)), 90.0 - 90.0 * s)
	for z: int in range(-half_z + 2, half_z, 4):
		for s: int in [-1, 1]:
			p.put("wall_4h", Vector3(s * (half_x + 0.25), 0, z), -90.0 * s)


## 壁の下と、そのすぐ手前の床の明るさ。境が読めるかの数値。
func border(title: String, img: Image, spots: Array) -> void:
	var m := Measure.new(p)
	var out: PackedStringArray = []
	for s: Array in spots:
		var wall: Vector3 = m._lab(img, s[0], 0.25)
		var floor_: Vector3 = m._lab(img, s[1], 0.12)
		out.append("wall %.1f floor %.1f dE %.1f" % [wall.x, floor_.x, wall.distance_to(floor_)])
	print("MEASURE ", title, " | ", " | ".join(out))


## 環境光と床の明るさを 4 通り変えて、境を測る。最後に始めの値へ戻す。
func trials(title: String, spots: Array) -> void:
	var kit := load("res://assets/world/shared/kit.tres") as ShaderMaterial
	for pair: Vector2 in [Vector2(0.30, 1.0), Vector2(0.38, 1.0), Vector2(0.30, 1.35), Vector2(0.38, 1.35)]:
		p.environment.ambient_light_energy = pair.x
		kit.set_shader_parameter("floor_tone", pair.y)
		var img: Image = await p.shot()
		border("%s ambient %.2f floor_tone %.2f" % [title, pair.x, pair.y], img, spots)
		if pair == Vector2(0.38, 1.35):
			p.save(img, title + "_bright")
	p.environment.ambient_light_energy = 0.30
	kit.set_shader_parameter("floor_tone", 1.0)


## 塩柱の廊 C-b の見本。幅 12 m、奥に槍兵が 1 体。
func _gallery() -> void:
	p.restart(0.0)
	hall(6, 12, 6.0)
	for i: int in 5:
		for s: int in [-1, 1]:
			var at := Vector3(s * 3.5, 0, 6.0 - 4.0 * i)
			pillar([2, 0, 2, 1, 0, 1, 2, 0, 1, 1][i * 2 + int(s > 0)], at, 360.0 * p.pick(at, 7.0) if i > 1 else [90.0, 180.0, 0.0, 40.0][i * 2 + int(s > 0)])
	for q: Array in [[-5.25, 8.0, 90], [5.25, 4.0, -90], [-5.25, -1.0, 90], [5.25, -4.75, -90], [-5.0, -8.5, 90]]:
		set_part("salt_cluster", 1, Vector3(q[0], 0, q[1]), q[2], 0.7 + 0.5 * p.pick(Vector3(q[0], 0, q[1]), 8.0))
	for q: Array in [[-2.5, 3.75], [2.25, -3.5], [-2.0, -7.0]]:
		set_part("salt_cluster", int(q[1] < 0.0) * 2, Vector3(q[0], 0, q[1]), 77.0 * q[1], 0.65)
	coffin(0, Vector3(-5.25, 0, 4.0), 180.0, "closed")
	coffin(1, Vector3(5.25, 0, 0.0), 0.0, "shifted", "salt")
	p.flush()
	actor("salt_lancer", Vector3(0, 0, -10.0), 0.0)
	p.stand(p.hero, Vector3(0.2, 0, 6.6), 0.0)
	p.look(Vector3(0.6, 2.45, 10.9), Vector3(0, 1.7, 0))
	p.save(await p.shot(), "scene_gallery")
	await trials("gallery", [[Vector3(-6, 0.4, 1.6), Vector3(-5.6, 0, 1.6)], [Vector3(-2.0, 0.4, -12), Vector3(-2.0, 0, -11.5)]])
	p.look(Vector3(-1.2, 2.2, -2.4), Vector3(3.6, 1.6, -9.0))
	p.hero.visible = false
	p.save(await p.shot(), "scene_gallery_near")


## 暗い納骨堂 C-c の見本。灯持ちの火 2 つ。火のない時も撮る。
func _ossuary() -> void:
	p.restart(0.0)
	hall(12, 10, 6.0)
	shelf_row(Vector3(-10, 0, -9.6), Vector3(4, 0, 0), 0.0, [1, 0, 2, 0, 1, 2])
	for x: float in [-6.0, 2.0]:                                   # 背中合わせの列
		shelf_row(Vector3(x, 0, -4.25), Vector3(4, 0, 0), 0.0, [2, 1] if x < 0 else [0, 2])
		shelf_row(Vector3(x + 4.0, 0, -5.0), Vector3(-4, 0, 0), 180.0, [0, 2])
	shelf_row(Vector3(-11.6, 0, 6.0), Vector3(0, 0, -4), 90.0, [0, 1, 2])
	shelf_row(Vector3(11.6, 0, 0.0), Vector3(0, 0, 4), -90.0, [1, 0])
	for q: Array in [[0, -5.0, 1.5, 0.0, "closed", ""], [1, -2.5, 1.5, 0.0, "closed", ""], [0, 2.5, 1.5, 180.0, "open", "wrap"], [0, 5.0, 1.25, 180.0, "shifted", "salt"], [0, 8.0, 5.0, 90.0, "none", "left"]]:
		coffin(q[0], Vector3(q[1], 0, q[2]), q[3], q[4], q[5])
	for q: Array in [[-11.0, -7.75, 90], [11.0, -4.0, -90], [-9.0, 8.75, 180], [7.0, -9.0, 0]]:
		set_part("salt_cluster", 1, Vector3(q[0], 0, q[1]), q[2], 0.9)
	set_part("salt_cluster", 0, Vector3(-3.75, 0, 3.75), 30.0, 0.6)
	set_part("salt_cluster", 2, Vector3(6.75, 0, 2.5), 130.0, 0.9)
	pillar(2, Vector3(-8.5, 0, 2.0), 200.0)
	pillar(2, Vector3(8.5, 0, 0.0), -20.0)
	p.flush()
	p.stand(p.hero, Vector3(-0.2, 0, 5.4), 0.0)
	p.look(Vector3(0.5, 2.45, 9.6), Vector3(0, 1.5, -2))
	var spots: Array = [[Vector3(-3.0, 0.06, -3.84), Vector3(-3.0, 0, -3.5)], [Vector3(11.98, 0.45, -5.6), Vector3(11.6, 0, -5.6)]]
	var img: Image = await p.shot()
	p.save(img, "scene_ossuary_dark")
	await trials("ossuary", spots)
	lamp(Vector3(-6.4, 1.3, -1.2), FIRE, 1.6, 9.0)
	lamp(Vector3(5.6, 1.3, -7.4), FIRE, 1.6, 9.0)
	img = await p.shot()
	p.save(img, "scene_ossuary")
	border("ossuary, two fires", img, spots)
	p.hero.visible = false
	p.look(Vector3(4.2, 2.1, 4.4), Vector3(-1.0, 1.0, -2.0))
	p.save(await p.shot(), "scene_ossuary_near")


## 塩の聖堂 C-k の見本。半径 14 m、天井 9 m。柱 6 本、1 本は折れている。北 (−Z) から入り、+Z を見る。
func _chapel() -> void:
	p.restart(0.0)
	for x: int in range(-14, 15, 4):
		for z: int in range(-14, 15, 4):
			p.put("floor_4", Vector3(x, 0, z))
			p.put("vault_4", Vector3(x, 8.0, z))
	for i: int in 23:
		var a: float = TAU * i / 23.0
		var at := Vector3(sin(a) * 14.3, 0, cos(a) * 14.3)
		p.put_mesh("wall_4h_" + "ab"[i % 2], at, rad_to_deg(a) + 180.0)
		p.put_mesh("wall_4_" + "abc"[i % 3], at + Vector3(0, 6, 0), rad_to_deg(a) + 180.0)
	for i: int in 6:
		var a: float = deg_to_rad(15.0 + 60.0 * i)
		pillar(i % 2, Vector3(cos(a) * 9.0, 0, sin(a) * 9.0), 71.0 * i, true, i == 1)
	for i: int in 9:
		var a: float = TAU * (i + 0.4) / 9.0
		set_part("salt_cluster", 1, Vector3(sin(a) * 13.3, 0, cos(a) * 13.3).snapped(Vector3.ONE * 0.25), rad_to_deg(a) + 180.0, 0.8 + 0.7 * p.pick(Vector3(i, 0, 0), 2.0))
	set_part("lectern", 1, Vector3(0, 0, 11.5), 180.0)
	for s: int in [-1, 1]:
		coffin(int(s > 0), Vector3(s * 3.0, 0, 11.75), 90.0, "closed")
		coffin(0, Vector3(s * 6.0, 0, 11.0), 90.0 - 20.0 * s, "closed")
	p.flush()
	var saint: Node3D = actor("izel", Vector3.ZERO, 180.0)
	p.stand(p.hero, Vector3(0.4, 0, -7.6), 180.0)
	p.look(Vector3(-0.3, 2.45, -11.8), Vector3(0, 2.0, 0))
	var spots: Array = [[Vector3(-7.2, 0.5, 12.0), Vector3(-6.9, 0, 11.5)], [Vector3(12.0, 0.5, 7.2), Vector3(11.5, 0, 6.9)]]
	var img: Image = await p.shot()
	p.save(img, "scene_chapel_dark")
	await trials("chapel", spots)
	for i: int in 3:
		var a: float = TAU * i / 3.0
		lamp(Vector3(sin(a) * 6.5, 7.4, cos(a) * 6.5), HELP, 0.4, 8.0)
	p.look(Vector3(-0.3, 2.45, -11.8), Vector3(0, 2.6, 0), 72.0)
	img = await p.shot()
	p.save(img, "scene_chapel")
	border("chapel, three high lights", img, spots)
	saint.free()                                            # 戦いの後: 同じ場所に 13 人目
	p.root.add_child(Node3D.new())
	raw("statue_choir_d", Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO))
	p.flush()
	p.stand(p.hero, Vector3(1.9, 0, -2.6), 150.0)
	p.look(Vector3(1.4, 2.1, -6.2), Vector3(0.2, 1.4, 0))
	p.save(await p.shot(), "scene_chapel_after")
