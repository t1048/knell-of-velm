class_name TitleBackdrop
extends Control
## 題の画面の背景。遊びの部品（大鐘楼・沈み街・岸の石・灯鐘・主人公）で組んだ、ゆっくり動く場面（docs/design/ui.md 6.1）。
## 遊びの世界とは別の SubViewport に描く。部品は裏で読み、そろったら暗がりから現れる。文字と操作はそれを待たない。

const WORLD := "res://assets/world/common/%s.glb"
const WEAPON := "res://assets/characters/weapons/%s.glb"
const WAVES := "res://assets/world/shared/water_normal.png"
const FAR := "res://assets/world/shared/kit_far.tres"
const SEA := preload("res://src/ui/title/title_sea.gdshader")
const MIST := preload("res://src/ui/title/title_mist.gdshader")

const APPEAR_SECONDS := 1.6
const SHADE := 0.62  ## 左の文字の後ろを暗くする濃さ
const HERO_LAYERS := 0b11  ## 主人公だけを照らす光のための層 2（art.md 2 章）
const HAZE := Color("2e434c")
const TOWER := Vector3(47, -3, -225)
const TOWER_SHARE := 0.62  ## 頂の鐘まで画面に入る大きさ
const PIER := 1.2  ## 桟橋の床の高さ。海面は 0
const HERO := Vector3(2.35, PIER, -1.2)
const HERO_YAW := -8.0
const BELL := Vector3(5.5, PIER, -5.0)
const CAMERA := Vector3(0.2, 2.95, 4.6)
const LOOK := Vector3(1.35, 3.1, -6.0)
const FOV := 46.0
const DRIFT := Vector3(0.16, 0.07, 0.0)  ## カメラがゆっくり揺れる幅 m
const DRIFT_SECONDS := 26.0
## 置く部品: [ファイル, メッシュ, 位置, 向き 度, 大きさ]
const PIECES: Array[Array] = [
	["floor_4", "floor_4_a", Vector3(2, PIER, 0), 0.0, 1.0],
	["floor_4", "floor_4_b", Vector3(6, PIER, 0), 90.0, 1.0],
	["floor_4", "floor_4_c", Vector3(2, PIER, 4), 180.0, 1.0],
	["floor_4", "floor_4_a", Vector3(6, PIER, 4), 270.0, 1.0],
	["floor_4", "floor_4_b", Vector3(6, PIER, -4), 0.0, 1.0],
	["floor_4", "floor_4_c", Vector3(-2, PIER, 4), 90.0, 1.0],
	["rock_4", "rock_4_c", Vector3(3.4, -0.5, -3.6), 40.0, 1.0],
	["floor_4", "floor_4_a", Vector3(10, PIER, -4), 180.0, 1.0],
	["floor_4", "floor_4_b", Vector3(10, PIER, 0), 90.0, 1.0],
	["wall_broken_4", "wall_broken_4_a", Vector3(10.2, PIER, -5.6), 180.0, 1.0],
	["rock_4", "rock_4_a", Vector3(7.0, -2.4, -8.0), 40.0, 1.0],
	["rubble_2", "rubble_2_c", Vector3(7.9, PIER, -4.4), 30.0, 0.9],
]

var _view := SubViewport.new()
var _picture := TextureRect.new()
var _camera := Camera3D.new()
var _bell: Node3D
var _halo_time: float = 0.0
var _waiting: PackedStringArray = []
var _built: bool = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dark := ColorRect.new()
	dark.color = UiStyle.PANEL
	dark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dark.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dark)
	_view.own_world_3d = true
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_view.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	_view.positional_shadow_atlas_size = 1024
	add_child(_view)
	_picture.texture = _view.get_texture()
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_picture.modulate.a = 0.0
	_picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_picture)
	_picture.add_child(_make_shade())
	_fit()
	get_window().size_changed.connect(_fit)
	Settings.changed.connect(func(_key: StringName) -> void: _fit())
	# 後ろの遊びの世界は、この間は描かない
	get_viewport().disable_3d = true
	for path: String in _get_paths():
		if ResourceLoader.load_threaded_request(path) == OK:
			_waiting.append(path)


## 読んでいる途中で消えるときは、読み終わりを待って受け取る。
func _exit_tree() -> void:
	get_viewport().disable_3d = false
	for path: String in _waiting:
		ResourceLoader.load_threaded_get(path)
	_waiting.clear()
	if not _built:
		_camera.free()  # まだ木に入れていない


