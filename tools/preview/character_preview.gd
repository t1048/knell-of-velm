extends Node3D
## 書き出したキャラクターを Godot で再生して確かめる場面。
## 引数 (-- の後ろ):
##   --character=player   assets/characters/<ID>/<ID>.glb
##   --mode=sheet         コマ並びの画像を docs/screenshots/<out>/ に出して終わる (既定)
##   --mode=demo          待機 -> 走り -> 斬り -> 回避 を、ゲームと同じ速さで進めながら続けて再生して終わる
##   --out=a0             画像を置くフォルダ
##   --weapons=なし        手に持たせる物。none で素手、名前,名前 で右手,左手 (assets/characters/weapons/)。
##                        書かなければ、主人公は直剣と盾、ほかは素手
##   --look=fisher        <ID>_clips.json の looks にある姿 (色と部品の組)。書かなければ最初の姿
##   --color=b --parts=Hood,Salt   色と部品を直接選ぶ (--look より優先。--parts=none で体だけ)
##   --mode=lineup        色違い x 部品の一覧と、暗い所で主人公と並べた遠目の輪郭を撮る (looks のあるキャラクターだけ)
##   --mode=cast          主人公・兵・民・ガルムを 1 列に並べ、種類の見分けを撮る (character_lineup.gd。--character は risen_soldier でよい)
##   --mode=duel          致命の一撃を、主人公の実物と 2 体並べて撮る (crit_victim_* のあるキャラクターだけ)。--distance=1.1,0.9 で正面と背後の距離を変える
##   --mode=herd          6 体を、始まりと速さ (±10%) をずらして並べ、群れで同じ動きに見えないかを撮る (looks のあるキャラクターだけ)
##   --mode=props         主人公の道具と演出のクリップを、実物の鐘・扉・梃子・綱と並べて撮る。--clips=rest,rope などで場面を選ぶ (player_props.gd)
##   --mode=boss          大きい相手 (ボス) を、主人公と並べた大きさ、霧の浅瀬の 10 m と 25 m、握りの拡大で撮る (boss_stage.gd)
##   --mode=layer         歩き・横歩き・後ろ歩きに、盾の構えを上半身だけ重ねて撮る (upper_layer.gd)
##   --mode=moves         敵とボスの技を、data の時刻と前進のとおりに撮る: 構えの見分け、技ごとのコマ並び、移動・崩れ・登場・撃破 (boss_moves.gd)
##   --mode=npc           話せる 3 人を、荷の 4 段階・道具の拡大・主人公や民との並び (明るい所・暗い所・灯鐘のそば) で撮る (npc_stage.gd。--character は eda でよい)
##   --mode=lantern       光る持ち物の敵 (灯持ち) を、灯の強さ 3 段、真っ暗な所の 8・14・25 m、灯鐘や他の敵との並びで撮る (lantern_stage.gd)
##   --mode=lancer        目地の光る槍兵を、点けた・消した姿、握り、2 通りの並び、墓所の暗さの 8・14・25 m、ほかの敵との並びで撮る (lancer_stage.gd)
##   --mode=lancer_moves  槍兵の動きを、目地の強さと判定の形を付けて撮る: 構えの見分け (輪郭、墓所の暗さの 8・14 m)、技、ほかのクリップ、暗い所の死亡 (lancer_moves.gd)
##   --mode=izel          塩の聖女イゼルを、刃 0・50・100%、拡大、待機、並び、聖堂の暗さの 8・14・25 m、下見の歩きとひざまずきで撮る (izel_stage.gd)
##   --mode=oldren        沈王オルドレンを、2 つの段階、胸の光 0・50・100%、弔い布のほどけ、並び、大鐘楼の明るさの 8・14・25 m、座った背中で撮る (oldren_stage.gd)
##   --mode=arms          主人公の武器を直剣と並べて撮る: 並び、溜めの見分け (後ろのカメラから。白黒の輪郭も)、致命で刃が相手を通る所 (weapon_stage.gd。--character は受ける相手 = risen_folk)。--arm=cleaver (,区切りで複数)。--clips=rack で武器 4 つの並び
##   --arm=cleaver        --mode=arms と duel で、主人公の右手に持たせる武器
##   --mode=giant         通路に立つ大型の敵 (鐘割り) を、光る割れ目、主人公・兵・ガルムとの並び、幅 4 m の通路の奥 12 m と 20 m で撮る (giant_stage.gd)
##   --clips=walk_f,death  sheet で撮るクリップを選ぶ
##   --clean              描画の縮小をやめ、MSAA 4x にする (ギザギザが素材のせいか描画の設定のせいかを分ける)
##   --no-shadow          影を切る (細い部品のちらつきが、影のマップのせいかを分ける)
## 体の前は -Z、glb の中のモデルは +Z を向く。ゲームと同じく Visual を Y 180 度回して合わせる。

