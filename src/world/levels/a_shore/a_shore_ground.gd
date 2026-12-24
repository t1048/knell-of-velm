extends RefCounted
## 区域 A の地面の高さ。tools/world/build_level.gd が地面のメッシュを作るときに使う。ゲームからは参照しない。
## 歩く所（WALK）は部屋ごとの式、石の床の部屋（FLOORS）はその床の少し下、屋根のある所（ROOFS）は屋根の上、
## ほかは PLATES（台地と丘）のいちばん高い値。寸法の根拠は a_shore_rooms.json と world.md 3 章。

const BED := -2.4  ## 海の底
const UNDER := 0.35  ## 石の床の下に隠す深さ m
const ARENA := Vector2(23, 69)
const ARENA_RADIUS := 13.0
const ARENA_Y := -0.6
const SHOAL_Y := -0.22  ## 闘技場のまわりの浅瀬。水面（−0.3）のすぐ上下。岩の輪の外まで続き、下りられる溝を作らない
const SHOAL_RISE := 2.5  ## 闘技場の縁から、浅瀬まで上がる長さ m
const SHOAL_END := 6.0  ## 縁からここまで浅瀬。その先は海の底へ下がる m

## 石か板の床の部屋: [x0, z0, x1, z1, 床の y]。板の床（桟道）の下は海なので低く書く
const FLOORS: Array[Array] = [
	[-20, 12, 16, 44, 3.0], [-8, 0, 8, 12, 3.0], [-16, 44, -10, 48, 3.0], [-16, 48, -10, 54, 0.0], [-16, 54, -10, 56, 0.0],
	[-52, 12, -20, 20, 6.0], [-44, -8, -28, 12, 6.0], [20, -8, 36, 8, 6.0], [28, 8, 34, 28, -1.6],
	[16, 28, 34, 46, 3.0], [20, 46, 24, 48, 3.0], [36, 62, 48, 76, 0.0],
]
## 丘の中の部屋と境の通路: [x0, z0, x1, z1]。面は屋根の上を通る
const ROOFS: Array[Array] = [
	[-60, 64, -52, 72], [-70, 48, -60, 70], [-52, -4, -44, 4], [-4, -18, 4, -4], [8, -14, 22, -4], [8, -4, 16, 12], [48, 50, 62, 70],
]
## 上を橋が通る所: [x0, z0, x1, z1, 地面の y]。橋の床のすぐ下
const COVERS: Array[Array] = [[-4, -4, 20, 0, 8.66]]
## 台地と丘: [x0, z0, x1, z1, 高さ, すその長さ]
const PLATES: Array[Array] = [
	[-56, 57, -4, 86, 0.0, 12.0],      # 浜
	[-54, 8, 17, 45, 2.65, 13.0],      # 拠点と墓地の台地
	[-64, -8, -57, 44, 8.0, 9.0],      # 墓地の西の尾根
	[-72, 46, -52, 72, 6.7, 7.0],      # 目覚めの墓の塚
	[-56, -7, -44, 7, 9.4, 6.0],       # 納骨室の上
	[-52, -12, -26, 12, 5.6, 7.0],     # 礼拝堂の台地
	[-30, -8, -6, 12, 0.9, 6.0],       # 水道橋の下の谷
	[-5, -20, 20, -4, 8.95, 6.0],      # 王の門の上の岩山
	[8, -14, 24, 12, 8.95, 5.0],       # 鎖の塔のふもと
	[16, 6, 26, 24, 8.2, 5.0],         # 桟道の西の崖
	[18, -12, 40, 10, 5.6, 5.0],       # 網小屋の台地
	[8, 46, 38, 56, 0.2, 5.0],         # 船着き場の下の磯
	[36, 58, 62, 78, -0.4, 8.0],       # 弔鐘台の下
	[48, 48, 62, 72, 6.5, 6.0],        # 潮門の岩山
]


static func get_height(x: float, z: float, inside: Vector2) -> float:
	if _is_beach(inside):
		return _get_beach(x, z)
	if _is_in(inside, -52, 20, -20, 36):
		return 3.0 + 0.10 * _wave(x, z) * _fade(x, z, -52, 20, -20, 36)
	if _is_in(inside, 10, 54, 36, 84):
		return _get_arena(x, z)
	if _is_shoal(inside):
		return maxf(_get_arena(x, z), _get_land(x, z))
	for cover: Array in COVERS:
		if _is_in(inside, cover[0], cover[1], cover[2], cover[3]):
			return cover[4]
	if _is_roof(inside):
		return _get_land(x, z)
	for floor_row: Array in FLOORS:
		if x >= floor_row[0] and x <= floor_row[2] and z >= floor_row[1] and z <= floor_row[3]:
			return floor_row[4] - UNDER
	if x >= -52 and x <= -20 and z >= 20 and z <= 36:
		return 3.0
	if _is_beach(Vector2(x, z)):
		return _get_beach(x, z)
	if x >= 10 and x <= 36 and z >= 54 and z <= 84:
		return _get_arena(x, z)
	return _get_land(x, z)


