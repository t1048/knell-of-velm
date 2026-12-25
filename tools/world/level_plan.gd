extends RefCounted
## 部屋の表（<区域>_rooms.json）を、部品 1 個ずつの置き方と、当たりの箱に直す。build_level.gd が使う。
## 表の書き方は src/world/levels/README.md。座標は区域のワールド座標（x は東、z は南）。

const PARTS_FILE := "res://assets/world/parts.json"
const COURSE := 3.0  ## 壁の 1 段の高さ
const FLOOR_THICK := 0.3
const Strew := preload("res://tools/world/level_strew.gd")
const Town := preload("res://tools/world/level_town.gd")
const Extra := preload("res://tools/world/level_extra.gd")
const OPENINGS: Dictionary[String, Vector2] = {"arch_2": Vector2(4, 3), "arch_4": Vector2(6, 6)}  ## 口のある壁の幅と高さ
## 辺の名前: [壁の表が部屋の内を向く角度]
const SIDES: Dictionary[String, float] = {"n": 0.0, "s": 180.0, "w": 90.0, "e": -90.0}
const ROOM_KEYS: Array[String] = ["cells", "x", "z", "y", "height", "floor", "holes", "surface", "ceiling", "ceiling_at", "ceiling_light", "walls",
	"openings", "parts", "lines", "scatter", "blocks", "sees", "nav", "side", "salt", "wet", "squash",
	"houses", "roofs", "slabs", "canals", "water", "rings", "ceiling_holes", "closed", "inlays", "blind"]
const OPTION_KEYS: Array[String] = ["variant", "tall", "wide", "scale", "salt", "wet", "light", "repeat", "tilt", "solid", "ground"]
const SEGMENT_KEYS: Array[String] = ["height", "up", "down"]
const FLOORS: Dictionary[String, Array] = {"stone": ["floor_4", "floor_2"], "pier": ["pier_4", "pier_4"]}  ## 床の 4 m と 2 m の部品


class Room:
	var id: StringName
	var box: AABB
	var sees: PackedStringArray = []
	var blind: PackedStringArray = []  ## 箱は接しているが、壁や床に隔てられて見えない部屋
	var side: StringName
	var cells: float = 0.0  ## 部品の束を分けるます目の大きさ m。0 なら、部屋で 1 つ
	var nav: bool = true
	var places: Dictionary[String, PackedFloat32Array] = {}  ## メッシュの名前 → PartBatch.places
	var part_of: Dictionary[String, String] = {}  ## メッシュの名前 → 部品の ID
	var solids: Array[Dictionary] = []  ## {"shape": Shape3D, "at": Transform3D, "layer": int, "surface": String}
	var walls: Array[Dictionary] = []  ## 遮る箱 {"size": Vector3, "at": Transform3D}
	var vault: float = INF  ## 丸天井の付け根の高さ。丸天井でなければ INF
	var bare: PackedStringArray = []  ## 壁の無い辺と、gap の口のある辺
	var soffits: Array[AABB] = []  ## 口の上の壁の下の面。高さ 0 の箱
	var faces: Array[Dictionary] = []  ## 作った面（二階の床の縁と下、妻の壁）。LevelTown.add_face
	var water: Array[Rect2] = []  ## 水面
	var ledges: Array[Rect2] = []  ## 水路の縁の段の線（canals）。幅 0 の四角
	var roof: AABB  ## 天井の上に置く、影だけの板。天井が無ければ大きさ 0


var errors: PackedStringArray = []
var rooms: Array[Room] = []
var parts: Dictionary = {}
var kit: String = ""
var draw: Vector2 = Vector2(110, 45)  ## 描く限度 m。x = 建物、y = 小物
var count: int = 0
var cuts: Array[AABB] = []  ## ナビを切る所（扉と壊れる壁）
var ground: GDScript  ## 地面の高さの式（表の ground.script）。無ければ null
var ground_row: Dictionary = {}
var sea_row: Dictionary = {}  ## 街の水面（表の sea）。無ければ空

var _where: String = ""
var _covered: Array[AABB] = []  ## 天井のある部屋の箱
var _shapes: Dictionary[String, Shape3D] = {}


