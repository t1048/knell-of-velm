extends Node3D
## 背景の部品を組んで撮り、明るさを測る場面 (art.md 2・4・7 章)。1 回の起動で全部撮って自動で終わる。
## 引数 (-- の後ろ):
##   --shots=corner,floor,parts,measure   撮る組。書かなければ全部。props = 仕掛け・自然・遠景 (kit_props.gd。書いた時だけ)、shore = 区域 A の部品 (kit_shore.gd。同じ)、town = 区域 B (kit_town.gd。同じ)、crypt = 区域 C (kit_crypt.gd。同じ)、tower = 区域 D (kit_tower.gd。同じ)
##   --views=yard,arch                    corner の中の場所を選ぶ
##   --out=kit1a                          docs/screenshots/<out>/ に置く
##   --only=wall_4,arch_2                 parts で撮る部品
##   --base=3.0                           見本の一角を置く高さ (潮の線はワールドの高さ 0.9 m。0 にすると線が見える)
## 部品は、本番と同じく形ごとに 1 つの MultiMesh へまとめる。形違いと custom_data は、位置から決める。

const TIME_LIMIT_SEC: float = 60.0
const PARTS_FILE: String = "res://assets/world/parts.json"
const Corner = preload("res://tools/preview/kit_corner.gd")
const Props = preload("res://tools/preview/kit_props.gd")
const Shore = preload("res://tools/preview/kit_shore.gd")
const Town = preload("res://tools/preview/kit_town.gd")
const Crypt = preload("res://tools/preview/kit_crypt.gd")
const Tower = preload("res://tools/preview/kit_tower.gd")

var table: Dictionary = {}
var root: Node3D
var camera: Camera3D
var environment: Environment
var suns: Array[DirectionalLight3D] = []
var hero: Node3D
var folk: Node3D
var out_dir: String = "kit1a"
var _elapsed: float = 0.0
var _batches: Dictionary = {}          # メッシュの名前 -> [[Transform3D, Color], ...]
var _meshes: Dictionary = {}           # メッシュの名前 -> Mesh
var _writes: Array[int] = []           # 裏で書き出し中の画像


func _ready() -> void:
	var shots: PackedStringArray = ["corner", "floor", "parts", "measure"]
	var views: PackedStringArray = []
	var only: PackedStringArray = []
	var base: float = 3.0
	for arg: String in OS.get_cmdline_user_args():
		var value: String = arg.get_slice("=", 1)
		if arg.begins_with("--shots="):
			shots = value.split(",", false)
		elif arg.begins_with("--views="):
			views = value.split(",", false)
		elif arg.begins_with("--only="):
			only = value.split(",", false)
		elif arg.begins_with("--out="):
			out_dir = value
		elif arg.begins_with("--base="):
			base = value.to_float()
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(PARTS_FILE))
	if not parsed is Dictionary:
		push_error("parts.json が読めない")
		get_tree().quit(1)
		return
	table = parsed
	_load_meshes()
	_build_light()
	hero = _actor("res://assets/characters/player/player.glb", true)
	folk = _actor("res://assets/characters/risen_folk/risen_folk.glb", false)
	var corner := Corner.new(self)
	if shots.has("corner") or shots.has("measure"):
		restart(base)
		corner.build()
		flush()
		if shots.has("corner"):
			await corner.shoot(views)
		if shots.has("measure"):
			await corner.measure()
	if shots.has("floor"):
		restart(3.0)
		await corner.floor_test()
	if shots.has("parts"):
		await corner.sheets(only)
	if shots.has("props"):
		await Props.new(self).shoot(views)
	if shots.has("shore"):
		await Shore.new(self).shoot(views)
	if shots.has("town"):
		await Town.new(self).shoot(views)
	if shots.has("crypt"):
		await Crypt.new(self).shoot(views)
	if shots.has("tower"):
		await Tower.new(self).shoot(views)
	for task: int in _writes:
		WorkerThreadPool.wait_for_task_completion(task)
	get_tree().quit(0)


func _process(delta: float) -> void:
	_elapsed += delta
	if _elapsed > TIME_LIMIT_SEC:
		push_error("時間切れ")
		get_tree().quit(1)


