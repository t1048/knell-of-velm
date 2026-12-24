extends RefCounted
## 部屋の表の houses（家並み）・roofs（瓦屋根）・slabs（二階の床と水路の底）・canals（水路の縁）と、街の水面。
## level_plan.gd と build_level.gd が使う。書き方は src/world/levels/README.md の 2.2。

const Plan := preload("res://tools/world/level_plan.gd")
const RISE := 1.0718  ## roof_4 の上の端の高さ
const TILE := 4.0
const EAVES := 6.0  ## house_8 の原点から軒まで
const PLAIN: Array[int] = [0, 1]  ## 続く屋根に使う roof_4 の形違い
const EDGE := 2  ## 落ちる縁の形違い（塩で白い）
const HOUSE_KEYS: Array[String] = ["roof", "solid", "salt", "wet", "light"]
const ROOF_KEYS: Array[String] = ["rows", "edge", "edge_back", "left", "right", "cap", "ends", "skirt", "solid", "salt", "wet", "light"]
const SLAB_KEYS: Array[String] = ["under", "surface", "floor", "thick", "salt", "wet"]
const ENDS: Dictionary[String, int] = {"ashlar": 0, "plaster": 4, "plank": 6}  ## 妻の壁の材質（kit.gdshader の層）
const FAR := 420.0
const DEEP := 4.0  ## 街の外の水の深さ m
const CANAL_DEPTH := 0.3  ## 水路・長屋・水門の前の水の深さ m
const EDGE_DEPTH := 0.035  ## 縁に焼く深さ。寄せ波の泡が出る
const LEDGE := 0.5  ## canal_4 の下の段の幅 m。ここまで水が隠れる
const LAP := 0.6  ## 縁から、元の深さになるまで m


# --- 家と屋根 ---