func read(path: String) -> bool:
	parts = JSON.parse_string(FileAccess.get_file_as_string(PARTS_FILE))
	var table: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not table is Dictionary or not (table as Dictionary).has("rooms"):
		errors.append("%s が読めない" % path)
		return false
	kit = table.get("kit", "")
	if table.has("draw"):
		draw = Vector2(table["draw"][0], table["draw"][1])
	for row: Array in table.get("cuts", []):
		cuts.append(AABB(Vector3(row[0], row[1], row[2]), Vector3(row[3] - row[0], row[4] - row[1], row[5] - row[2])))
	if table.has("ground"):
		ground_row = table["ground"]
		ground = load(ground_row["script"]) as GDScript
	sea_row = table.get("sea", {})
	for id: String in table["rooms"]:
		var row: Dictionary = table["rooms"][id]
		if row.get("ceiling", "none") != "none" and row.has("x") and row.has("z"):
			_covered.append(AABB(Vector3(row["x"][0], row.get("y", 0.0), row["z"][0]),
					Vector3(row["x"][1] - row["x"][0], row.get("height", 6.0), row["z"][1] - row["z"][0])).grow(0.5))
	for id: String in table["rooms"]:
		_where = id
		_read_room(id, table["rooms"][id])
	_link_neighbours(PackedStringArray(table.get("open", []) as Array), PackedStringArray(table.get("facades", []) as Array))
	_check_vaults()
	return errors.is_empty()


func _read_room(id: String, row: Dictionary) -> void:
	for key: String in row:
		if not ROOM_KEYS.has(key):
			_fail("知らないキー " + key)
	if not row.has("x") or not row.has("z"):
		_fail("x と z が要る")
		return
	var room := Room.new()
	room.id = StringName(id)
	var y: float = row.get("y", 0.0)
	var height: float = row.get("height", 6.0)
	var x := Vector2(row["x"][0], row["x"][1])
	var z := Vector2(row["z"][0], row["z"][1])
	for value: float in [x.x, x.y, z.x, z.y]:
		if not _is_step(value, 2.0):
			_fail("部屋の端 %s が 2 m の格子に無い" % value)
	if x.y <= x.x or z.y <= z.x:
		_fail("x・z は [小さいほう, 大きいほう]")
		return
	room.box = AABB(Vector3(x.x, y - 1.0, z.x), Vector3(x.y - x.x, height + 1.0, z.y - z.x))
	room.sees = PackedStringArray(row.get("sees", []) as Array)
	room.blind = PackedStringArray(row.get("blind", []) as Array)
	room.side = StringName(str(row.get("side", "")))
	room.nav = row.get("nav", true)
	room.cells = row.get("cells", 0.0)
	rooms.append(room)
	var look := {"salt": row.get("salt", null), "wet": row.get("wet", null)}
	var surface: String = row.get("surface", "stone")
	if row.get("floor", "stone") != "none":
		_lay_floor(room, y, row.get("holes", []), surface, look, row.get("floor", "stone"))
	_lay_ceiling(room, y, height, row, look)
	_build_walls(room, y, height, row, look)
	for side: String in row.get("closed", []):  # 上が塞がっていて、丸天井の先に空が見えない辺
		if room.bare.has(side):
			room.bare.remove_at(room.bare.find(side))
	_squash(room, y, row.get("squash", 1.0))
	for slab: Array in row.get("slabs", []):
		Town.put_slab(self, room, y, slab, look)
	for edge: Array in row.get("canals", []):
		Town.put_canal(self, room, y, edge, look)
	for house: Array in row.get("houses", []):
		Town.put_house(self, room, y, house, look)
	for roof: Array in row.get("roofs", []):
		Town.put_roof(self, room, y, roof, look)
	for r: Array in row.get("water", []):
		room.water.append(Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1]))
	for ring: Array in row.get("rings", []):
		Extra.put_ring(self, room, y, ring, look)
	for inlay: Array in row.get("inlays", []):
		Extra.put_inlay(self, room, y, inlay)
	for part: Array in row.get("parts", []):
		_put_row(room, y, part, look)
	for line: Array in row.get("lines", []):
		Strew.put_line(self, room, y, line, look)
	for patch: Array in row.get("scatter", []):
		Strew.put_scatter(self, room, y, patch, look)
	for block: Array in row.get("blocks", []):
		_put_block(room, y, block)


## 壁と天井だけを縦に縮める。上を別の床（水道橋など）が通る所で、壁の頭がその床に出ないように。
func _squash(room: Room, y: float, share: float) -> void:
	if share == 1.0:
		return
	var flat := Transform3D(Basis.from_scale(Vector3(1, share, 1)), Vector3(0, y * (1.0 - share), 0))
	for mesh_name: String in room.places:
		var list := room.places[mesh_name]
		for start: int in range(0, list.size(), PartBatch.STRIDE):
			if mesh_name.begins_with("floor") and list[start + 7] <= y:
				continue  # 床。平らな天井にも同じ部品を使うので、高さで見分ける
			for column: int in 3:
				list[start + 4 + column] *= share
			list[start + 7] = y + (list[start + 7] - y) * share
		room.places[mesh_name] = list
	for solid: Dictionary in room.solids + room.walls:
		var at: Transform3D = solid["at"]
		if at.origin.y <= y:
			continue
		at.origin = flat * at.origin
		solid["at"] = at
		if solid.has("size"):
			solid["size"] *= Vector3(1, share, 1)
		elif solid["shape"] is BoxShape3D:
			solid["shape"] = get_box((solid["shape"] as BoxShape3D).size * Vector3(1, share, 1))
	room.roof = flat * room.roof
	for index: int in room.soffits.size():
		room.soffits[index].position = flat * room.soffits[index].position


