extends RefCounted
## 部屋の表の lines（列）と scatter（散らし）を、部品 1 個ずつに直す。level_plan.gd が使う。
## 向き・大きさ・形違いは、乱数でなく置く位置から決める。組み直しても同じ形になる。

const Plan := preload("res://tools/world/level_plan.gd")
const LINE_KEYS: Array[String] = ["step", "scale", "y", "ground", "variants", "yaw", "turn", "jitter", "tilt", "salt", "wet", "light", "solid", "tall", "wall"]
const SCATTER_KEYS: Array[String] = ["scale", "y", "ground", "variants", "yaw", "turn", "tilt", "salt", "wet", "light", "solid", "keep", "gap", "mix", "flip"]


## [部品, [[x, z], [x, z], …], {…}]。点をつなぐ線の上に、step m ごとに置く。
## scale・y・tilt は [最小, 最大]、turn = 向きのばらつき ±度、jitter = 線からのずれ m、yaw を書かなければ線に沿う。
## wall = 部品のすき間を抜けられないように、線に沿って立てる見えない当たりの高さ m（床から。カメラは通す）。
static func put_line(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	var o: Dictionary = row[2] if row.size() > 2 else {}
	if not _check(plan, row, o, LINE_KEYS):
		return
	var points: Array = row[1]
	var step: float = o.get("step", 3.0)
	var rest := 0.0
	for index: int in points.size() - 1:
		var from := Vector2(points[index][0], points[index][1])
		var to := Vector2(points[index + 1][0], points[index + 1][1])
		var way := (to - from).normalized()
		if o.has("wall"):
			var middle := (from + to) / 2.0
			room.solids.append({"shape": plan.get_box(Vector3(from.distance_to(to) + 0.4, float(o["wall"]) + 1.0, 0.4)), "layer": 2, "surface": "stone",
				"at": Transform3D(Basis(Vector3.UP, -way.angle()), Vector3(middle.x, y + (float(o["wall"]) - 1.0) / 2.0, middle.y))})
		var at := rest
		while at < from.distance_to(to):
			var spot := from + way * at
			var seed_at := Vector3(spot.x, 0, spot.y).snappedf(0.25)
			spot += way.orthogonal() * float(o.get("jitter", 0.0)) * (Plan.pick(seed_at, 11.0) * 2.0 - 1.0)
			_put(plan, room, y, row[0], spot, o, float(o.get("yaw", rad_to_deg(-way.angle()))), look)
			at += step
		rest = at - from.distance_to(to)


## [部品, [x0, z0, x1, z1], 個数, {…}]。四角の中に散らす。keep = 空ける四角 [[x0, z0, x1, z1], …]、gap = 隣との間 m。
## mix = [別の部品, 割合]、flip = 裏返す割合。
static func put_scatter(plan: Plan, room: Plan.Room, y: float, row: Array, look: Dictionary) -> void:
	var o: Dictionary = row[3] if row.size() > 3 else {}
	if not _check(plan, row, o, SCATTER_KEYS):
		return
	var area: Array = row[1]
	var gap: float = o.get("gap", 2.0)
	var placed: Array[Vector2] = []
	for attempt: int in int(row[2]) * 12:
		if placed.size() >= int(row[2]):
			break
		var spot := Vector2(lerpf(area[0], area[2], Plan.pick(Vector3(attempt, area[0], area[1]), 21.0)),
				lerpf(area[1], area[3], Plan.pick(Vector3(attempt, area[2], area[3]), 22.0))).snappedf(0.25)
		if placed.any(func(other: Vector2) -> bool: return other.distance_to(spot) < gap):
			continue
		if (o.get("keep", []) as Array).any(func(k: Array) -> bool:
				return spot.x > k[0] and spot.x < k[2] and spot.y > k[1] and spot.y < k[3]):
			continue
		placed.append(spot)
		var part: String = row[0]
		var at := Vector3(spot.x, 0, spot.y)
		if o.has("mix") and Plan.pick(at, 7.0) < float(o["mix"][1]):
			part = o["mix"][0]
		var flipped := 180.0 if Plan.pick(at, 9.0) < float(o.get("flip", 0.0)) else 0.0
		_put(plan, room, y, part, spot, o, float(o.get("yaw", 0.0)) + flipped, look)
	if placed.size() < int(row[2]):
		plan.errors.append("部屋 %s: %s を %d 個置けない（%d 個まで）" % [room.id, row[0], row[2], placed.size()])


static func _put(plan: Plan, room: Plan.Room, y: float, part: String, spot: Vector2, o: Dictionary, yaw: float, look: Dictionary) -> void:
	var at := Vector3(spot.x, 0, spot.y).snappedf(0.25)
	var base := plan.get_ground(at.x, at.z) if o.get("ground", false) else y
	var options := look.duplicate()
	for key: String in ["salt", "wet", "light", "solid", "tall"]:
		if o.has(key):
			options[key] = o[key]
	options["scale"] = _range(o.get("scale", 1.0), Plan.pick(at, 6.0))
	options["tilt"] = _range(o.get("tilt", 0.0), Plan.pick(at, 8.0))
	if o.has("variants"):
		options["variant"] = int(o["variants"][int(Plan.pick(at, 1.0) * (o["variants"] as Array).size())])
	var turn: float = float(o.get("turn", 0.0)) * (Plan.pick(at, 2.0) * 2.0 - 1.0)
	at.y = base + _range(o.get("y", 0.0), Plan.pick(at, 10.0))
	plan.put_solid(room, part, at, yaw + turn, options)


static func _range(value: Variant, share: float) -> float:
	return lerpf(value[0], value[1], share) if value is Array else float(value)


static func _check(plan: Plan, row: Array, o: Dictionary, keys: Array[String]) -> bool:
	if not plan.parts.has(row[0]):
		plan.errors.append("知らない部品 %s" % row[0])
		return false
	for key: String in o:
		if not keys.has(key):
			plan.errors.append("%s の知らないキー %s" % [row[0], key])
			return false
	return true