## [形違い 0〜3, x, 床からの高さ, z, 通りの向き, {…}]。屋根も載せる。原点は、通りの床の端から 0.75 m 奥。
## roof: "full"（ふつう）・"front"（通りの側だけ）・"none"。屋根に当たりは無い。
static func put_house(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	var o: Dictionary = row[5] if row.size() > 5 else {}
	if not _check(plan, room, "houses", o, HOUSE_KEYS):
		return
	var kind := int(row[0])
	var at := Vector3(row[1], y + float(row[2]), row[3])
	var yaw: float = row[4]
	var options := _pick_options(look, o)
	plan.put_solid(room, "house_8", at, yaw, options.merged({"variant": kind, "solid": o.get("solid", true)}))
	var roof: String = o.get("roof", "full")
	if roof == "none":
		return
	var turn := Basis(Vector3.UP, deg_to_rad(yaw))
	var tile := func(part: String, variant: int, x: float, up: float, z: float, more: float) -> void:
		plan.put(room, part, at + turn * Vector3(x, EAVES + up, z), yaw + more, options.merged({"variant": variant}))
	var back := roof == "full"
	if kind < 2:  # 軒が通りを向く
		for x: float in [-2.0, 2.0]:
			var here := int(Plan.pick(at + Vector3(x, 0, 0), 1.0) * 2.0)
			tile.call("roof_4", here, x, 0.0, -0.5, 0.0)
			tile.call("roof_ridge_4", 0, x, RISE, -2.5, 0.0)
			if back:
				tile.call("roof_4", 1 - here, x, 0.0, -4.5, 180.0)
	else:  # 妻が通りを向く
		for depth: int in 2 if back else 1:
			for side: float in [-1.0, 1.0]:
				tile.call("roof_4", (depth + kind + int(side > 0.0)) % 2, 2.0 * side, 0.0, -0.5 - TILE * depth, 90.0 * side)
			tile.call("roof_ridge_4", 1 if depth == 0 else 0, 0.0, RISE, -0.5 - TILE * depth, -90.0)


## 歩ける瓦屋根。[[x0, z0, x1, z1], 軒の床からの高さ, 向き, {…}]。向き 0 は南が軒で、北へ上がる。大きさは 4 m の倍数。
## rows: "slope"（同じ向きに上がり続ける）・"wave"（上がる・下がるの繰り返し）・"gable"（真ん中が棟）。
## edge・edge_back = 手前・奥の軒を、落ちる縁の白い瓦にする。left・right = 軒から見上げて左・右の縁に、下る棟を付ける。
## ends = 妻の壁の材質（ashlar・plaster・plank）、skirt = 妻の壁を軒からどこまで下ろすか m。cap = いちばん上に棟を置く。
static func put_roof(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	var o: Dictionary = row[3] if row.size() > 3 else {}
	if not _check(plan, room, "roofs", o, ROOF_KEYS):
		return
	var area: Array = row[0]
	var yaw: float = row[2]
	var turn := Basis(Vector3.UP, deg_to_rad(yaw))
	var size := Vector2(area[2] - area[0], area[3] - area[1])
	if is_equal_approx(absf(wrapf(yaw, -180.0, 180.0)), 90.0):
		size = Vector2(size.y, size.x)
	var columns := roundi(size.x / TILE)
	var rows := roundi(size.y / TILE)
	if columns < 1 or rows < 1 or not is_equal_approx(columns * TILE, size.x) or not is_equal_approx(rows * TILE, size.y):
		plan.errors.append("部屋 %s: roofs の大きさ %s が 4 m の倍数でない" % [room.id, area])
		return
	var base := Vector3((area[0] + area[2]) / 2.0, y + float(row[1]), (area[1] + area[3]) / 2.0)
	var kind: String = o.get("rows", "slope")
	var options := _pick_options(look, o).merged({"solid": o.get("solid", true)})
	for index: int in rows:
		var down := kind == "wave" and index % 2 == 1 or kind == "gable" and index >= rows / 2
		var low := 0.0  # この列の、低いほうの端の高さ
		match kind:
			"slope": low = RISE * index
			"gable": low = RISE * (rows - 1 - index if down else index)
		var z := size.y / 2.0 - TILE * (index + 0.5)
		var facing := yaw + (180.0 if down else 0.0)
		var edge: bool = index == 0 and o.get("edge", false) or index == rows - 1 and o.get("edge_back", false)
		var next_down := kind == "wave" and not down or kind == "gable" and index == rows / 2 - 1
		for column: int in columns:
			var x := -size.x / 2.0 + TILE * (column + 0.5)
			var at := base + turn * Vector3(x, low, z)
			plan.put_solid(room, "roof_4", at, facing, options.merged({"variant": EDGE if edge else PLAIN[int(Plan.pick(at, 1.0) * 2.0)]}))
			if next_down and (index < rows - 1 or o.get("cap", true)) or index == rows - 1 and kind == "slope" and o.get("cap", false):
				plan.put_solid(room, "roof_ridge_4", at + turn * Vector3(0, RISE, -2.0), yaw, options.merged({"variant": 0}))
		for side: float in [-1.0, 1.0]:
			if o.get("left" if side < 0.0 else "right", false):
				plan.put_solid(room, "roof_ridge_4", base + turn * Vector3(size.x / 2.0 * side, low, z), facing, options.merged({"variant": 2}))
			if o.has("ends"):
				var front := low if not down else low + RISE
				var back := low + RISE if not down else low
				var foot := -float(o.get("skirt", 0.0)) - 0.35
				var wall := size.x / 2.0 * side - 0.12 * side
				var corners: Array[Vector3] = []
				for q: Vector2 in [Vector2(z + 2.0, foot), Vector2(z - 2.0, foot), Vector2(z - 2.0, back - 0.12), Vector2(z + 2.0, front - 0.12)]:
					corners.append(base + turn * Vector3(wall, q.y, q.x))
				add_face(room, corners, turn * Vector3(side, 0, 0), ENDS[o["ends"]])


# --- 床と水路 ---

## 部屋の中の、別の高さの床。[x0, z0, x1, z1, 床からの高さ, {…}]。2 m の格子。
## under（ふつう true）= 縁と下の面を作る（下を歩ける床）。surface・floor は部屋と同じ。
static func put_slab(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	var o: Dictionary = row[5] if row.size() > 5 else {}
	if not _check(plan, room, "slabs", o, SLAB_KEYS):
		return
	var cells: Array[Vector2i] = []
	for value: Variant in row.slice(0, 4):
		if absf(fmod(float(value), 2.0)) > 0.001:
			plan.errors.append("部屋 %s: slabs %s が 2 m の格子に無い" % [room.id, row])
			return
	for j: int in range(roundi(row[1] / 2.0), roundi(row[3] / 2.0)):
		for i: int in range(roundi(row[0] / 2.0), roundi(row[2] / 2.0)):
			cells.append(Vector2i(i, j))
	var top := y + float(row[4])
	plan.lay_cells(room, cells, top, o.get("surface", "stone"), _pick_options(look, o), o.get("floor", "stone"))
	if not o.get("under", true):
		return
	var low := top - float(o.get("thick", Plan.FLOOR_THICK))
	var a := Vector3(row[0], low, row[1])
	var b := Vector3(row[2], top - 0.04, row[3])
	add_face(room, [Vector3(a.x, low, b.z), Vector3(b.x, low, b.z), Vector3(b.x, low, a.z), Vector3(a.x, low, a.z)], Vector3.DOWN, 0, 0.55)
	add_face(room, [Vector3(a.x, low, b.z), Vector3(b.x, low, b.z), Vector3(b.x, b.y, b.z), Vector3(a.x, b.y, b.z)], Vector3.BACK, 0)
	add_face(room, [Vector3(b.x, low, a.z), Vector3(a.x, low, a.z), Vector3(a.x, b.y, a.z), Vector3(b.x, b.y, a.z)], Vector3.FORWARD, 0)
	add_face(room, [Vector3(b.x, low, b.z), Vector3(b.x, low, a.z), Vector3(b.x, b.y, a.z), Vector3(b.x, b.y, b.z)], Vector3.RIGHT, 0)
	add_face(room, [Vector3(a.x, low, a.z), Vector3(a.x, low, b.z), Vector3(a.x, b.y, b.z), Vector3(a.x, b.y, a.z)], Vector3.LEFT, 0)


## 水路の縁と段。[[x0, z0], [x1, z1], 水の向き, 岸の床からの高さ]。長さは 2 m の倍数。向き 0 は南が水。
static func put_canal(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	var from := Vector2(row[0][0], row[0][1])
	var to := Vector2(row[1][0], row[1][1])
	var way := (to - from).normalized()
	var left := from.distance_to(to)
	var up: float = row[3] if row.size() > 3 else 0.0
	room.ledges.append(Rect2(from, Vector2.ZERO).expand(to))
	var at := 0.0
	while left - at > 0.5:
		var length := minf(TILE, left - at)
		var spot := from + way * (at + length / 2.0)
		plan.put_solid(room, "canal_4", Vector3(spot.x, y + up, spot.y), row[2],
				look.merged({"wide": length / TILE, "variant": 1 if Plan.pick(Vector3(spot.x, 0, spot.y), 5.0) < 0.3 else 0}))
		at += length


# --- 作った面 ---

## kit の材質で貼る四角 1 枚。角は、表から見て左回り。
static func add_face(room: Plan.Room, corners: Array[Vector3], normal: Vector3, layer: int, shade: float = 0.85) -> void:
	room.faces.append({"corners": corners, "normal": normal, "layer": layer, "shade": shade})


## 部屋の作った面を 1 つのメッシュにする。頂点の値は kit.gdshader の決まり。
static func make_faces(room: Plan.Room, kit: Material) -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for face: Dictionary in room.faces:
		var normal: Vector3 = face["normal"]
		var corners: Array[Vector3] = face["corners"]
		var side := 2 if absf(normal.y) > 0.6 else (1 if absf(normal.x) > absf(normal.z) else 3)
		var tangent := Vector3.RIGHT if side != 1 else Vector3.BACK
		var flip := (corners[1] - corners[0]).cross(corners[2] - corners[0]).dot(normal) < 0.0
		var middle := (corners[0] + corners[2]) / 2.0
		for index: int in ([0, 1, 2, 0, 2, 3] if flip else [0, 2, 1, 0, 3, 2]):
			tool.set_normal(normal)
			tool.set_tangent(Plane(tangent, 1.0))
			tool.set_color(Color(face["shade"], 0.4, 0.15, 0.0))
			tool.set_uv(Vector2(middle.x + middle.z, middle.y))
			tool.set_uv2(Vector2(face["layer"], side))
			tool.add_vertex(corners[index])
	tool.set_material(kit)
	var node := MeshInstance3D.new()
	node.name = "Faces"
	node.mesh = tool.commit()
	return node


# --- 水面 ---

## 深い水の四角。頂点の UV2.x に水の深さ m を焼く（water.gdshaderinc）。
static func make_water(name: String, rects: Array[Rect2], y: float, material: Material) -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for r: Rect2 in rects:
		_put_water(tool, r, y, [DEEP, DEEP, DEEP, DEEP])
	return _end_water(tool, name, material)


## 部屋の water の四角。2 m のます目ごとに、岸か壁に沿った所だけを浅く焼く（縁に泡の筋が寄せる）。隣の水とは切れ目なく続く。
static func make_canal(plan: Plan, room: Plan.Room, y: float, material: Material) -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for r: Rect2 in room.water:
		for i: int in range(int(r.position.x) / 2, int(r.end.x) / 2):
			for j: int in range(int(r.position.y) / 2, int(r.end.y) / 2):
				_put_canal_cell(tool, plan, Vector2(i * 2, j * 2), y)
	return _end_water(tool, "Water", material)


static func _put_canal_cell(tool: SurfaceTool, plan: Plan, corner: Vector2, y: float) -> void:
	var dry: Array[Vector2] = []  ## 乾いた隣の向き
	for x: int in [-1, 0, 1]:
		for z: int in [-1, 0, 1]:
			if not _is_wet(plan, corner + Vector2.ONE + Vector2(x, z) * 2.0):
				dry.append(Vector2(x, z))
	# 角の隣は、両側が水のとき（岸の出っ張った角）だけ効く
	dry = dry.filter(func(side: Vector2) -> bool:
		return side.x * side.y == 0.0 or not (dry.has(Vector2(side.x, 0.0)) or dry.has(Vector2(0.0, side.y))))
	var ledge_of: Dictionary[Vector2, float] = {}
	var cuts: Array[PackedFloat32Array] = [[0.0, 2.0], [0.0, 2.0]]
	for side: Vector2 in dry:
		ledge_of[side] = LEDGE if _has_ledge(plan, corner + Vector2.ONE + side) else 0.0
		for axis: int in 2:
			if side[axis] != 0.0:
				for gap: float in [ledge_of[side], ledge_of[side] + LAP]:
					var cut := gap if side[axis] < 0.0 else 2.0 - gap
					if not cuts[axis].has(cut):
						cuts[axis].append(cut)
	cuts[0].sort()
	cuts[1].sort()
	var depth := func(at: Vector2) -> float:
		var least := 1.0
		for side: Vector2 in dry:
			var gap := Vector2(at.x if side.x < 0.0 else 2.0 - at.x, at.y if side.y < 0.0 else 2.0 - at.y)
			var from_edge := maxf(gap.x if side.x != 0.0 else 0.0, gap.y if side.y != 0.0 else 0.0)
			least = minf(least, clampf((from_edge - ledge_of[side]) / LAP, 0.0, 1.0))
		return lerpf(EDGE_DEPTH, CANAL_DEPTH, least)
	for i: int in cuts[0].size() - 1:
		for j: int in cuts[1].size() - 1:
			var low := Vector2(cuts[0][i], cuts[1][j])
			var high := Vector2(cuts[0][i + 1], cuts[1][j + 1])
			_put_water(tool, Rect2(corner + low, high - low), y,
					[depth.call(low), depth.call(Vector2(high.x, low.y)), depth.call(high), depth.call(Vector2(low.x, high.y))])


static func _is_wet(plan: Plan, at: Vector2) -> bool:
	return plan.rooms.any(func(room: Plan.Room) -> bool:
		return room.water.any(func(r: Rect2) -> bool: return r.has_point(at)))


## その縁に、水の上へ出た段（canal_4 の下の段）があるか。
static func _has_ledge(plan: Plan, at: Vector2) -> bool:
	return plan.rooms.any(func(room: Plan.Room) -> bool:
		return room.ledges.any(func(r: Rect2) -> bool: return r.grow(0.1).has_point(at)))


## 四角 1 枚。depths は、北西・北東・南東・南西の角の水の深さ。
static func _put_water(tool: SurfaceTool, r: Rect2, y: float, depths: Array[float]) -> void:
	var corners: Array[Vector2] = [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
	for index: int in [0, 1, 2, 0, 2, 3]:
		tool.set_normal(Vector3.UP)
		tool.set_uv2(Vector2(depths[index], 0.0))
		tool.add_vertex(Vector3(corners[index].x, y, corners[index].y))


static func _end_water(tool: SurfaceTool, name: String, material: Material) -> MeshInstance3D:
	tool.index()
	tool.set_material(material)
	var node := MeshInstance3D.new()
	node.name = name
	node.mesh = tool.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## 街の外と、建物の間の深い水。地面に建つ部屋（床が水面より下から 1 m 上まで）と、keep の四角の中には張らない。
static func make_sea(plan: Plan) -> MeshInstance3D:
	var row := plan.sea_row
	var area: Array = row["rect"]
	var y: float = row["y"]
	var dry: Array[Rect2] = []
	for k: Array in row.get("keep", []):
		dry.append(Rect2(k[0], k[1], k[2] - k[0], k[3] - k[1]))
	for room: Plan.Room in plan.rooms:
		if room.box.position.y + 1.0 < y + 1.3:  # 箱は床の 1 m 下から始まる
			dry.append(Rect2(room.box.position.x, room.box.position.z, room.box.size.x, room.box.size.z))
	var cells: Array[Vector2i] = []
	for j: int in range(int(area[1]) / 2, int(area[3]) / 2):
		for i: int in range(int(area[0]) / 2, int(area[2]) / 2):
			var at := Vector2(i * 2 + 1, j * 2 + 1)
			if not dry.any(func(r: Rect2) -> bool: return r.has_point(at)):
				cells.append(Vector2i(i, j))
	var rects: Array[Rect2] = [Rect2(-FAR, -FAR, FAR * 2, area[1] + FAR), Rect2(-FAR, area[3], FAR * 2, FAR - area[3]),
		Rect2(-FAR, area[1], area[0] + FAR, area[3] - area[1]), Rect2(area[2], area[1], FAR - area[2], area[3] - area[1])]
	for rect: Rect2i in plan.merge_cells(cells):
		rects.append(Rect2(rect.position * 2, rect.size * 2))
	return make_water("Sea", rects, y, load(row["material"]) as Material)


static func _pick_options(look: Dictionary, o: Dictionary) -> Dictionary:
	var options := look.duplicate()
	for key: String in ["salt", "wet", "light"]:
		if o.has(key):
			options[key] = o[key]
	return options


static func _check(plan: Plan, room: Plan.Room, what: String, o: Dictionary, keys: Array[String]) -> bool:
	for key: String in o:
		if not keys.has(key):
			plan.errors.append("部屋 %s: %s の知らないキー %s" % [room.id, what, key])
			return false
	return true