# --- 床と天井 ---

func _lay_floor(room: Room, y: float, holes: Array, surface: String, look: Dictionary, kind: String) -> void:
	if not FLOORS.has(kind):
		_fail("floor は stone・pier・none: " + kind)
		return
	lay_cells(room, _get_cells(room, holes), y, surface, look, kind)


## 2 m のます目の並びに床を敷く。当たりは、大きい四角にまとめる。
func lay_cells(room: Room, cells: Array[Vector2i], y: float, surface: String, look: Dictionary, kind: String) -> void:
	for rect: Rect2i in merge_cells(cells):
		_add_box(room, Vector3(rect.size.x * 2.0, FLOOR_THICK, rect.size.y * 2.0),
				Vector3(rect.get_center().x, 0, rect.get_center().y), y - FLOOR_THICK / 2.0, 1, surface, rect)
	var left := cells.duplicate()
	for cell: Vector2i in cells:
		if not left.has(cell):
			continue
		var block: Array[Vector2i] = [cell, cell + Vector2i(1, 0), cell + Vector2i(0, 1), cell + Vector2i(1, 1)]
		if block.all(func(other: Vector2i) -> bool: return left.has(other)):
			for other: Vector2i in block:
				left.erase(other)
			put(room, FLOORS[kind][0], Vector3(cell.x * 2 + 2, y, cell.y * 2 + 2), 0.0, look)
		elif kind == "pier" and left.has(cell + Vector2i(0, 1)):  # 板の床の、はみ出した幅 2 m の列
			left.erase(cell)
			left.erase(cell + Vector2i(0, 1))
			put(room, "pier_4", Vector3(cell.x * 2 + 1, y, cell.y * 2 + 2), 0.0, look.merged({"wide": 0.5}))
		elif kind == "pier" and left.has(cell + Vector2i(1, 0)):
			left.erase(cell)
			left.erase(cell + Vector2i(1, 0))
			put(room, "pier_4", Vector3(cell.x * 2 + 2, y, cell.y * 2 + 1), 90.0, look.merged({"wide": 0.5}))
		else:
			left.erase(cell)
			put(room, FLOORS[kind][1], Vector3(cell.x * 2 + 1, y, cell.y * 2 + 1), 0.0,
					look.merged({"scale": 0.5} if kind == "pier" else {}))


## 天井: 書かなければ空。"vault_4" は丸天井（4 m の倍数の部屋だけ）、"flat" は平らな石。
func _lay_ceiling(room: Room, y: float, height: float, row: Dictionary, look: Dictionary) -> void:
	var kind: String = row.get("ceiling", "none")
	if kind == "none":
		return
	var start := room.box.position
	var size := room.box.size
	# 天井の部品は裏の面が無く、月の光が抜ける。壁の上に、影だけを落とす板をかぶせる。
	room.roof = AABB(Vector3(start.x - 0.25, y + height - 0.12, start.z - 0.25), Vector3(size.x + 0.5, 0.1, size.z + 0.5))
	if kind == "vault_4":
		var at: float = y + float(row.get("ceiling_at", height - 1.0))
		if not _is_step(size.x, 4.0) or not _is_step(size.z, 4.0):
			_fail("vault_4 の天井は、幅も奥行も 4 m の倍数の部屋だけ。ほかは flat")
			return
		room.vault = at
		var gaps: Array = row.get("ceiling_holes", [])  # 鎖や軸が上へ抜ける所。[[x0, z0, x1, z1], …]。上は部屋の表で塞ぐ
		for i: int in int(size.x / 4.0):
			for j: int in int(size.z / 4.0):
				var center := Vector3(start.x + i * 4 + 2, at, start.z + j * 4 + 2)
				if gaps.any(func(h: Array) -> bool: return center.x > h[0] and center.x < h[2] and center.z > h[1] and center.z < h[3]):
					continue
				put(room, "vault_4", center, 90.0 * floorf(pick(center, 2.0) * 4.0), look)
		_add_box(room, Vector3(size.x, 0.3, size.z), Vector3(start.x + size.x / 2, 0, start.z + size.z / 2), at + 0.85, 1, "stone")
	elif kind == "flat":
		var at: float = y + float(row.get("ceiling_at", height))
		var above := look.merged({"tilt": 180.0, "light": row.get("ceiling_light")})
		for cell: Vector2i in _get_cells(room, []):
			if posmod(cell.x - int(start.x / 2), 2) == 0 and posmod(cell.y - int(start.z / 2), 2) == 0 \
					and cell.x * 2 + 4 <= start.x + size.x and cell.y * 2 + 4 <= start.z + size.z:
				put(room, "floor_4", Vector3(cell.x * 2 + 2, at, cell.y * 2 + 2), 0.0, above)
			elif cell.x * 2 + 4 > start.x + size.x and posmod(cell.x - int(start.x / 2), 2) == 0 \
					or cell.y * 2 + 4 > start.z + size.z and posmod(cell.y - int(start.z / 2), 2) == 0:
				put(room, "floor_2", Vector3(cell.x * 2 + 1, at, cell.y * 2 + 1), 0.0, above)
		_add_box(room, Vector3(size.x, 0.3, size.z), Vector3(start.x + size.x / 2, 0, start.z + size.z / 2), at + 0.15, 1, "stone")
	else:
		_fail("ceiling は vault_4・flat・none: " + kind)


