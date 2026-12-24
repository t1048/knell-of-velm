extends RefCounted
## 部屋の表の、部品に重ねて置く物（棺のふたと中身・開いた本・天井への継ぎ）と、rings（円い壁）・inlays（床の輪）。level_plan.gd が使う。
## 書き方は src/world/levels/README.md の 2 章と 2.3。値と位置は assets/world/parts.json（lids・lid_states・fills・open_collision）。

const Plan := preload("res://tools/world/level_plan.gd")
const KEYS: Array[String] = ["lid", "lid_kind", "fill", "add"]  ## 部品の {…} に書けるキー
const RING_KEYS: Array[String] = ["salt", "wet", "light", "wide", "span", "only", "skip"]
const Town := preload("res://tools/world/level_town.gd")
const INLAY_LIFT := 0.012  ## 床の輪を、床の面から浮かせる高さ m
const INLAYS: Dictionary[String, int] = {"brass": 8, "iron": 7}  ## 床の輪の材質（kit.gdshader の層）


## 部品と同じ所に重ねるメッシュ。lid = closed・shifted・open、lid_kind = ふたの形 0・1（書かなければ身と同じ）、
## fill = 中身（salt・wrap・left）、add = [同じ部品のメッシュの名前, …]。
static func put_over(plan: Plan, room: Plan.Room, part: String, chosen: String, home: Transform3D, data: Color, options: Dictionary) -> void:
	var row: Dictionary = plan.parts[part]
	var meshes: Array = row["meshes"]
	if options.has("lid") or options.has("fill"):
		if not row.has("lid_states"):
			plan.errors.append("部屋 %s: %s にふたと中身は無い" % [room.id, part])
			return
	if options.has("lid"):
		var states: Dictionary = row["lid_states"]
		var kind := int(options.get("lid_kind", meshes.filter(func(n: String) -> bool: return not n.ends_with("_marks")).find(chosen)))
		if not states.has(options["lid"]) or kind < 0 or kind >= (row["lids"] as Array).size():
			plan.errors.append("部屋 %s: %s のふた %s（形 %d）が無い" % [room.id, part, options["lid"], kind])
			return
		var state: Dictionary = states[options["lid"]]
		var turn: Array = state["turn"]
		var at: Array = state["at"]
		var place := home * Transform3D(Basis.from_euler(Vector3(turn[0], turn[1], turn[2]) * PI / 180.0), Vector3(at[0], at[1], at[2]))
		_add(plan, room, part, row["lids"][kind], place, data)
	if options.has("fill"):
		var fills: Dictionary = row["fills"]
		if not fills.has(options["fill"]) or options["fill"] != "salt" and chosen.ends_with("_b"):
			plan.errors.append("部屋 %s: %s に中身 %s は入れられない" % [room.id, chosen, options["fill"]])
			return
		_add(plan, room, part, fills[options["fill"]], home, data)
	for extra: String in options.get("add", []):
		if not meshes.has(extra):
			plan.errors.append("部屋 %s: %s にメッシュ %s が無い" % [room.id, part, extra])
			return
		_add(plan, room, part, extra, home, data)


## 立てかけたふたの当たりの行。開いた棺でなければ空。
static func get_lid_rows(row: Dictionary, options: Dictionary) -> Array:
	return [row["open_collision"]] if options.get("lid", "") == "open" and row.has("open_collision") else []


## 円い壁。[部品, 中心 x, 床からの高さ, 中心 z, 壁の面までの半径 m, 始まり 度, 終わり 度, 枚数, {…}]。
## 角度は北が 0 で、上から見て右回り（東 90・南 180）。壁の表が中心を向く。枚数が足りずにすき間が空くなら止める。
## {…}: wide = 横に伸ばす割合（継ぎ目から光が漏れるとき、1.05 ほど）、span = 部品の幅 m（口のある壁では必ず書く。書かなければ当たりの幅）、only・skip = 置く・置かない番号（0 から）。窓を混ぜるとき。
static func put_ring(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	if row.size() < 8 or not plan.parts.has(row[0]) or int(row[7]) < 1:
		plan.errors.append("部屋 %s: rings は [部品, x, 高さ, z, 半径, 始まり, 終わり, 枚数, {…}]: %s" % [room.id, row])
		return
	var o: Dictionary = row[8] if row.size() > 8 else {}
	for key: String in o:
		if not RING_KEYS.has(key):
			plan.errors.append("部屋 %s: rings の知らないキー %s" % [room.id, key])
			return
	var size: Array = plan.parts[row[0]]["collision"][0]["size"]
	var step := (float(row[6]) - float(row[5])) / int(row[7])
	var need := 2.0 * float(row[4]) * tan(deg_to_rad(step) / 2.0)
	if need > float(o.get("span", size[0])) * float(o.get("wide", 1.0)) + 0.02:
		plan.errors.append("部屋 %s: rings の %s は 1 枚 %.2f m を受け持ち、すき間が空く（枚数を増やす）" % [room.id, row[0], need])
		return
	for index: int in int(row[7]):
		if o.has("only") and not (o["only"] as Array).has(float(index)) or (o.get("skip", []) as Array).has(float(index)):
			continue
		var angle := float(row[5]) + step * (index + 0.5)
		var way := Vector3(sin(deg_to_rad(angle)), 0, -cos(deg_to_rad(angle)))
		var at := Vector3(row[1], y + float(row[2]), row[3]) + way * (float(row[4]) + float(size[2]) / 2.0)
		plan.put_solid(room, row[0], at, -angle, look.merged(o, true).merged({"free": true}, true))
		if o.has("span"):  # 口のある壁は、向こうが見えるので遮らない
			continue
		room.walls.append({"size": Vector3(size[0], size[1], size[2]),
			"at": Transform3D(Basis(Vector3.UP, deg_to_rad(-angle)), at + Vector3.UP * float(size[1]) / 2.0)})


## 床に埋めた金属の輪。[材質 brass・iron, 中心 x, 床からの高さ, 中心 z, 半径 m, 幅 m]。見た目だけ。
static func put_inlay(plan: Plan, room: Plan.Room, y: float, row: Array) -> void:
	if row.size() < 6 or not INLAYS.has(row[0]):
		plan.errors.append("部屋 %s: inlays は [brass か iron, x, 高さ, z, 半径, 幅]: %s" % [room.id, row])
		return
	var center := Vector3(row[1], y + float(row[2]) + INLAY_LIFT, row[3])
	var count := maxi(24, int(float(row[4]) * 8.0))
	var half := float(row[5]) / 2.0
	for index: int in count:
		var from := Vector3.FORWARD.rotated(Vector3.UP, TAU * index / count)
		var to := Vector3.FORWARD.rotated(Vector3.UP, TAU * (index + 1) / count)
		var corners: Array[Vector3] = [center + from * (float(row[4]) - half), center + from * (float(row[4]) + half),
			center + to * (float(row[4]) + half), center + to * (float(row[4]) - half)]
		Town.add_face(room, corners, Vector3.UP, INLAYS[row[0]], 1.0)


static func _add(plan: Plan, room: Plan.Room, part: String, mesh: String, at: Transform3D, data: Color) -> void:
	plan.add_place(room, part, mesh, at, data)
	if (plan.parts[part]["meshes"] as Array).has(mesh + "_marks"):
		plan.add_place(room, part, mesh + "_marks", at, data)