func _process(delta: float) -> void:
	if not _built:
		for path: String in _waiting:
			if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				return
		_build()
		return
	_picture.modulate.a = move_toward(_picture.modulate.a, 1.0, delta / APPEAR_SECONDS)
	_halo_time += delta
	var turn := _halo_time / DRIFT_SECONDS * TAU
	_camera.position = CAMERA + DRIFT * Vector3(sin(turn), sin(turn * 2.0) * 0.5, 0.0)
	_camera.look_at(LOOK)
	_bell.rotation.x = deg_to_rad(1.6) * sin(_halo_time * TAU / 2.4)


## 窓の画素の数に合わせる。描画の細かさは、遊びと同じ設定に従う。
func _fit() -> void:
	_view.size = get_window().size.max(Vector2i(64, 64))
	_view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
	_view.scaling_3d_scale = clampf(float(Settings.get_value(&"video/render_scale")), 0.5, 1.0)


func _make_shade() -> TextureRect:
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.32, 0.62])
	ramp.colors = PackedColorArray([Color(UiStyle.PANEL, SHADE), Color(UiStyle.PANEL, SHADE * 0.75), Color(UiStyle.PANEL, 0.0)])
	var texture := GradientTexture2D.new()
	texture.gradient = ramp
	texture.width = 256
	texture.height = 4
	var shade := TextureRect.new()
	shade.texture = texture
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	return shade


func _get_paths() -> PackedStringArray:
	var paths := PackedStringArray([WORLD % "far_tower", WORLD % "far_town", WORLD % "rest_bell", WAVES, FAR,
			AnimDriver.MODEL_PATH % ["player", "player"], WEAPON % "keeper_sword", WEAPON % "keeper_shield"])
	for row: Array in PIECES:
		if not paths.has(WORLD % row[0]):
			paths.append(WORLD % row[0])
	return paths


# --- 場面 ---

func _build() -> void:
	_built = true
	var held: Array[Resource] = []  # 組み終わるまで解放させない
	for path: String in _waiting:
		held.append(ResourceLoader.load_threaded_get(path))
	_waiting.clear()
	_build_air()
	_build_sea()
	var haze := (load(FAR) as ShaderMaterial).duplicate() as ShaderMaterial
	haze.set_shader_parameter(&"haze", Color("3d535c"))
	haze.set_shader_parameter(&"haze_high", 20.0)
	haze.set_shader_parameter(&"moon", Vector3(-0.75, 0.5, 0.15))
	_add_mesh("far_tower", "far_tower_a", TOWER, 20.0, TOWER_SHARE).material_override = haze
	_add_mesh("far_town", "far_town_a", Vector3(150, 0, -190), -60.0, 1.0).material_override = haze
	for row: Array in PIECES:
		_add_mesh(row[0], row[1], row[2], row[3], row[4])
	_build_bell()
	_build_hero()
	_camera.fov = FOV
	_camera.far = 500.0
	_view.add_child(_camera)
	_camera.make_current()


## 夜の海霧（art.md 4 章の区域 A）。月は塔の左の奥に置き、海に光の道を作る。
func _build_air() -> void:
	var sky_look := ProceduralSkyMaterial.new()
	sky_look.sky_top_color = Color("0c1720")
	sky_look.sky_horizon_color = Color("40565e")
	sky_look.ground_bottom_color = Color("0e2026")
	sky_look.ground_horizon_color = Color("40565e")
	sky_look.sun_angle_max = 8.0
	sky_look.sun_curve = 0.09
	var sky := Sky.new()
	sky.sky_material = sky_look
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	var air := Environment.new()
	air.background_mode = Environment.BG_SKY
	air.sky = sky
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.ambient_light_color = Color("8ca2ab")
	air.ambient_light_energy = 0.5
	air.tonemap_mode = Environment.TONE_MAPPER_AGX
	air.tonemap_exposure = 1.15
	air.fog_enabled = true
	air.fog_mode = Environment.FOG_MODE_DEPTH
	air.fog_light_color = HAZE
	air.fog_density = 0.92
	air.fog_depth_begin = 18.0
	air.fog_depth_end = 170.0
	air.fog_depth_curve = 1.3
	air.fog_sky_affect = 0.25
	var world := WorldEnvironment.new()
	world.environment = air
	Settings.follow_air(air)
	_view.add_child(world)
	_add_sun(Vector3(-16, 158, 0), Color("dde5e8"), 1.1, true)
	_add_sun(Vector3(-42, -40, 0), Color("9db4be"), 0.45, false)
	var moon := _add_sun(Vector3(-17, 160, 0), Color("dde5e8"), 0.55, false)  # 空に見える円と暈だけ
	moon.sky_mode = DirectionalLight3D.SKY_MODE_SKY_ONLY
	moon.light_angular_distance = 1.2