func _get_cells(room: Room, holes: Array) -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	var from := Vector2i(roundi(room.box.position.x / 2), roundi(room.box.position.z / 2))
	var to := Vector2i(roundi(room.box.end.x / 2), roundi(room.box.end.z / 2))
	for j: int in range(from.y, to.y):
		for i: int in range(from.x, to.x):
			var at := Vector2(i * 2 + 1, j * 2 + 1)
			if not holes.any(func(h: Array) -> bool: return at.x > h[0] and at.x < h[2] and at.y > h[1] and at.y < h[3]):
				cells.append(Vector2i(i, j))
	return cells


## 床のます目を、できるだけ大きい四角にまとめる。
func merge_cells(cells: Array[Vector2i]) -> Array[Rect2i]:
	var left: Dictionary[Vector2i, bool] = {}
	for cell: Vector2i in cells:
		left[cell] = true
	var rects: Array[Rect2i] = []
	for cell: Vector2i in cells:
		if not left.has(cell):
			continue
		var size := Vector2i(1, 1)
		while left.has(cell + Vector2i(size.x, 0)):
			size.x += 1
		while range(size.x).all(func(i: int) -> bool: return left.has(cell + Vector2i(i, size.y))):
			size.y += 1
		for j: int in size.y:
			for i: int in size.x:
				left.erase(cell + Vector2i(i, j))
		rects.append(Rect2i(cell, size))
	return rects


# --- 壁と口 ---

func _build_walls(room: Room, y: float, height: float, row: Dictionary, look: Dictionary) -> void:
	var walls: Dictionary = row.get("walls", {})
	for side: String in walls:
		if not SIDES.has(side):
			_fail("walls の辺は n・s・w・e: " + side)
	for opening: Array in row.get("openings", []):
		if opening.size() < 3 or not SIDES.has(opening[0]):
			_fail("openings は [辺, 中心, 部品, {…}]: %s" % [opening])
			return
	for side: String in SIDES:
		if walls.get(side) is Array:
			_build_segments(room, side, y, height, walls[side], row.get("openings", []), look)
			continue
		var kind: String = walls.get(side, "wall")
		var along_x := side == "n" or side == "s"
		var from := room.box.position.x if along_x else room.box.position.z
		var to := room.box.end.x if along_x else room.box.end.z
		var cuts: Array[Dictionary] = []
		for opening: Array in row.get("openings", []):
			if opening[0] == side:
				cuts.append(_read_opening(opening, from, to, height))
		if kind == "none" or cuts.any(func(cut: Dictionary) -> bool: return cut["part"] == "gap"):
			room.bare.append(side)
		if kind == "none":
			if not cuts.is_empty():
				_fail("壁の無い辺 %s に口がある" % side)
			continue
		_build_side(room, side, kind, from, to, y, height, cuts, look)