## 2 = 岩、3 = 砂。
static func get_layer(inside: Vector2, normal: Vector3) -> int:
	if _is_beach(inside) or _is_in(inside, -52, 20, -20, 36) or _is_in(inside, 10, 54, 36, 84) or _is_shoal(inside):
		return 3
	return 3 if normal.y > 0.9 and _get_land(inside.x, inside.y) < 0.6 else 2


static func _is_in(at: Vector2, x0: float, z0: float, x1: float, z1: float) -> bool:
	return at.x >= x0 and at.x <= x1 and at.y >= z0 and at.y <= z1


static func _is_beach(at: Vector2) -> bool:
	return _is_in(at, -52, 60, -20, 86) or _is_in(at, -20, 56, -8, 82)


## 闘技場の四角の外で、岩の輪の下になる所。西と南。
static func _is_shoal(at: Vector2) -> bool:
	return _is_in(at, 2, 54, 10, 90) or _is_in(at, 10, 84, 38, 90)


static func _is_roof(inside: Vector2) -> bool:
	return ROOFS.any(func(r: Array) -> bool: return _is_in(inside, r[0], r[1], r[2], r[3]))


## 風と波の低いうねり。±1。
static func _wave(x: float, z: float) -> float:
	return 0.55 * sin(x * 0.42 + z * 0.23) + 0.45 * sin(z * 0.51 - x * 0.19 + 1.7)


## 縁で 0、1.5 m 内側で 1。床との境に段を作らないため。
static func _fade(x: float, z: float, x0: float, z0: float, x1: float, z1: float) -> float:
	return smoothstep(0.0, 1.5, minf(minf(x - x0, x1 - x), minf(z - z0, z1 - z)))


## 浜: 沖へゆるく下がり、崖の下と塚のすそで少し上がる。
static func _get_beach(x: float, z: float) -> float:
	var rough := 0.13 * _wave(x, z) + 0.05 * sin(x * 1.1 - z * 0.8)
	var edge := minf(smoothstep(-52.0, -50.0, x), smoothstep(56.0, 58.5, z))
	return rough * edge - 0.45 * smoothstep(80.0, 86.0, z) + 0.35 * smoothstep(62.5, 60.0, z) * smoothstep(-21.0, -24.0, x)


## 渡し守の浅瀬: 平らな底。縁の外は砂の浅瀬に上がり、岩の輪の下まで続く。東の口だけ、弔鐘台の石段の高さ 0 まで上がる。
static func _get_arena(x: float, z: float) -> float:
	var out := Vector2(x, z).distance_to(ARENA)
	var bed := ARENA_Y + 0.05 * _wave(x * 1.3, z * 1.3) * smoothstep(ARENA_RADIUS, ARENA_RADIUS - 3.0, out)
	bed = lerpf(bed, SHOAL_Y + 0.08 * _wave(x * 1.7, z * 1.7), smoothstep(ARENA_RADIUS, ARENA_RADIUS + SHOAL_RISE, out))
	bed = lerpf(bed, BED, smoothstep(ARENA_RADIUS + SHOAL_END, ARENA_RADIUS + SHOAL_END + 4.0, out))
	if z < 60.0 and absf(x - 22.0) < 3.5:
		bed = ARENA_Y
	var ramp := smoothstep(32.0, 35.6, x) * smoothstep(5.0, 3.0, absf(z - 69.0))
	return lerpf(bed, -0.02, ramp)


static func _get_land(x: float, z: float) -> float:
	var best := BED
	for plate: Array in PLATES:
		var away := Vector2(maxf(maxf(plate[0] - x, x - plate[2]), 0.0), maxf(maxf(plate[1] - z, z - plate[3]), 0.0)).length()
		best = maxf(best, lerpf(plate[4], BED, smoothstep(0.0, plate[5], away)))
	var rough := 0.35 * sin(x * 0.9 + z * 0.37) + 0.35 * sin(z * 0.83 - x * 0.41)
	var hill := absf(sin(x * 0.31 + z * 0.17) + 0.7 * sin(z * 0.43 - x * 0.21))  # 高い丘は、上へだけでこぼこにする（下の屋根を出さない）
	var bridge := Vector2(maxf(maxf(-28.0 - x, x - 20.0), 0.0), maxf(maxf(-4.0 - z, z), 0.0)).length()  # 橋の上のカメラの前を塞がない
	return best + rough * smoothstep(-0.5, 2.0, best) * smoothstep(7.0, 5.0, best) + hill * smoothstep(5.0, 8.0, best) * smoothstep(5.0, 11.0, bridge)