const COLS: int = 6
const CELL: Vector2i = Vector2i(320, 360)
const TIME_LIMIT_SEC: float = 90.0

var character: String = "player"
var _mode: String = "sheet"
var _out: String = "a0"
var _body: Node3D
var _visual: Node3D
var _player: AnimationPlayer
var _skeleton: Skeleton3D
var _camera: Camera3D
var _clips: Dictionary = {}
var _elapsed: float = 0.0
var _shadow: bool = true
var _weapons: PackedStringArray = []
var _weapons_set: bool = false
var _look_name: String = ""
var _color: String = ""
var _parts: PackedStringArray = []
var _parts_set: bool = false
var only: PackedStringArray = []
var distances: PackedFloat64Array = [1.1, 0.9]
var arm: String = "keeper_sword"
var info: Dictionary = {}
var environment: Environment
var suns: Array[DirectionalLight3D] = []
var floor_mesh: MeshInstance3D


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--character="):
			character = arg.get_slice("=", 1)
		elif arg.begins_with("--mode="):
			_mode = arg.get_slice("=", 1)
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--weapons="):
			_weapons = _names(arg.get_slice("=", 1))
			_weapons_set = true
		elif arg.begins_with("--look="):
			_look_name = arg.get_slice("=", 1)
		elif arg.begins_with("--color="):
			_color = arg.get_slice("=", 1)
		elif arg.begins_with("--parts="):
			_parts = _names(arg.get_slice("=", 1))
			_parts_set = true
		elif arg.begins_with("--distance="):
			distances = arg.get_slice("=", 1).split_floats(",")
		elif arg.begins_with("--arm="):
			arm = arg.get_slice("=", 1)
		elif arg.begins_with("--clips="):
			only = arg.get_slice("=", 1).split(",", false)
		elif arg == "--no-shadow":
			_shadow = false
		elif arg == "--clean":
			get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
			get_viewport().scaling_3d_scale = 1.0
			get_viewport().msaa_3d = Viewport.MSAA_4X
	if not _weapons_set and character == "player":
		_weapons = ["keeper_sword", "keeper_shield"]
	_build_stage()
	if not _load_character():
		get_tree().quit(1)
		return
	_report()
	if _mode == "demo":
		await _run_demo()
	elif _mode == "duel":
		await (load("res://tools/preview/crit_duel.gd") as GDScript).new().run(self)
	elif _mode == "arms":
		await (load("res://tools/preview/weapon_stage.gd") as GDScript).new().run(self)
	elif _mode == "boss":
		await (load("res://tools/preview/boss_stage.gd") as GDScript).new().run(self)
	elif _mode == "giant":
		await (load("res://tools/preview/giant_stage.gd") as GDScript).new().run(self)
	elif _mode == "moves":
		await (load("res://tools/preview/boss_moves.gd") as GDScript).new().run(self)
	elif _mode == "layer":
		await (load("res://tools/preview/upper_layer.gd") as GDScript).new().run(self)
	elif _mode == "props":
		await (load("res://tools/preview/player_props.gd") as GDScript).new().run(self)
	elif _mode == "herd":
		await (load("res://tools/preview/character_lineup.gd") as GDScript).new().herd(self)
	elif _mode == "npc":
		await (load("res://tools/preview/npc_stage.gd") as GDScript).new().run(self)
	elif _mode == "lantern":
		await (load("res://tools/preview/lantern_stage.gd") as GDScript).new().run(self)
	elif _mode == "lancer":
		await (load("res://tools/preview/lancer_stage.gd") as GDScript).new().run(self)
	elif _mode == "lancer_moves":
		await (load("res://tools/preview/lancer_moves.gd") as GDScript).new().run(self)
	elif _mode == "izel":
		await (load("res://tools/preview/izel_stage.gd") as GDScript).new().run(self)
	elif _mode == "oldren":
		await (load("res://tools/preview/oldren_stage.gd") as GDScript).new().run(self)
	elif _mode == "cast":
		await (load("res://tools/preview/character_lineup.gd") as GDScript).new().cast(self)
	elif _mode == "lineup":
		if info.has("looks"):
			await (load("res://tools/preview/character_lineup.gd") as GDScript).new().run(self)
		else:
			push_error("looks が無い: " + character)
	else:
		await _run_sheets()
	get_tree().quit(0)


