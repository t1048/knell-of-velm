extends RefCounted
## 屋外の地面のメッシュ・歩く所の当たり・浅い水と海を作る。build_level.gd が、部屋の表に ground があるときだけ使う。
## 高さと材質の式は区域のスクリプト（ground.script）が持つ:
##   get_height(x, z, inside: Vector2) … inside はその面の真ん中。同じ点でも、壁の内と外で違う高さにできる
##   get_layer(inside: Vector2, normal) … kit.gdshader の面の番号（2 = 岩、3 = 砂）
## 表: "ground": {"script": …, "x": [..], "z": [..], "fine": [[x0, z0, x1, z1], …], "solid": [[部屋, 材質, x0, z0, x1, z1], …],
##      "sea": 海面の y, "sea_material": …, "shallow": [[x0, z0, x1, z1], …], "shallow_material": …}
## 水の頂点の UV2.x に、そこの水の深さ m を焼き込む（water.gdshaderinc）。岸の近く（Shore）は細かいます目で、shallow_material で透ける。
## ふつうは 2 m、fine の中は 1 m のます目。端の数はすべて偶数。

const COARSE := 2
const TILE := 24  ## この大きさごとに 1 つのメッシュ。見えない所を描かないため
const FAR := 420.0
const DEEP := 1.0  ## これより深い所と、地面の外は、不透明な海（Sea）だけにする m
const RUN_UP := 0.24  ## 海面よりこれだけ高い砂まで、寄せる波の膜を敷く m
const SKIN := 0.015  ## 波の膜を砂から浮かせる m
const SMOOTH_LAYER := 3  ## 砂はなめらか、岩は 1 面ずつ陰影を付ける

var _script: GDScript
var _row: Dictionary
var _faces: Dictionary[Vector2i, Array] = {}  ## タイル → [角 3 つ, 面の真ん中]
var triangles: int = 0


func _init(script: GDScript, row: Dictionary) -> void:
	_script = script
	_row = row


func build(kit: Material) -> Node3D:
	var root := Node3D.new()
	root.name = "Ground"
	for z: int in range(int(_row["z"][0]), int(_row["z"][1]), COARSE):
		for x: int in range(int(_row["x"][0]), int(_row["x"][1]), COARSE):
			var size := 1 if _is_fine(x, z) else COARSE
			for i: int in range(0, COARSE, size):
				for j: int in range(0, COARSE, size):
					_add_cell(x + i, z + j, size)
	for tile: Vector2i in _faces:
		for layer: int in [2, 3]:
			var mesh := _make_mesh(_faces[tile].filter(func(face: Array) -> bool: return _get_layer(face) == layer), layer, kit)
			if mesh != null:
				mesh.name = "Tile_%d_%d_%d" % [tile.x, tile.y, layer]
				root.add_child(mesh)
	if _row.has("sea"):
		root.add_child(_make_sea())
		var shore := _make_shore()
		if shore != null:
			root.add_child(shore)
	return root


## 部屋 room の歩く地面。{"shape", "at", "layer", "surface"} の並び（LevelPlan.Room.solids と同じ形）。
func get_solids(room: StringName) -> Array[Dictionary]:
	var solids: Array[Dictionary] = []
	for area: Array in _row.get("solid", []):
		if StringName(area[0] as String) != room:
			continue
		var points := PackedVector3Array()
		for tile: Vector2i in _faces:
			for face: Array in _faces[tile]:
				var c: Vector2 = face[3]
				if c.x > area[2] and c.x < area[4] and c.y > area[3] and c.y < area[5]:
					points.append_array([face[0], face[1], face[2]])
		var shape := ConcavePolygonShape3D.new()
		shape.set_faces(points)
		solids.append({"shape": shape, "at": Transform3D.IDENTITY, "layer": 1, "surface": area[1]})
	return solids


func _is_fine(x: int, z: int) -> bool:
	return (_row.get("fine", []) as Array).any(func(r: Array) -> bool: return x >= r[0] and x < r[2] and z >= r[1] and z < r[3])


