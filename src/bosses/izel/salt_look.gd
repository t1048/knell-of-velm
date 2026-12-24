class_name SaltLook
extends RefCounted
## イゼルの塩の形: 突き出る結晶の株、飛ぶ結晶、床のひび。全部コードで作り、画像は使わない。材質は同じフォルダの .gdshader。
## シェーダーは初めの 1 回だけ読んで持つ。裏のスレッドで読まれないように、preload はしない（SaltWarmUp が、区域に入った時に呼ぶ）。

const CRYSTAL := "res://src/bosses/izel/salt_crystal.gdshader"
const CRACK := "res://src/bosses/izel/salt_crack.gdshader"
const FLOOR := "res://src/bosses/izel/salt_floor.gdshader"
const SIDES := 5
## 株の結晶。x = 傾く向き 度、y = 傾き 度、z = 長さ（株の高さに対する割合）、w = 太さ m
const CLUMP: Array[Vector4] = [
	Vector4(0, 4, 1.0, 0.15), Vector4(70, 17, 0.72, 0.11), Vector4(165, 23, 0.55, 0.10),
	Vector4(245, 14, 0.80, 0.10), Vector4(315, 30, 0.42, 0.09),
]
const CRACK_STEP := 0.32  ## ひびが折れる間隔 m
const CRACK_BEND := 0.09
const CRACK_WIDTH := 0.055  ## 片側 m
const LIFT := 0.025  ## 床から浮かせる m

static var _spike: ArrayMesh
static var _shard: ArrayMesh
static var _trail: ArrayMesh
static var _trail_look: StandardMaterial3D


static func make_material(shader: String) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load(shader)
	return material


## 床から突き出る株。高さ 1。横の大きさは m。
static func get_spike() -> ArrayMesh:
	if _spike == null:
		var tool := _begin()
		for row: Vector4 in CLUMP:
			var way := Vector3.UP.rotated(Vector3.RIGHT, deg_to_rad(row.y)).rotated(Vector3.UP, deg_to_rad(row.x))
			var foot := Vector3(way.x, 0.0, way.z) * 0.28 + Vector3.DOWN * 0.08
			_add_crystal(tool, foot, way, row.z * 1.06, row.w, row.x)
		_spike = tool.commit()
	return _spike


## 飛ぶ結晶。先は -Z、長さ 0.62 m。
static func get_shard() -> ArrayMesh:
	if _shard == null:
		var tool := _begin()
		_add_crystal(tool, Vector3.FORWARD * -0.06, Vector3.FORWARD, 0.38, 0.075, 0.0)
		_add_crystal(tool, Vector3.FORWARD * 0.02, Vector3.BACK, 0.26, 0.075, 36.0)
		_add_crystal(tool, Vector3(0.03, 0.03, 0.02), Vector3(0.35, 0.3, -1.0).normalized(), 0.2, 0.035, 10.0)
		_shard = tool.commit()
	return _shard


## 塩片の後ろに引く、細い白い筋。長さ 1（+Z）。
static func make_trail() -> MeshInstance3D:
	if _trail == null:
		var tool := _begin()
		for side: Vector3 in [Vector3.RIGHT, Vector3.UP]:
			for corner: Array in [[side * 0.075, 0.6], [side * -0.075, 0.6], [Vector3.BACK, 0.0]]:
				tool.set_color(Color(1.0, 1.0, 1.0, corner[1]))
				tool.add_vertex(corner[0])
		_trail = tool.commit()
		_trail_look = StandardMaterial3D.new()
		_trail_look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_trail_look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_trail_look.cull_mode = BaseMaterial3D.CULL_DISABLED
		_trail_look.vertex_color_use_as_albedo = true
		_trail_look.albedo_color = Color(0.72, 0.82, 0.85)
	var shown := MeshInstance3D.new()
	shown.mesh = _trail
	shown.material_override = _trail_look
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## 列ごとの、床を走るひび。ways は向き、reaches は届く m、half は列の片側の幅 m。
static func make_crack(ways: Array[Vector3], reaches: PackedFloat32Array, half: float) -> MeshInstance3D:
	var tool := _begin()
	for row: int in ways.size():
		var way := ways[row]
		var side := way.cross(Vector3.UP)
		_add_strip(tool, Vector3.ZERO, way * reaches[row], side * half, 0.0, reaches[row], 1.0)
		var last := Vector3.ZERO
		var gone := 0.0
		var flip := 1.0
		while gone < reaches[row]:
			var next := minf(gone + CRACK_STEP * randf_range(0.7, 1.3), reaches[row])
			var at := way * next + side * randf_range(-CRACK_BEND, CRACK_BEND)
			_add_strip(tool, last, at, side * CRACK_WIDTH, gone, next, 0.0)
			# 枝は列の幅の中に収める。枝の先までが、当たる幅。
			var out := at + (way * randf_range(0.10, 0.28) + side * flip * randf_range(half * 0.55, half * 0.9))
			_add_strip(tool, at, out, side * CRACK_WIDTH * 0.6, next, next + 0.2, 0.0)
			flip = -flip
			last = at
			gone = next
	var shown := MeshInstance3D.new()
	shown.mesh = tool.commit()
	shown.material_override = make_material(CRACK)
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