func _process(delta: float) -> void:
	_elapsed += delta
	if _elapsed > TIME_LIMIT_SEC:
		push_error("時間切れ")
		get_tree().quit(1)


func _build_stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.075, 0.115, 0.135)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.50, 0.66, 0.74)
	env.ambient_light_energy = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.20, 0.29, 0.34)
	sky_mat.sky_horizon_color = Color(0.42, 0.52, 0.55)
	sky_mat.ground_horizon_color = Color(0.20, 0.26, 0.28)
	sky_mat.ground_bottom_color = Color(0.04, 0.06, 0.07)
	sky.sky_material = sky_mat
	env.sky = sky
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.15
	env.fog_enabled = true
	env.fog_light_color = Color(0.12, 0.18, 0.21)
	env.fog_density = 0.02
	var world := WorldEnvironment.new()
	world.environment = env
	environment = env
	add_child(world)
	_add_sun(Vector3(-42, -148, 0), Color(1.0, 0.95, 0.86), 1.7, true)
	_add_sun(Vector3(-25, 35, 0), Color(0.55, 0.80, 0.95), 1.1, false)

	floor_mesh = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(80, 80)
	floor_mesh.mesh = plane
	var shader := Shader.new()
	shader.code = """shader_type spatial;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 g = abs(fract(w.xz * 2.0) - 0.5);
	float line = smoothstep(0.485, 0.495, max(g.x, g.y));
	ALBEDO = mix(vec3(0.060, 0.075, 0.082), vec3(0.17, 0.21, 0.22), line);
	ROUGHNESS = 0.75;
}"""
	var mat := ShaderMaterial.new()
	mat.shader = shader
	floor_mesh.material_override = mat
	add_child(floor_mesh)
	_camera = Camera3D.new()
	_camera.fov = 32.0
	add_child(_camera)
	_camera.make_current()


func _add_sun(degrees: Vector3, color: Color, energy: float, shadow: bool) -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = degrees
	sun.light_color = color
	sun.light_energy = energy
	sun.shadow_enabled = shadow and _shadow
	sun.directional_shadow_max_distance = 20.0
	add_child(sun)
	suns.append(sun)