func _add_cell(x: int, z: int, size: int) -> void:
	var middle := Vector2(x + size / 2.0, z + size / 2.0)
	var a := _get_corner(x, z, middle, size)
	var b := _get_corner(x + size, z, middle, size)
	var c := _get_corner(x, z + size, middle, size)
	var d := _get_corner(x + size, z + size, middle, size)
	var tile := Vector2i(floori(float(x) / TILE), floori(float(z) / TILE))
	if not _faces.has(tile):
		_faces[tile] = []
	# 折れ目を、段の小さいほうの対角に入れる
	if absf(a.y - d.y) < absf(b.y - c.y):
		_faces[tile].append_array([[a, b, d, middle], [a, d, c, middle]])
	else:
		_faces[tile].append_array([[a, b, c, middle], [b, d, c, middle]])


## 荒います目との境では、間の点を両端の平均にして、すき間を作らない。
func _get_corner(x: int, z: int, middle: Vector2, size: int) -> Vector3:
	if size < COARSE:
		var odd_x := posmod(x, COARSE) != 0
		var odd_z := posmod(z, COARSE) != 0
		if odd_x and not odd_z and not (_is_fine(x - 1, z) and _is_fine(x - 1, z - COARSE)):
			return Vector3(x, (_get_height(x - 1, z, middle) + _get_height(x + 1, z, middle)) / 2.0, z)
		if odd_z and not odd_x and not (_is_fine(x, z - 1) and _is_fine(x - COARSE, z - 1)):
			return Vector3(x, (_get_height(x, z - 1, middle) + _get_height(x, z + 1, middle)) / 2.0, z)
	return Vector3(x, _get_height(x, z, middle), z)


func _get_height(x: float, z: float, middle: Vector2) -> float:
	return _script.call(&"get_height", x, z, middle)


func _get_layer(face: Array) -> int:
	return _script.call(&"get_layer", face[3], _get_normal(face))


static func _get_normal(face: Array) -> Vector3:
	return ((face[2] as Vector3) - (face[0] as Vector3)).cross((face[1] as Vector3) - (face[0] as Vector3)).normalized()


func _make_mesh(faces: Array, layer: int, kit: Material) -> MeshInstance3D:
	if faces.is_empty():
		return null
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for face: Array in faces:
		var normal := _get_normal(face)
		var side := 2 if normal.y > 0.62 else (1 if absf(normal.x) > absf(normal.z) else 3)
		for index: int in 3:
			var at: Vector3 = face[index]
			tool.set_color(Color(1.0, 0.75, 0.10, 0.0) if layer == SMOOTH_LAYER else Color(0.92, 0.5, 0.30, 0.0))
			tool.set_uv(Vector2.ZERO)
			tool.set_uv2(Vector2(layer, side))
			tool.set_normal(_get_smooth_normal(at, face[3]) if layer == SMOOTH_LAYER else normal)
			tool.set_tangent(Plane(1, 0, 0, 1))
			tool.add_vertex(at)
		triangles += 1
	tool.index()
	tool.set_material(kit)
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	return node


func _get_smooth_normal(at: Vector3, middle: Vector2) -> Vector3:
	var e := 0.5
	return Vector3(_get_height(at.x - e, at.z, middle) - _get_height(at.x + e, at.z, middle), 2.0 * e,
			_get_height(at.x, at.z - e, middle) - _get_height(at.x, at.z + e, middle)).normalized()


## 沖の海: 岸の近くを除いた、地面が海面より下がる所と、地面の外。境の通路や地下の区域の中に水面を出さないため。
func _make_sea() -> MeshInstance3D:
	var y: float = _row["sea"]
	var x0: float = _row["x"][0]
	var x1: float = _row["x"][1]
	var z0: float = _row["z"][0]
	var z1: float = _row["z"][1]
	var rects: Array[Rect2] = [Rect2(-FAR, -FAR, FAR * 2, z0 + FAR), Rect2(-FAR, z1, FAR * 2, FAR - z1),
		Rect2(-FAR, z0, x0 + FAR, z1 - z0), Rect2(x1, z0, FAR - x1, z1 - z0)]
	for z: int in range(int(z0), int(z1), COARSE):
		var from := INF
		for x: int in range(int(x0), int(x1) + 1, COARSE):
			var wet := x < int(x1) and _is_wet(x, z, y) and not _is_shore(x, z, y)
			if wet and from == INF:
				from = x
			elif not wet and from < INF:
				rects.append(Rect2(from, z, x - from, COARSE))
				from = INF
	var tool := _begin_water(_row["sea_material"])
	for r: Rect2 in rects:
		for corner: Vector2 in [r.position, Vector2(r.end.x, r.position.y), r.end, r.position, r.end, Vector2(r.position.x, r.end.y)]:
			_add_water(tool, Vector3(corner.x, y, corner.y), DEEP * 2.0)
	return _end_water(tool, "Sea")