## 1 つの辺を、区間ごとに違う壁で作る。[種類, から, まで, {"height": 壁の高さ, "up": 床から壁の下まで, "down": 床の下の石垣の深さ}]
## 種類 "edge" は床の上に何も立てない（down の石垣だけ）。どの区間にも入らない所は空く。
func _build_segments(room: Room, side: String, y: float, height: float, segments: Array, openings: Array, look: Dictionary) -> void:
	var along_x := side == "n" or side == "s"
	var low := room.box.position.x if along_x else room.box.position.z
	var high := room.box.end.x if along_x else room.box.end.z
	var used: Array = []
	room.bare.append(side)
	for segment: Array in segments:
		var options: Dictionary = segment[3] if segment.size() > 3 else {}
		var from: float = segment[1]
		var to: float = segment[2]
		if from < low or to > high or to <= from or not _is_step(from - low, 2.0) or not _is_step(to - low, 2.0):
			_fail("辺 %s の区間 %s が、壁 %s〜%s の 2 m の格子に無い" % [side, segment, low, high])
			return
		for key: String in options:
			if not SEGMENT_KEYS.has(key):
				_fail("辺 %s の区間の知らないキー %s" % [side, key])
		if options.has("down"):
			_fill(room, side, "wall", from, to, y - float(options["down"]), y, look)
		if segment[0] == "edge":
			continue
		var tall: float = options.get("height", height)
		var up: float = options.get("up", 0.0)
		var cuts: Array[Dictionary] = []
		for opening: Array in openings:
			if opening[0] == side and opening[1] > from and opening[1] < to and not used.has(opening) and segment[0] != "parapet":
				used.append(opening)
				cuts.append(_read_opening(opening, from, to, tall))
		_build_side(room, side, segment[0], from, to, y + up, tall, cuts, look)
	for opening: Array in openings:
		if opening[0] == side and not used.has(opening):
			_fail("口 %s のある区間が、辺 %s に無い" % [opening, side])


func _build_side(room: Room, side: String, kind: String, from: float, to: float, y: float, height: float, cuts: Array[Dictionary],
		look: Dictionary) -> void:
	var along_x := side == "n" or side == "s"
	cuts.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["from"] < b["from"])
	var at := from
	for cut: Dictionary in cuts:
		if cut["from"] < at:
			_fail("辺 %s の口が重なる" % side)
			return
		_fill(room, side, kind, at, cut["from"], y, y + height, look)
		_fill(room, side, kind, cut["from"], cut["to"], y, y + cut["up"], look)
		if cut["part"] != "gap":
			put_solid(room, cut["part"], _on_side(room, side, (cut["from"] + cut["to"]) / 2, y + cut["up"]), SIDES[side], look)
		_fill(room, side, kind, cut["from"], cut["to"], y + cut["up"] + cut["height"], y + height, look)
		if cut["part"] == "gap" and y + cut["up"] + cut["height"] < y + height - 0.01:
			var from_at := _on_side(room, side, cut["from"], y + cut["up"] + cut["height"])
			var to_at := _on_side(room, side, cut["to"], y + cut["up"] + cut["height"])
			var out := Vector3(0, 0, 0.3) if along_x else Vector3(0.3, 0, 0)
			room.soffits.append(AABB(from_at - out, to_at - from_at + out * 2.0))
		at = cut["to"]
	_fill(room, side, kind, at, to, y, y + height, look)


func _read_opening(row: Array, from: float, to: float, height: float) -> Dictionary:
	var options: Dictionary = row[3] if row.size() > 3 else {}
	var part: String = row[2]
	var size: Vector2 = OPENINGS.get(part, Vector2(options.get("width", 4.0), options.get("height", height)))
	if part != "gap" and not OPENINGS.has(part):
		_fail("口の部品は arch_2・arch_4・gap: " + part)
	var up: float = options.get("up", 0.0)
	var half := size.x / 2
	if part == "arch_4" and (not _is_step(row[1] - half - from, 2.0) or row[1] - half < from or row[1] + half > to):
		half = 2.0  # 両わきの 1 m は壁より厚いので、壁をその中へ差し込める
	var cut := {"part": part, "from": float(row[1]) - half, "to": float(row[1]) + half, "up": up, "height": size.y}
	if cut["from"] < from or cut["to"] > to:
		_fail("口 %s が壁からはみ出す（%s〜%s、壁は %s〜%s）" % [part, cut["from"], cut["to"], from, to])
	if not _is_step(cut["from"] - from, 2.0):
		_fail("口 %s の中心 %s だと、壁が 2 m の格子に合わない（1 m ずらす）" % [part, row[1]])
	if up + size.y > height + 0.01:
		_fail("口 %s が壁より高い" % part)
	return cut