func _load_character() -> bool:
	var folder: String = "res://assets/characters/%s/" % character
	var scene := load(folder + character + ".glb") as PackedScene
	if scene == null:
		push_error("読めない: " + folder)
		return false
	_body = Node3D.new()
	add_child(_body)
	_visual = Node3D.new()
	_visual.rotation_degrees.y = 180.0
	_body.add_child(_visual)
	var model: Node = scene.instantiate()
	_visual.add_child(model)
	_player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	_skeleton = model.find_child("Skeleton3D", true, false) as Skeleton3D
	if _player == null or _skeleton == null:
		push_error("AnimationPlayer か Skeleton3D が無い")
		return false
	var text: String = FileAccess.get_file_as_string(folder + character + "_clips.json")
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Dictionary:
		info = parsed
		_clips = info.get("clips", {})
	for clip: String in _clips:
		if not _player.has_animation(clip):
			push_error("クリップが無い: " + clip)
			return false
		if _clips[clip].get("loop", false):
			_player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	for i: int in mini(_weapons.size(), 2):
		_attach([&"WeaponR", &"WeaponL"][i], "res://assets/characters/weapons/%s.glb" % _weapons[i])
	return _dress_from_arguments(model)


static func _names(text: String) -> PackedStringArray:
	return PackedStringArray() if text == "none" else text.split(",", false)


## 引数で選んだ姿を、別に置いた同じキャラクターへ着せる。
func dress_as(model: Node) -> void:
	_dress_from_arguments(model)


func _dress_from_arguments(model: Node) -> bool:
	var looks: Dictionary = info.get("looks", {})
	if looks.is_empty():
		return true
	var look_name: String = _look_name if _look_name != "" else str(looks.keys()[0])
	if not looks.has(look_name):
		push_error("looks に無い姿: " + look_name)
		return false
	var color: String = _color if _color != "" else str(looks[look_name]["color"])
	dress(model, info, color, _parts if _parts_set else PackedStringArray(looks[look_name]["parts"]))
	return true


## 色と部品を選ぶ。色の素材は、体の中に隠した Colors メッシュの面が 1 色ずつ持っている。
static func dress(model: Node, table: Dictionary, color: String, parts: PackedStringArray) -> void:
	var swatch := model.find_child("Colors", true, false) as MeshInstance3D
	var material: Material = null
	if swatch != null:                             # 色違いの無いキャラクター (NPC) には、Colors も colors も無い
		swatch.visible = false
		material = swatch.mesh.surface_get_material((table["colors"] as Array).find(color))
	for part: String in [str(table["body"])] + Array(table["parts"]):
		var mesh := model.find_child(part, true, false) as MeshInstance3D
		mesh.visible = part == str(table["body"]) or parts.has(part)
		mesh.set_surface_override_material(0, material)


func _attach(bone: StringName, path: String) -> void:
	if _skeleton.find_bone(bone) < 0 or not ResourceLoader.exists(path):
		push_error("武器を付けられない: " + path)
		return
	hold(_visual, bone, path)


func _report() -> void:
	var head: Vector3 = _bone_position(&"Head")
	var left: Vector3 = _bone_position(&"LeftHand")
	var toes: Vector3 = _bone_position(&"LeftToes")
	var foot: Vector3 = _bone_position(&"LeftFoot")
	print("REPORT bones=", _skeleton.get_bone_count(), " motion_scale=", _skeleton.motion_scale, " head=", head)
	print("REPORT 前(-Z)を向く=", toes.z < foot.z, " 左手が体の左(-X)=", left.x < 0.0)
	for clip: String in _clips:
		var a: Animation = _player.get_animation(clip)
		print("REPORT clip ", clip, " length=", snappedf(a.length, 0.001), " loop=", a.loop_mode, " tracks=", a.get_track_count())
		if _clips[clip].has("speed"):
			_measure_slip(clip)
	for node: Node in _visual.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		var count: int = 0
		for i: int in mesh.get_surface_count():
			count += mesh.surface_get_array_index_len(i) / 3
		print("REPORT mesh ", node.name, " surfaces=", mesh.get_surface_count(), " tris=", count, " aabb=", mesh.get_aabb().size)