## 波打ちぎわと浅瀬。深さの違いが見えるように、地面と同じます目で張る。砂の上へは、寄せる波の膜として少し乗り上げる。
func _make_shore() -> MeshInstance3D:
	var y: float = _row["sea"]
	var tool := _begin_water(_row["shallow_material"])
	var count := 0
	for z: int in range(int(_row["z"][0]), int(_row["z"][1]), COARSE):
		for x: int in range(int(_row["x"][0]), int(_row["x"][1]), COARSE):
			if not _is_shore(x, z, y):
				continue
			var size := 1 if _is_fine(x, z) else COARSE
			for i: int in range(0, COARSE, size):
				for j: int in range(0, COARSE, size):
					count += _add_shore_cell(tool, x + i, z + j, size, y)
	return _end_water(tool, "Shore") if count > 0 else null


func _add_shore_cell(tool: SurfaceTool, x: int, z: int, size: int, y: float) -> int:
	var middle := Vector2(x + size / 2.0, z + size / 2.0)
	var corners: Array[Vector3] = [_get_corner(x, z, middle, size), _get_corner(x + size, z, middle, size),
		_get_corner(x, z + size, middle, size), _get_corner(x + size, z + size, middle, size)]
	if corners.all(func(at: Vector3) -> bool: return at.y > y + RUN_UP):
		return 0
	# 折れ目は地面と同じ向き（_add_cell）
	var order := [0, 1, 3, 0, 3, 2] if absf(corners[0].y - corners[3].y) < absf(corners[1].y - corners[2].y) else [0, 1, 2, 1, 3, 2]
	for index: int in order:
		var at := corners[index]
		_add_water(tool, Vector3(at.x, maxf(y, at.y + SKIN), at.z), y - at.y)
	return 1


## 岸の近くか: 浅瀬（shallow）の中か、角のどれかが DEEP より浅い水。
func _is_shore(x: int, z: int, y: float) -> bool:
	var middle := Vector2(x + 1, z + 1)
	if (_row.get("shallow", []) as Array).any(func(r: Array) -> bool:
			return middle.x > r[0] and middle.x < r[2] and middle.y > r[1] and middle.y < r[3]):
		return true
	var low := INF
	var high := -INF
	for corner: Vector2i in [Vector2i(x, z), Vector2i(x + 2, z), Vector2i(x, z + 2), Vector2i(x + 2, z + 2)]:
		var height := _get_height(corner.x, corner.y, middle)
		low = minf(low, height)
		high = maxf(high, height)
	return low < y + RUN_UP and high > y - DEEP and (low < y + 0.05 or _get_land_layer(middle) == SMOOTH_LAYER)


func _get_land_layer(middle: Vector2) -> int:
	return _script.call(&"get_layer", middle, Vector3.UP)


func _is_wet(x: int, z: int, y: float) -> bool:
	var middle := Vector2(x + 1, z + 1)
	for corner: Vector2i in [Vector2i(x, z), Vector2i(x + 2, z), Vector2i(x, z + 2), Vector2i(x + 2, z + 2)]:
		if _get_height(corner.x, corner.y, middle) < y + 0.05:
			return true
	return false


func _begin_water(material: String) -> SurfaceTool:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_material(load(material) as Material)
	return tool


func _add_water(tool: SurfaceTool, at: Vector3, depth: float) -> void:
	tool.set_normal(Vector3.UP)
	tool.set_uv2(Vector2(depth, 0.0))
	tool.add_vertex(at)


func _end_water(tool: SurfaceTool, name: String) -> MeshInstance3D:
	tool.index()
	var node := MeshInstance3D.new()
	node.name = name
	node.mesh = tool.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node