## 部品の .glb から、名前ごとにメッシュを取り出す。
func _load_meshes() -> void:
	var tris: int = 0
	for part: String in table:
		var scene := load(str(table[part]["scene"])) as PackedScene
		var model: Node = scene.instantiate()
		for node: Node in model.find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (node as MeshInstance3D).mesh
			_meshes[str(node.name)] = mesh
			for i: int in mesh.get_surface_count():
				tris += mesh.surface_get_array_index_len(i) / 3
				var material: Material = mesh.surface_get_material(i)
				if not material is ShaderMaterial:
					push_error("材質が差し替わっていない: " + str(node.name))
		model.free()
	print("REPORT meshes=", _meshes.size(), " tris=", tris)
	var kit := load("res://assets/world/shared/kit.tres") as ShaderMaterial
	for slot: String in ["kit_color", "kit_surf", "kit_overlay"]:
		var tex: Variant = kit.get_shader_parameter(slot)
		if tex is TextureLayered:
			print("REPORT ", slot, " ", tex.get_width(), "x", tex.get_height(), " x", tex.get_layers(), " format=", tex.get_format(), " mip=", tex.has_mipmaps())
		elif tex is Texture2D:
			print("REPORT ", slot, " ", tex.get_width(), "x", tex.get_height(), " format=", (tex as Texture2D).get_image().get_format())
		else:
			push_error("画像が無い: " + slot)


## 区域 A の光 (art.md 4 章)。
func _build_light() -> void:
	environment = Environment.new()
	environment.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("#0C1720")
	sky_mat.sky_horizon_color = Color("#40565E")
	sky_mat.ground_horizon_color = Color("#40565E")
	sky_mat.ground_bottom_color = Color("#0E2026")
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#8CA2AB")
	environment.ambient_light_energy = 0.55
	environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	environment.tonemap_exposure = 1.15
	environment.fog_enabled = true
	environment.fog_mode = Environment.FOG_MODE_DEPTH
	environment.fog_light_color = Color("#2E434C")
	environment.fog_density = 0.92
	environment.fog_depth_begin = 25.0
	environment.fog_depth_end = 110.0
	environment.fog_depth_curve = 1.3
	environment.fog_sky_affect = 0.3
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	_sun(Vector3(-42, -40, 0), Color("#DDE5E8"), 1.3, true)
	_sun(Vector3(-25, 140, 0), Color("#9DB4BE"), 0.35, false)
	camera = Camera3D.new()
	camera.fov = 65.0
	add_child(camera)
	camera.make_current()


func _sun(degrees: Vector3, color: Color, energy: float, shadow: bool) -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = degrees
	sun.light_color = color
	sun.light_energy = energy
	sun.shadow_enabled = shadow
	sun.directional_shadow_max_distance = 45.0
	add_child(sun)
	suns.append(sun)


func _actor(path: String, armed: bool) -> Node3D:
	var body := Node3D.new()
	add_child(body)
	var visual := Node3D.new()
	visual.rotation_degrees.y = 180.0
	body.add_child(visual)
	var model: Node = (load(path) as PackedScene).instantiate()
	visual.add_child(model)
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("idle")
	player.seek(0.4, true)
	player.pause()
	if armed:
		var skeleton := model.find_child("Skeleton3D", true, false) as Skeleton3D
		for pair: Array in [["WeaponR", "keeper_sword"], ["WeaponL", "keeper_shield"]]:
			var hold := BoneAttachment3D.new()
			hold.bone_name = pair[0]
			skeleton.add_child(hold)
			hold.add_child((load("res://assets/characters/weapons/%s.glb" % pair[1]) as PackedScene).instantiate())
		# 主人公だけを照らす光 (art.md 2 章 HeroLight)
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).layers = 0b11
		var light := OmniLight3D.new()
		light.position = Vector3(0, 2.4, 1.2)
		light.light_color = Color("#D9E2E4")
		light.light_energy = 0.5
		light.omni_range = 3.0
		light.light_cull_mask = 0b10
		body.add_child(light)
	else:
		var swatch := model.find_child("Colors", true, false) as MeshInstance3D
		if swatch != null:
			swatch.visible = false
		for part: String in ["Creel", "Salt", "Shawl", "Skirt"]:
			var mesh := model.find_child(part, true, false) as MeshInstance3D
			if mesh != null:
				mesh.visible = false
	return body


func stand(body: Node3D, at: Vector3, yaw: float = 0.0) -> void:
	body.visible = true
	body.position = root.position + at
	body.rotation_degrees.y = yaw


