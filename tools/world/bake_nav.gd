extends SceneTree
## 区域のナビゲーションのメッシュを焼く道具。ゲームからは参照しない。
## 使い方（godot.ps1 で。PowerShell では -- を引用符で囲む）:
##   --script res://tools/world/bake_nav.gd '--' --scene=res://src/main/test_room.tscn --out=res://src/main/test_room_nav.tres
## Geometry の衝突の形（world と world_low）から作り、.tres に書く。初めて焼くときは、シーンが .tres を指していても
## 読み込みのエラーが 1 回出る。もう一度走らせると消える。地形を変えたら焼き直す。

## 目の細かさ（横・縦）m。地図の側は EnemyDirector が合わせる。同じ地図につながる区域どうしは同じ値にする
const CELL := Vector2(0.15, 0.05)
const LIMIT_SECONDS := 100.0


func _initialize() -> void:
	create_timer(LIMIT_SECONDS).timeout.connect(func() -> void:
		printerr("ERROR: bake_nav: 時間切れ")
		quit(1))
	_run.call_deferred()


func _run() -> void:
	var scene := load(_get_arg("--scene=")) as PackedScene
	var out := _get_arg("--out=")
	if scene == null or out == "":
		printerr("ERROR: bake_nav: --scene と --out が要る")
		quit(1)
		return
	var level := scene.instantiate()
	level.set_script(null)  # 敵や主人公を置かせない
	var geometry := level.get_node(^"Geometry")
	level.remove_child(geometry)
	level.free()
	root.add_child(geometry)
	await physics_frame
	var mesh := bake(geometry)
	var error := ResourceSaver.save(mesh, out)
	print("bake_nav: 多角形 %d、頂点 %d、保存 %s → %s" % [
		mesh.get_polygon_count(), mesh.get_vertices().size(), error_string(error), out])
	geometry.free()
	quit(0 if error == OK and mesh.get_polygon_count() > 0 else 1)


## 木に入っている geometry の下の、衝突の形から作る。build_level.gd も使う。
static func bake(geometry: Node) -> NavigationMesh:
	var mesh := NavigationMesh.new()
	mesh.cell_size = CELL.x
	mesh.cell_height = CELL.y
	mesh.agent_radius = 0.45
	mesh.agent_height = 1.8
	mesh.agent_max_climb = 0.4  # 0.35 m の段を、高さの刻みの丸めで落とさない
	mesh.agent_max_slope = 46.0
	mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	mesh.geometry_collision_mask = 0b11
	var source := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(mesh, source, geometry)
	NavigationServer3D.bake_from_source_geometry_data(mesh, source)
	return mesh


func _get_arg(prefix: String) -> String:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return ""