## その場の走り・歩きを speed で進めたとき、足が床に着いている間に床の上で動いた距離 (mm)。
## コマの間 (1 コマを 4 等分) も測る。edge は着地・離地の前後 1 コマを含む値、mid は含まない値。
func _measure_slip(clip: String) -> void:
	var speed: float = float(_clips[clip]["speed"])
	var length: float = _player.get_animation(clip).length
	var steps: int = 84
	var heading: float = deg_to_rad(float(_clips[clip].get("heading", 0.0)))      # 進む向き。+ = 体の左
	var way := Vector3(-sin(heading), 0.0, -cos(heading))
	for bone: StringName in [&"LeftToes", &"RightToes"]:
		var rest: float = _skeleton.get_bone_global_rest(_skeleton.find_bone(bone)).origin.y
		var track: Array[float] = []
		for i: int in steps + 1:
			pose(clip, length * i / steps)
			var now: Vector3 = _bone_position(bone)
			var along: float = now.dot(way) + speed * length * i / steps
			if now.y - rest < 0.004:
				# 周の終わりの着地は次の周のものなので、1 周ぶん戻してそろえる
				track.append(along)
		var runs: Array[PackedFloat32Array] = [PackedFloat32Array()]
		for i: int in track.size():
			if i > 0 and absf(track[i] - track[i - 1]) > 0.10:
				runs.append(PackedFloat32Array())
			runs[-1].append(track[i])
		for r: PackedFloat32Array in runs:
			var inner: PackedFloat32Array = r.slice(4, maxi(4, r.size() - 4))
			print("REPORT slip ", clip, " ", bone, " edge=", _extent_mm(r), " mid=", _extent_mm(inner), " mm samples=", r.size())


func _extent_mm(values: PackedFloat32Array) -> float:
	if values.is_empty():
		return 0.0
	var sorted: PackedFloat32Array = values.duplicate()
	sorted.sort()
	return snappedf((sorted[-1] - sorted[0]) * 1000.0, 0.1)


func get_body() -> Node3D:
	return _body


func get_skeleton() -> Skeleton3D:
	return _skeleton


func show_weapons(shown: bool) -> void:
	for holder: Node in _skeleton.find_children("*", "BoneAttachment3D", true, false):
		(holder as BoneAttachment3D).visible = shown


func get_model() -> Node:
	return _visual.get_child(0)


func set_fov(degrees: float) -> void:
	_camera.fov = degrees


func _bone_position(bone: StringName) -> Vector3:
	return _skeleton.global_transform * _skeleton.get_bone_global_pose(_skeleton.find_bone(bone)).origin


func look(azimuth: float, height: float, distance: float, target: Vector3) -> void:
	# azimuth 0 = 正面 (体の前 -Z の側)、90 = 体の左、180 = 背中
	var a: float = deg_to_rad(azimuth)
	_camera.position = target + Vector3(-sin(a) * distance, height, -cos(a) * distance)
	_camera.look_at(target)
	_camera.reset_physics_interpolation()          # しないと、前の位置から動いている途中が写る


func shot(size: Vector2i) -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	var full: Vector2i = img.get_size()
	var width: int = mini(full.x, full.y * size.x / size.y)
	img = img.get_region(Rect2i((full.x - width) / 2, 0, width, full.y))
	img.resize(size.x, size.y, Image.INTERPOLATE_LANCZOS)
	return img


func save(shots: Array[Image], cols: int, file_name: String) -> void:
	var cell: Vector2i = shots[0].get_size()
	var rows: int = ceili(float(shots.size()) / cols)
	var sheet := Image.create(cols * (cell.x + 4), rows * (cell.y + 4), false, Image.FORMAT_RGB8)
	for i: int in shots.size():
		sheet.blit_rect(shots[i], Rect2i(Vector2i.ZERO, cell), Vector2i((i % cols) * (cell.x + 4), (i / cols) * (cell.y + 4)))
	var dir: String = ProjectSettings.globalize_path("res://docs/screenshots/%s" % _out)
	DirAccess.make_dir_recursive_absolute(dir)
	print("SAVED ", dir + "/" + file_name, " err=", sheet.save_png(dir + "/" + file_name))


