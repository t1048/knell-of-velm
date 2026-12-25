extends SceneTree
## 部屋の表から、区域の地形と、敵の歩く範囲（ナビ）を組む道具。ゲームからは参照しない。
## 使い方（godot.ps1 で。PowerShell では -- を引用符で囲む）:
##   --script res://tools/world/build_level.gd '--' --rooms=res://src/world/levels/_sample/sample_a_rooms.json
## <名前>_rooms.json の隣に、<名前>_geometry.scn（根は LevelGeometry）と <名前>_nav.res を書く。境の通路（side を書いた表）はナビ無し。
## 表の誤りは「ERROR: 部屋 …」で全部並べ、1 つでもあれば何も書かずに終了コード 1。

const Plan := preload("res://tools/world/level_plan.gd")
const Nav := preload("res://tools/world/bake_nav.gd")
const Ground := preload("res://tools/world/level_ground.gd")
const Town := preload("res://tools/world/level_town.gd")
const KIT := "res://assets/world/shared/kit.tres"
const SMALL: Array[String] = ["parapet_2", "rubble_2", "read_slab", "chain_4"]  ## 高さが低く、遠くでは描かない部品
const SHELL: Array[String] = ["floor_2", "floor_4", "roof_4", "roof_ridge_4", "canal_4", "vault_4"]  ## 提灯と灯鐘の影に描かない部品（FireLight.SHELL_LAYER）
const SMALL_HEIGHT := 1.5  ## これより低い部品も小物とみなす m（床は除く）
const LIMIT_SECONDS := 100.0


func _initialize() -> void:
	create_timer(LIMIT_SECONDS).timeout.connect(func() -> void:
		printerr("ERROR: build_level: 時間切れ")
		quit(1))
	_run.call_deferred()


func _run() -> void:
	var paths := PackedStringArray()
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--rooms="):
			paths.append_array(arg.trim_prefix("--rooms=").split(",", false))
	var failed := paths.is_empty()
	if failed:
		printerr("ERROR: build_level: --rooms=<表のパス> が要る（, で続けて書ける）")
	for path: String in paths:
		failed = not await _build(path) or failed
	quit(1 if failed else 0)


