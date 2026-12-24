extends Node
## 区域を撮り、描画の回数を測る道具。ゲームからは参照しない。1 回の起動で全部撮って自動で終わる。
## 使い方（窓が要るので、godot_lock.py から直接。窓は画面の外に置く。例は src/world/levels/README.md）:
##   res://tools/world/level_shot.tscn '--' --level=sample_a --views=yard:0,2.4,26>0,1.4,0;hall:0,2.4,-10>0,1.5,-22 --top=30,2.8
##   --level=<区域>             撮る区域
##   --views=<名>:<カメラ>><見る点>;…   主人公をカメラの真下の床に立たせて（見える部屋を決めるため）撮る
##   --top=<幅 m>,<高さ>[,<x>,<z>]      その高さで水平に切った見取り図。高さを変えると上の階が見える
##   --all                      部屋を消さずに撮る（見せ消しの効きを比べるとき）
##   --out=<名>                 docs/screenshots/<名>/ に置く
## 「REPORT」の行: 描画の回数・三角形・映像メモリ・見せている部屋。目安は architecture.md 11 章の予算。

const LIMIT_SECONDS := 60.0

var _out: String = "levels"
var _level: LevelRoot
var _camera := Camera3D.new()
var _elapsed: float = 0.0


func _ready() -> void:
	var main := (load("res://src/main/main.tscn") as PackedScene).instantiate()
	main.get_node(^"World/CameraRig/Input").set(&"capture_mouse", false)
	add_child.call_deferred(main)
	_run.call_deferred()


func _process(delta: float) -> void:
	_elapsed += delta
	if _elapsed > LIMIT_SECONDS:
		push_error("level_shot: 時間切れ")
		get_tree().quit(1)


func _run() -> void:
	while Game.get_mode() != Game.Mode.PLAYING:
		await get_tree().process_frame
	_level = Game.get_loader().get_current()
	Game.get_ui().hide()
	add_child(_camera)
	_camera.fov = 65.0
	var player := Game.get_player()
	for enemy: Node in get_tree().get_nodes_in_group(&"enemy"):
		enemy.process_mode = Node.PROCESS_MODE_DISABLED
	var views := _get_arg("--views=")
	_out = _get_arg("--out=") if _get_arg("--out=") != "" else _out
	for view: String in views.split(";", false):
		var points := view.get_slice(":", 1).split(">")
		_camera.position = _to_point(points[0])
		_camera.look_at(_to_point(points[1]))
		player.spawn_at(_level.find_free_spot(Transform3D(Basis.IDENTITY, _camera.position + Vector3.DOWN * 1.4)))
		Game.get_camera().set_override(_camera, 0.0)
		await _shoot(view.get_slice(":", 0))
	var top := _get_arg("--top=")
	if top != "":
		var numbers := top.split_floats(",")
		_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		_camera.size = numbers[0]
		_camera.near = 0.01
		_camera.position = Vector3(numbers[2] if numbers.size() > 3 else 0.0, numbers[1], numbers[3] if numbers.size() > 3 else 0.0)
		_camera.rotation = Vector3(-PI / 2, 0, 0)
		_show_all()
		# カメラの部品は視野角しか写さないので、直接使う。
		Game.get_camera().set_override(null, 0.0)
		_camera.make_current()
		await _shoot("top", true)
	AudioManager.stop_all()
	await get_tree().process_frame
	get_tree().quit(0)


func _shoot(file: String, all: bool = false) -> void:
	for wait: int in 4:
		await get_tree().process_frame
	if all or OS.get_cmdline_user_args().has("--all"):
		_show_all()
	for wait: int in 3:
		await RenderingServer.frame_post_draw
	var folder := ProjectSettings.globalize_path("res://docs/screenshots/%s" % _out)
	DirAccess.make_dir_recursive_absolute(folder)
	get_viewport().get_texture().get_image().save_png("%s/%s_%s.png" % [folder, _level.region_id, file])
	print("REPORT %s %s: 描画 %d 回、三角形 %d、映像メモリ %.0f MB、部屋 %s" % [_level.region_id, file,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, "全部" if all else str(_level.get_seen_from())])


func _show_all() -> void:
	_level.set_process(false)
	(_level.get_node(^"Geometry") as LevelGeometry).show_from([])
	for part: String in ["Props", "Lights"]:
		for child: Node in _level.get_node(part).get_children():
			if child is Node3D:
				(child as Node3D).show()


func _to_point(text: String) -> Vector3:
	var numbers := text.split_floats(",")
	return Vector3(numbers[0], numbers[1], numbers[2])


func _get_arg(prefix: String) -> String:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return ""