## 前に置いた部品を片付け、base の高さから組み直す。
func restart(base: float) -> void:
	if root != null:
		root.free()
	root = Node3D.new()
	root.position.y = base
	add_child(root)
	_batches.clear()


static func pick(at: Vector3, salt: float) -> float:
	var s: float = sin(at.x * 12.9898 + at.y * 37.719 + at.z * 78.233 + salt * 43.17) * 43758.5453
	return s - floorf(s)


## 部品を 1 つ置く。variant が負なら位置から決める。床は 90 度ずつの向きも位置から決める。
func put(part: String, at: Vector3, yaw: float = 0.0, variant: int = -1, tall: float = 1.0) -> void:
	var names: Array = table[part]["meshes"]
	var kinds: Array = names.filter(func(n: String) -> bool: return not (n.ends_with("_marks") or n.contains("shard") or variant < 0 and (table[part].get("open_top_only", []) as Array).has(n)))
	if variant < 0:
		variant = int(pick(at, 1.0) * kinds.size())
		if part == "floor_4":
			yaw = 90.0 * floorf(pick(at, 2.0) * 4.0)
		elif part == "floor_2" or part == "parapet_2":
			variant = 0
	var chosen: String = kinds[variant]
	put_mesh(chosen, at, yaw, tall)
	if names.has(chosen + "_marks"):
		put_mesh(chosen + "_marks", at, yaw)


func put_mesh(mesh: String, at: Vector3, yaw: float = 0.0, tall: float = 1.0) -> void:
	# 塩・濡れ・明るさ・ずらし
	var data := Color(0.30 + 0.45 * pick(at, 3.0), 0.30 + 0.45 * pick(at, 4.0), 0.42 + 0.16 * pick(at, 5.0), 0.0)
	if not _batches.has(mesh):
		_batches[mesh] = []
	_batches[mesh].append([Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)) * Basis.from_scale(Vector3(1, tall, 1)), at), data])


## 溜めた部品を MultiMesh にする。
func flush() -> void:
	var tris: int = 0
	var count: int = 0
	for mesh_name: String in _batches:
		var list: Array = _batches[mesh_name]
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_custom_data = true
		multi.mesh = _meshes[mesh_name]
		multi.instance_count = list.size()
		for i: int in list.size():
			multi.set_instance_transform(i, list[i][0])
			multi.set_instance_custom_data(i, list[i][1])
		var node := MultiMeshInstance3D.new()
		node.multimesh = multi
		root.add_child(node)
		tris += list.size() * multi.mesh.surface_get_array_index_len(0) / 3
		count += list.size()
	print("REPORT placed=", count, " batches=", _batches.size(), " tris=", tris)
	_batches.clear()


func look(from: Vector3, target: Vector3, fov: float = 65.0) -> void:
	camera.fov = fov
	camera.position = root.position + from
	camera.look_at(root.position + target)


func shot(size: Vector2i = Vector2i.ZERO) -> Image:
	for i: int in 3:
		await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	if size != Vector2i.ZERO:
		var full: Vector2i = img.get_size()
		var width: int = mini(full.x, full.y * size.x / size.y)
		img = img.get_region(Rect2i((full.x - width) / 2, 0, width, full.y))
		img.resize(size.x, size.y, Image.INTERPOLATE_LANCZOS)
	return img


func save(img: Image, file_name: String) -> void:
	var dir: String = ProjectSettings.globalize_path("res://docs/screenshots/%s" % out_dir)
	DirAccess.make_dir_recursive_absolute(dir)
	var path: String = dir + "/" + file_name + ".png"
	_writes.append(WorkerThreadPool.add_task(func() -> void:
		if img.save_png(path) != OK:
			push_error("画像を書けない: " + path)))
	print("saved ", file_name, " ", img.get_size())


func save_sheet(shots: Array[Image], cols: int, file_name: String) -> void:
	var cell: Vector2i = shots[0].get_size()
	var rows: int = ceili(float(shots.size()) / cols)
	var sheet := Image.create(cols * (cell.x + 4), rows * (cell.y + 4), false, Image.FORMAT_RGB8)
	for i: int in shots.size():
		sheet.blit_rect(shots[i], Rect2i(Vector2i.ZERO, cell), Vector2i((i % cols) * (cell.x + 4), (i / cols) * (cell.y + 4)))
	save(sheet, file_name)