func _build(path: String) -> bool:
	var plan := Plan.new()
	if not path.ends_with("_rooms.json") or not plan.read(path):
		for line: String in plan.errors:
			printerr("ERROR: ", line)
		printerr("ERROR: build_level: %s は組めない（名前は _rooms.json で終わる）" % path)
		return false
	var base := path.trim_suffix("_rooms.json")
	var geometry := LevelGeometry.new()
	geometry.name = "Geometry"
	geometry.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var walkable := Node3D.new()
	var triangles := 0
	var batches := 0
	var solids := 0
	if plan.ground != null:  # 地面は部屋と一緒に消さない。遠くの崖まで続いて見えるため
		var ground := Ground.new(plan.ground, plan.ground_row)
		var land := ground.build(load(plan.kit if plan.kit != "" else KIT) as Material)
		_add(geometry, geometry, land)
		for tile: Node in land.get_children():
			tile.owner = geometry
		triangles += ground.triangles
		for room: Plan.Room in plan.rooms:
			room.solids.append_array(ground.get_solids(room.id))
	if not plan.sea_row.is_empty():
		_add(geometry, geometry, Town.make_sea(plan))
	for room: Plan.Room in plan.rooms:
		geometry.rooms[room.id] = room.box
		geometry.sees[room.id] = room.sees
		if room.side != &"":
			geometry.sides[room.id] = room.side
		var node := Node3D.new()
		node.name = room.id
		_add(geometry, geometry, node)
		var looks := Node3D.new()
		looks.name = "Looks"
		_add(geometry, node, looks)
		for mesh_name: String in room.places:
			var split := _split_places(room, room.places[mesh_name])
			for index: int in split.size():
				var batch := _make_batch(plan, room, mesh_name, split[index])
				if index > 0:
					batch.name = "%s_part%d" % [mesh_name, index]
				_add(geometry, looks, batch)
				batches += 1
				triangles += int(plan.parts[batch.get_meta(&"id")]["triangles"][mesh_name]) * (batch.places.size() / PartBatch.STRIDE)
				batch.remove_meta(&"id")
		_add(geometry, looks, _make_occluder(room))
		if not room.soffits.is_empty():
			_add(geometry, looks, _make_soffits(plan, room))
		if not room.faces.is_empty():
			_add(geometry, looks, Town.make_faces(room, load(plan.kit if plan.kit != "" else KIT) as Material))
		if not room.water.is_empty():
			var look := "roofed_material" if room.roof.has_volume() and plan.sea_row.has("roofed_material") else "shallow_material"
			_add(geometry, looks, Town.make_canal(plan, room, plan.sea_row["y"], load(plan.sea_row[look]) as Material))
		if room.roof.has_volume():
			_add(geometry, looks, _make_roof(room.roof))
		for body: StaticBody3D in _make_bodies(room):
			if plan.ground_row.has("sea"):  # 足が水に入ったかを見分ける（WaterFeet）
				body.set_meta(&"water_y", float(plan.ground_row["sea"]))
			solids += body.get_child_count()
			if room.nav and not body.has_meta(&"far"):
				walkable.add_child(body.duplicate())
			_add(geometry, node, body)
			for shape: Node in body.get_children():
				shape.owner = geometry
	var packed := PackedScene.new()
	var error := packed.pack(geometry)
	if error == OK:
		error = ResourceSaver.save(packed, base + "_geometry.scn", ResourceSaver.FLAG_COMPRESS)
	var is_gate := not geometry.sides.is_empty()
	geometry.free()
	print("build_level %s: 部屋 %d、部品 %d、束 %d、三角形 %d、当たり %d、保存 %s" % [
		path.get_file(), plan.rooms.size(), plan.count, batches, triangles, solids, error_string(error)])
	if is_gate:  # 境の通路にはナビを作らない（敵は入口で戻る）
		walkable.free()
		return error == OK
	if not plan.cuts.is_empty():
		walkable.add_child(_make_cuts(plan.cuts))
	root.add_child(walkable)
	await physics_frame
	var mesh := Nav.bake(walkable)
	walkable.free()
	if mesh.get_polygon_count() > 0:
		error = maxi(error, ResourceSaver.save(mesh, base + "_nav.res")) as Error
	print("build_level %s: ナビの多角形 %d" % [path.get_file(), mesh.get_polygon_count()])
	return error == OK


## 扉と壊れる壁の所に、ナビを焼く間だけ置く箱。道は、開いたときに扉の側（WorldPart.add_passage）がつなぐ。
func _make_cuts(cuts: Array[AABB]) -> StaticBody3D:
	var body := StaticBody3D.new()
	for cut: AABB in cuts:
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		(shape.shape as BoxShape3D).size = cut.size
		shape.position = cut.get_center()
		body.add_child(shape)
	return body


func _add(owner_node: Node, parent: Node, child: Node) -> void:
	parent.add_child(child)
	child.owner = owner_node


## 部品の並びを、表の cells のます目ごとに分ける。束は丸ごと描くか描かないかなので、広い部屋では、
## カメラの後ろと、灯の届かない所の分まで数えられる。分けると、描く回数は増え、三角形は減る。
func _split_places(room: Plan.Room, places: PackedFloat32Array) -> Array[PackedFloat32Array]:
	if room.cells <= 0.0:
		return [places]
	var cells: Dictionary[Vector2i, PackedFloat32Array] = {}
	for first: int in range(0, places.size(), PartBatch.STRIDE):
		var spot := Vector2(places[first + 3] - room.box.position.x, places[first + 11] - room.box.position.z)
		var last := (Vector2(room.box.size.x, room.box.size.z) / room.cells).ceil() - Vector2.ONE
		var cell := Vector2i((spot / room.cells).floor().clamp(Vector2.ZERO, last))
		if not cells.has(cell):
			cells[cell] = PackedFloat32Array()
		cells[cell].append_array(places.slice(first, first + PartBatch.STRIDE))
	var split: Array[PackedFloat32Array] = []
	split.assign(cells.values())
	return split