## 壁の四角 1 つ。見た目は部品を並べ、当たりは箱 1 つ。
func _fill(room: Room, side: String, kind: String, from: float, to: float, low: float, high: float, look: Dictionary) -> void:
	if to - from < 0.01 or high - low < 0.01:
		return
	var yaw := SIDES[side]
	if kind == "parapet":
		var at := from + 1.0
		while at < to:
			put(room, "parapet_2", _on_side(room, side, at, low), yaw + 180.0, look)
			at += 2.0
		_add_wall_box(room, side, from, to, low, low + 1.1, 0.3, 2)
		return
	if kind == "broken":
		var at := from
		var flip := false
		while at + 4.0 <= to:
			put_solid(room, "wall_broken_4", _on_side(room, side, at + 2.0, low), yaw + (180.0 if flip else 0.0), look)
			flip = not flip
			at += 4.0
		if at < to:
			put_solid(room, "wall_2", _on_side(room, side, at + 1.0, low), yaw, look)
		return
	if kind != "wall":
		_fail("walls は wall・broken・parapet・none: " + kind)
		return
	if not _is_step(high - low, COURSE):
		_fail("壁の高さ %s が 3 m の倍数でない" % (high - low))
		return
	var bottom := low
	while bottom < high - 0.01:
		var tall := 6.0 if high - bottom >= 5.99 else 3.0
		var at := from
		while at + 4.0 <= to:
			var place := _on_side(room, side, at + 2.0, bottom)
			# 上の欠けた形は、壁の上に空しか無い所だけ。隣の部屋に天井があっても使わない。
			var crown := place + Vector3.UP * tall
			var open := bottom + tall >= high - 0.01 and not _covered.any(func(box: AABB) -> bool: return box.has_point(crown))
			put(room, "wall_4h" if tall == 6.0 else "wall_4", place, yaw, look.merged({"top": open}))
			at += 4.0
		if at < to:
			for step: int in int(tall / COURSE):
				put(room, "wall_2", _on_side(room, side, at + 1.0, bottom + step * COURSE), yaw, look)
		bottom += tall
	_add_wall_box(room, side, from, to, low, high, 0.6 if high - low >= 5.99 else 0.5, 1)


func _on_side(room: Room, side: String, along: float, y: float) -> Vector3:
	match side:
		"n": return Vector3(along, y, room.box.position.z)
		"s": return Vector3(along, y, room.box.end.z)
		"w": return Vector3(room.box.position.x, y, along)
	return Vector3(room.box.end.x, y, along)


func _add_wall_box(room: Room, side: String, from: float, to: float, low: float, high: float, thick: float, layer: int) -> void:
	var center := _on_side(room, side, (from + to) / 2, (low + high) / 2)
	var at := Transform3D(Basis(Vector3.UP, deg_to_rad(SIDES[side])), center)
	var size := Vector3(to - from, high - low, thick)
	room.solids.append({"shape": get_box(size), "at": at, "layer": layer, "surface": "stone"})
	if layer == 1:
		room.walls.append({"size": size, "at": at})


# --- 部品 1 個 ---

## [部品, x, 床からの高さ, z, 向き 度, {…}]
func _put_row(room: Room, y: float, row: Array, look: Dictionary) -> void:
	if row.size() < 4 or not parts.has(row[0]):
		_fail("部品の行 %s が読めない（[部品, x, 高さ, z, 向き, {…}]）" % [row])
		return
	var options: Dictionary = row[5] if row.size() > 5 else {}
	for key: String in options:
		if not OPTION_KEYS.has(key) and not Extra.KEYS.has(key):
			_fail("%s の知らないキー %s" % [row[0], key])
	var repeat: Array = options.get("repeat", [0, 0, 1])
	for index: int in int(repeat[2]):
		var at := Vector3(row[1] + index * repeat[0], y + row[2], row[3] + index * repeat[1])
		if options.get("ground", false):
			at.y = float(row[2]) + get_ground(at.x, at.z)
		put_solid(room, row[0], at, row[4] if row.size() > 4 else 0.0, look.merged(options, true))


## 見えない当たりの箱。[x0, x1, 床からの高さ 0, 1, z0, z1, レイヤーのビット（1 = world、2 = world_low。書かなければ 2）]
func _put_block(room: Room, y: float, row: Array) -> void:
	if row.size() < 6 or row[1] <= row[0] or row[3] <= row[2] or row[5] <= row[4]:
		_fail("blocks は [x0, x1, y0, y1, z0, z1, レイヤー]: %s" % [row])
		return
	var size := Vector3(row[1] - row[0], row[3] - row[2], row[5] - row[4])
	room.solids.append({"shape": get_box(size), "at": Transform3D(Basis.IDENTITY, Vector3(row[0], y + row[2], row[4]) + size / 2.0),
		"layer": int(row[6]) if row.size() > 6 else 2, "surface": "stone"})


## 地面のメッシュの高さ（ワールド）。
func get_ground(x: float, z: float) -> float:
	if ground == null:
		_fail("地面の高さを使うには、表に ground が要る")
		return 0.0
	return ground.call(&"get_height", x, z, Vector2(x, z))