# --- 中身 ---

static func _begin() -> SurfaceTool:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	return tool


## 肩から先が尖った角柱 1 本。面ごとに平らな向きを持つ。
static func _add_crystal(tool: SurfaceTool, foot: Vector3, way: Vector3, length: float, thick: float, turn: float) -> void:
	var side := way.cross(Vector3.RIGHT if absf(way.x) < 0.9 else Vector3.UP).normalized()
	var other := way.cross(side)
	var rings: Array[Vector2] = [Vector2(0.0, 0.85), Vector2(0.66, 1.0), Vector2(1.0, 0.0)]  # 高さと太さの割合
	for index: int in SIDES:
		var corners: Array[Vector3] = []
		for corner: int in 2:
			var angle := TAU * (index + corner) / SIDES + deg_to_rad(turn)
			# 角ごとに太さを変え、肩の高さもずらす
			var uneven := 1.0 + 0.22 * sin(float((index + corner) % SIDES) * 2.4 + turn)
			for ring: Vector2 in rings:
				var high := ring.x + (0.10 * sin(float((index + corner) % SIDES) * 3.1 + turn) if ring.x > 0.0 and ring.x < 1.0 else 0.0)
				corners.append(foot + way * length * high + (side * cos(angle) + other * sin(angle)) * thick * uneven * ring.y)
		var tone := 0.5 + 0.5 * sin(index * 2.1 + turn * 0.7)
		_add_face(tool, [corners[0], corners[3], corners[1]], [0.0, 0.0, 0.66], tone, foot)
		_add_face(tool, [corners[3], corners[4], corners[1]], [0.0, 0.66, 0.66], tone, foot)
		_add_face(tool, [corners[1], corners[4], corners[2]], [0.66, 0.66, 1.0], tone + 0.15, foot)


## 外を向く面にそろえて足す。
static func _add_face(tool: SurfaceTool, points: Array[Vector3], highs: Array[float], tone: float, foot: Vector3) -> void:
	var normal := (points[2] - points[0]).cross(points[1] - points[0]).normalized()
	var middle := (points[0] + points[1] + points[2]) / 3.0
	var axis := (points[2] - foot).normalized()
	var out := middle - foot
	out -= axis * out.dot(axis)
	var order := [0, 1, 2]
	if normal.dot(out) < 0.0:
		normal = -normal
		order = [0, 2, 1]
	for index: int in order:
		tool.set_color(Color(highs[index], clampf(tone, 0.0, 1.0), 0.0))
		tool.set_normal(normal)
		tool.add_vertex(points[index])


static func _add_strip(tool: SurfaceTool, from: Vector3, to: Vector3, half: Vector3, near: float, far: float, kind: float) -> void:
	var lift := Vector3.UP * (LIFT if kind < 0.5 else LIFT * 0.6)
	var corners: Array[Array] = [[from - half, near, -1.0], [from + half, near, 1.0], [to - half, far, -1.0], [to + half, far, 1.0]]
	for index: int in [0, 1, 2, 2, 1, 3]:
		tool.set_uv(Vector2(corners[index][1], corners[index][2]))
		tool.set_uv2(Vector2(kind, 0.0))
		tool.add_vertex(corners[index][0] + lift)