func _add_sun(degrees: Vector3, color: Color, energy: float, shadow: bool) -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = degrees
	sun.light_color = color
	sun.light_energy = energy
	sun.shadow_enabled = shadow
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 22.0
	sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	_view.add_child(sun)
	return sun


func _build_sea() -> void:
	var look := ShaderMaterial.new()
	look.shader = SEA
	look.set_shader_parameter(&"waves", load(WAVES))
	look.set_shader_parameter(&"center", Vector2(TOWER.x, TOWER.z))
	var plane := PlaneMesh.new()
	plane.size = Vector2(700, 420)
	var sea := MeshInstance3D.new()
	sea.mesh = plane
	sea.material_override = look
	sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sea.position = Vector3(0, 0, -190)
	_view.add_child(sea)
	# 近いほど薄い霧を、奥から 3 枚。いちばん奥は、塔の裾が海に溶けるようにむらを減らす
	for row: Array in [[Vector3(30, 8, -190), Vector2(460, 24), 0.8, 0.006, 0.6], [Vector3(-14, 4, -62), Vector2(170, 10), 0.42, -0.009, 0.0],
			[Vector3(10, 2.2, -30), Vector2(90, 5), 0.28, 0.014, 0.0]]:
		var mist := ShaderMaterial.new()
		mist.shader = MIST
		mist.set_meta(&"flat_ok", "計算だけで描く題の霧の板")
		mist.set_shader_parameter(&"strength", row[2])
		mist.set_shader_parameter(&"speed", row[3])
		mist.set_shader_parameter(&"seed", float(row[0].z))
		mist.set_shader_parameter(&"evenness", row[4])
		var quad := QuadMesh.new()
		quad.size = row[1]
		var sheet := MeshInstance3D.new()
		sheet.mesh = quad
		sheet.material_override = mist
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sheet.position = row[0]
		_view.add_child(sheet)


func _add_mesh(file: String, mesh_name: String, at: Vector3, yaw: float, share: float) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.mesh = PartBatch.find_mesh(load(WORLD % file) as PackedScene, mesh_name)
	piece.position = at
	piece.rotation_degrees.y = yaw
	piece.scale = Vector3.ONE * share
	_view.add_child(piece)
	return piece


## 灯の入った灯鐘。光の値は assets/world/parts.json の rest_bell と同じ。
func _build_bell() -> void:
	var stand := (load(WORLD % "rest_bell") as PackedScene).instantiate() as Node3D
	stand.position = BELL
	(stand.find_child("rest_bell_crust", true, false) as Node3D).visible = false
	_view.add_child(stand)
	_bell = stand.find_child("rest_bell_bell", true, false) as Node3D
	var flame := OmniLight3D.new()
	flame.position = BELL + Vector3(0, 1.1, 0)
	flame.light_color = Color("ffb765")
	flame.light_energy = 2.4
	flame.omni_range = 14.0
	flame.shadow_enabled = true
	_view.add_child(flame)


func _build_hero() -> void:
	var hero := Node3D.new()
	hero.position = HERO
	hero.rotation_degrees.y = HERO_YAW
	_view.add_child(hero)
	var body := AnimDriver.new()
	hero.add_child(body)
	body.setup(&"player")
	body.attach_weapon(&"WeaponR", load(WEAPON % "keeper_sword") as PackedScene)
	body.attach_weapon(&"WeaponL", load(WEAPON % "keeper_shield") as PackedScene)
	body.play_loop(&"idle")
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).layers = HERO_LAYERS
	var light := OmniLight3D.new()
	light.position = Vector3(0, 2.7, 0.35)
	light.light_color = Color("d9e2e4")
	light.light_energy = 0.7
	light.omni_range = 3.0
	light.light_cull_mask = 0b10
	hero.add_child(light)