## 見た目と、parts.json の当たり。
func put_solid(room: Room, part: String, at: Vector3, yaw: float, options: Dictionary = {}) -> void:
	var place := put(room, part, at, yaw, options)
	# solid: true（ふつう）・false（当たりなし）・"far"（カメラと体は止めるが、ナビには入れない。歩けない所の岩）
	var solid_kind: Variant = options.get("solid", true)
	if place.is_empty() or solid_kind is bool and not solid_kind:
		return
	var mesh: String = place["mesh"]
	for row: Dictionary in parts[part]["collision"] + Extra.get_lid_rows(parts[part], options):
		if row.get("optional", false) or (row.get("not_for", []) as Array).has(mesh) \
				or row.has("only_for") and not (row["only_for"] as Array).has(mesh):
			continue
		var where: Transform3D = place["at"]
		var scale := where.basis.get_scale()
		var o: Array = row.get("at", [0, 0, 0])
		var solid := {"at": Transform3D(where.basis.orthonormalized(), where * Vector3(o[0], o[1], o[2])),
			"layer": 0, "surface": parts[part]["surface"], "shape": _read_shape(row, scale), "nav": not solid_kind is String}
		for layer: float in row["layers"]:
			solid["layer"] |= 1 << (int(layer) - 1)
		room.solids.append(solid)


## 部品を 1 つ並べる。形違いを書かなければ位置から決める。戻り値は選んだメッシュと置いた所。
func put(room: Room, part: String, at: Vector3, yaw: float, options: Dictionary = {}) -> Dictionary:
	var kinds: Array[String] = []
	for mesh_name: String in parts[part]["meshes"]:
		if mesh_name.length() == part.length() + 2:  # <部品>_a・_b … だけ
			kinds.append(mesh_name)
	if kinds.is_empty():
		_fail("%s は動く部品か仕掛け。表でなく、区域のシーンに置く" % part)
		return {}
	for value: float in [at.x, at.z] if not options.get("free", false) else []:  # free = 円い壁
		if absf(value * 4.0 - roundf(value * 4.0)) > 0.001:
			_fail("%s の位置 %s が 0.25 m の倍数でない（模様が切れる）" % [part, at])
			return {}
	var variant: int = options.get("variant", -1)
	if variant < 0:
		var closed: Array = parts[part].get("open_top_only", [])
		if options.get("top", false) and pick(at, 6.0) < 0.25 and not closed.is_empty():
			variant = kinds.find(closed[0])
		else:
			var usable := kinds.filter(func(kind: String) -> bool: return not closed.has(kind))
			variant = kinds.find(usable[int(pick(at, 1.0) * usable.size())])
		if part == "floor_2" or part == "parapet_2":
			variant = 0
	if variant >= kinds.size():
		_fail("%s の形違いは 0〜%d" % [part, kinds.size() - 1])
		return {}
	if part == "floor_4":
		yaw = 90.0 * floorf(pick(at, 2.0) * 4.0)
	var chosen := kinds[variant]
	var turn := Basis(Vector3.UP, deg_to_rad(yaw)) * Basis(Vector3.RIGHT, deg_to_rad(options.get("tilt", 0.0)))
	var size: float = options.get("scale", 1.0)
	var place := Transform3D(turn * Basis.from_scale(Vector3(size * float(options.get("wide", 1.0)), size * float(options.get("tall", 1.0)), size)), at)
	var data := Color(_choose(options, "salt", 0.30 + 0.45 * pick(at, 3.0)), _choose(options, "wet", 0.30 + 0.45 * pick(at, 4.0)),
			_choose(options, "light", 0.42 + 0.16 * pick(at, 5.0)), 0.0)
	add_place(room, part, chosen, place, data)
	if (parts[part]["meshes"] as Array).has(chosen + "_marks"):
		add_place(room, part, chosen + "_marks", place, data)
	Extra.put_over(self, room, part, chosen, place, data, options)
	count += 1
	return {"mesh": chosen, "at": place}


func add_place(room: Room, part: String, mesh: String, at: Transform3D, data: Color) -> void:
	if not room.places.has(mesh):
		room.places[mesh] = PackedFloat32Array()
		room.part_of[mesh] = part
	var b := at.basis
	var o := at.origin
	room.places[mesh].append_array(PackedFloat32Array([
		b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z, data.r, data.g, data.b, data.a]))


## tools/preview/kit_preview.gd と同じ決め方。0〜1。
static func pick(at: Vector3, salt: float) -> float:
	var s: float = sin(at.x * 12.9898 + at.y * 37.719 + at.z * 78.233 + salt * 43.17) * 43758.5453
	return s - floorf(s)


func _choose(options: Dictionary, key: String, otherwise: float) -> float:
	var value: Variant = options.get(key, null)
	return otherwise if value == null else float(value)


# --- 当たりの形 ---

func _add_box(room: Room, size: Vector3, center: Vector3, y: float, layer: int, surface: String, rect: Rect2i = Rect2i()) -> void:
	var at := Vector3(center.x, y, center.z)
	if rect.has_area():  # ます目 → m
		at = Vector3(rect.position.x * 2.0 + rect.size.x, y, rect.position.y * 2.0 + rect.size.y)
	room.solids.append({"shape": get_box(size), "at": Transform3D(Basis.IDENTITY, at), "layer": layer, "surface": surface})
	room.walls.append({"size": size, "at": Transform3D(Basis.IDENTITY, at)})