func pose(clip: String, time: float) -> void:
	_player.play(clip)
	_player.seek(time, true)
	_player.pause()


func _run_sheets() -> void:
	var first: String = _clips.keys()[0]
	pose(first, 0.0)
	var views: Array[Image] = []
	for azimuth: float in [0.0, 40.0, 90.0, 180.0]:
		look(azimuth, 0.25, 4.0, Vector3(0, 0.92, 0))
		views.append(await shot(Vector2i(440, 720)))
	save(views, 4, "godot_%s_views.png" % character)
	views.clear()
	look(-50.0, 0.1, 1.0, _bone_position(&"WeaponR"))
	views.append(await shot(Vector2i(560, 560)))
	look(160.0, 0.25, 1.0, _bone_position(&"WeaponL") + Vector3(0, 0, 0))
	views.append(await shot(Vector2i(560, 560)))
	look(25.0, 0.0, 1.5, Vector3(0, 1.5, 0) if character == "player" else _bone_position(&"Head") + Vector3(0, 0.08, 0))
	views.append(await shot(Vector2i(560, 560)))
	look(200.0, 1.0, 3.2, Vector3(0, 1.1, 0))
	views.append(await shot(Vector2i(560, 560)))
	save(views, 4, "godot_%s_close.png" % character)
	for clip: String in _clips:
		if not only.is_empty() and not only.has(clip):
			continue
		var shots: Array[Image] = []
		var length: float = _player.get_animation(clip).length
		var looped: bool = _clips[clip].get("loop", false)
		for azimuth: float in [35.0, 90.0]:
			for i: int in COLS * 2:
				pose(clip, length * i / (COLS * 2.0 if looped else COLS * 2.0 - 1.0))
				look(azimuth, 0.35, 4.2, Vector3(0, 0.95, 0))
				shots.append(await shot(CELL))
		save(shots, COLS, "godot_clip_%s.png" % clip)


func hold(body: Node3D, bone: StringName, path: String) -> void:
	var holder := BoneAttachment3D.new()
	body.find_child("Skeleton3D", true, false).add_child(holder)
	holder.bone_name = bone
	holder.add_child((load(path) as PackedScene).instantiate())


## 体を実際に進めながら続けて再生する。--write-movie と一緒に使うと動画になる。
func _run_demo() -> void:
	var plan: Array[Array] = [["idle", 2.0], ["run_f", 2.1], ["sword_light_1", 0.95], ["idle", 0.6], ["dodge_f", 0.70], ["run_f", 1.4], ["dodge_f", 0.70], ["sword_light_1", 0.95], ["idle", 1.0]]
	var x: float = 0.0
	for pass_index: int in 2:
		_body.position = Vector3.ZERO
		for step: Array in plan:
			var clip: String = step[0]
			var info: Dictionary = _clips[clip]
			_player.play(clip, 0.10)
			_player.seek(0.0)
			var start: float = _body.position.z
			var time: float = 0.0
			while time < float(step[1]):
				await get_tree().process_frame
				time += get_process_delta_time()
				_body.position.z = start - _travel(info, time)
				x = _body.position.z
				if pass_index == 0:
					look(150.0, 0.95, 4.4, Vector3(0, 1.0, x))
				else:
					look(62.0, 0.35, 4.6, Vector3(0, 0.95, x))


func _travel(info: Dictionary, time: float) -> float:
	if info.has("speed"):
		return float(info["speed"]) * time
	if info.has("lunge"):
		var l: Array = info["lunge"]
		return float(l[2]) * clampf((time - float(l[0])) / (float(l[1]) - float(l[0])), 0.0, 1.0)
	if info.has("travel"):
		var points: Array = info["travel"]
		for i: int in range(1, points.size()):
			if time < float(points[i][0]):
				var w: float = inverse_lerp(float(points[i - 1][0]), float(points[i][0]), time)
				return float(info["distance"]) * lerpf(float(points[i - 1][1]), float(points[i][1]), w)
		return float(info["distance"])
	return 0.0