func _make_batch(plan: Plan, room: Plan.Room, mesh_name: String, places: PackedFloat32Array) -> PartBatch:
	var part := room.part_of[mesh_name]
	var batch := PartBatch.new()
	batch.name = mesh_name
	batch.part = load(plan.parts[part]["scene"]) as PackedScene
	batch.mesh_name = mesh_name
	batch.places = places
	batch.set_meta(&"id", part)
	var mesh := PartBatch.find_mesh(batch.part, mesh_name)
	if plan.kit != "" and mesh.get_surface_count() == 1 and mesh.surface_get_material(0).resource_path == KIT:
		batch.material_override = load(plan.kit) as Material
	# 限度は束の真ん中からの距離なので、部屋の大きさの半分を足す。
	var small := part in SMALL or not part.begins_with("floor") and mesh.get_aabb().size.y < SMALL_HEIGHT
	batch.visibility_range_end = (plan.draw.y if small else plan.draw.x) + room.box.size.length() / 2.0
	if part in SHELL:
		batch.layers = FireLight.SHELL_LAYER
	if plan.parts[batch.get_meta(&"id")].get("flat", false):  # 床に薄く乗る物。影は見えない
		batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return batch


func _make_roof(box: AABB) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = box.size
	var node := MeshInstance3D.new()
	node.name = "Roof"
	node.mesh = mesh
	node.position = box.get_center()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return node


## 床と壁の箱を 1 つの遮る形にまとめる。箱より少し小さくして、壁に接した物を消さない。
func _make_occluder(room: Plan.Room) -> RoomOccluder:
	var vertices := PackedVector3Array()
	var indices := PackedInt32Array()
	for wall: Dictionary in room.walls:
		var half: Vector3 = (wall["size"] as Vector3) / 2.0 - Vector3.ONE * 0.05
		var first := vertices.size()
		for i: int in 8:
			vertices.append((wall["at"] as Transform3D) * Vector3(
					half.x if i & 1 else -half.x, half.y if i & 2 else -half.y, half.z if i & 4 else -half.z))
		for i: int in [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]:
			indices.append(first + i)
	var node := RoomOccluder.new()
	node.name = "Occluder"
	node.vertices = vertices
	node.indices = indices
	return node


## 口の上の壁の、下の面。壁の部品には下の面が無く、下から見上げると中が抜けて見える。頂点の値は kit.gdshader の決まり。
func _make_soffits(plan: Plan, room: Plan.Room) -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for box: AABB in room.soffits:
		var a := box.position
		var b := box.end
		for corner: Vector2 in [Vector2(a.x, a.z), Vector2(b.x, b.z), Vector2(b.x, a.z), Vector2(a.x, a.z), Vector2(a.x, b.z), Vector2(b.x, b.z)]:
			tool.set_normal(Vector3.DOWN)
			tool.set_tangent(Plane(1, 0, 0, 1))
			tool.set_color(Color(0.7, 0.4, 0.15, 0.0))
			tool.set_uv(Vector2(a.x, a.z))
			tool.set_uv2(Vector2(0, 2))
			tool.add_vertex(Vector3(corner.x, a.y, corner.y))
	tool.set_material(load(plan.kit if plan.kit != "" else KIT) as Material)
	var node := MeshInstance3D.new()
	node.name = "Soffits"
	node.mesh = tool.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## 当たりは、層と床の材質の組ごとに体 1 つ。
func _make_bodies(room: Plan.Room) -> Array[StaticBody3D]:
	var bodies: Dictionary[String, StaticBody3D] = {}
	for solid: Dictionary in room.solids:
		var far: bool = not solid.get("nav", true)
		var key := "Body_%s_%s%s" % [solid["layer"], solid["surface"], "_far" if far else ""]
		if not bodies.has(key):
			var body := StaticBody3D.new()
			body.name = key
			body.collision_layer = solid["layer"]
			body.collision_mask = 0
			body.set_meta(&"surface", StringName(solid["surface"] as String))
			if far:
				body.set_meta(&"far", true)
			bodies[key] = body
		var shape := CollisionShape3D.new()
		shape.shape = solid["shape"]
		shape.transform = solid["at"]
		bodies[key].add_child(shape, true)
	var list: Array[StaticBody3D] = []
	list.assign(bodies.values())
	return list