## 同じ大きさなら同じ形を使い回す。
func get_box(size: Vector3) -> BoxShape3D:
	var key := "box %s" % size.snappedf(0.001)
	if not _shapes.has(key):
		var box := BoxShape3D.new()
		box.size = size
		_shapes[key] = box
	return _shapes[key] as BoxShape3D


func _read_shape(row: Dictionary, scale: Vector3) -> Shape3D:
	if row["shape"] == "box":
		var s: Array = row["size"]
		return get_box(Vector3(s[0], s[1], s[2]) * scale)
	var key := "%s %s" % [row, scale.snappedf(0.001)]
	if _shapes.has(key):
		return _shapes[key]
	if row["shape"] == "cylinder":
		var cylinder := CylinderShape3D.new()
		cylinder.radius = float(row["radius"]) * scale.x
		cylinder.height = float(row["height"]) * scale.y
		_shapes[key] = cylinder
	else:
		var hull := ConvexPolygonShape3D.new()
		var points := PackedVector3Array()
		for p: Array in row["points"]:
			points.append(Vector3(p[0], p[1], p[2]) * scale)
		hull.points = points
		_shapes[key] = hull
	return _shapes[key]


# --- 部屋どうし ---

## 隣り合う部屋はいつも一緒に見せる（境の壁は片方の部屋だけが持つため）。sees は、書いた側からも書かれた側からも効く。
## open の部屋（屋外の広い所）は、全部が互いに見える。facades の部屋（屋内）は、open の部屋から外側が見える。逆は見えない。
func _link_neighbours(open: PackedStringArray, facades: PackedStringArray) -> void:
	var ids := PackedStringArray()
	for room: Room in rooms:
		ids.append(room.id)
	var links: Dictionary[StringName, Dictionary] = {}
	for room: Room in rooms:
		links[room.id] = {String(room.id): true}
	for id: String in open:
		if not ids.has(id):
			_where = "open"
			_fail("部屋 %s が無い" % id)
			return
		for other_id: String in open:
			links[StringName(id)][other_id] = true
		for facade: String in facades:
			links[StringName(id)][facade] = true
	for room: Room in rooms:
		for other: Room in rooms:
			if other != room and room.box.grow(0.5).intersects(other.box):
				links[room.id][String(other.id)] = true
		for other_id: String in room.sees:
			if not ids.has(other_id):
				_where = room.id
				_fail("sees の部屋 %s が無い" % other_id)
				continue
			links[room.id][other_id] = true
			links[StringName(other_id)][String(room.id)] = true
	for room: Room in rooms:
		for other_id: String in room.blind:  # 書いた側からだけ消える
			if not links[room.id].erase(other_id):
				_where = room.id
				_fail("blind の部屋 %s は、もともと見えない" % other_id)
		room.sees = PackedStringArray(links[room.id].keys())


## 丸天井の縁は部屋の天辺より低い。壁の無い辺の先が、同じ高さの丸天井でないと、上に空が見える。
func _check_vaults() -> void:
	for room: Room in rooms:
		if room.vault == INF:
			continue
		for other: Room in rooms:
			var side := _get_touching_side(room, other)
			var back := _get_touching_side(other, room)
			if side == "" or not room.bare.has(side) or not other.bare.has(back):
				continue
			if not is_equal_approx(other.vault, room.vault):
				_where = room.id
				_fail("vault_4 の壁の無い辺 %s の先（%s）が、同じ高さの vault_4 でない。間に口のある壁を置くか、両方 flat にする" % [side, other.id])


## other が room のどの辺に接しているか。接していなければ ""。
func _get_touching_side(room: Room, other: Room) -> String:
	if room == other:
		return ""
	var a := Rect2(room.box.position.x, room.box.position.z, room.box.size.x, room.box.size.z)
	var b := Rect2(other.box.position.x, other.box.position.z, other.box.size.x, other.box.size.z)
	if minf(a.end.x, b.end.x) - maxf(a.position.x, b.position.x) > 0.1:
		if is_equal_approx(a.position.y, b.end.y):
			return "n"
		if is_equal_approx(a.end.y, b.position.y):
			return "s"
	if minf(a.end.y, b.end.y) - maxf(a.position.y, b.position.y) > 0.1:
		if is_equal_approx(a.position.x, b.end.x):
			return "w"
		if is_equal_approx(a.end.x, b.position.x):
			return "e"
	return ""


## value が step の倍数か。小数の丸めは許す。
func _is_step(value: float, step: float) -> bool:
	return absf(value - roundf(value / step) * step) < 0.001


func _fail(message: String) -> void:
	errors.append("部屋 %s: %s" % [_where, message])
