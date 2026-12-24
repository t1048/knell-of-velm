extends RefCounted
## kit_preview.gd の見本の一角・床の繰り返し・部品の一覧・明るさの測定。
## x は東、z は南。北 (−Z) に大きな口のある壁、その奥が丸天井の部屋。西に小さい口と崩れた壁、東に階段と胸壁。

const VIEWS: Dictionary = {
	# 名前: [カメラ, 見る点, 主人公の位置, 主人公の向き, 民の位置, 民の向き]
	"yard": [Vector3(-3.6, 2.6, 9.4), Vector3(1.6, 2.1, -6.0), Vector3(-1.6, 0, 4.2), -8.0, Vector3(1.8, 0, -2.6), 190.0],
	"game": [Vector3(0.0, 2.45, 6.2), Vector3(0.0, 1.45, 0.0), Vector3(0.0, 0, 2.0), 0.0, Vector3(1.9, 0, -3.4), 190.0],
	"arch": [Vector3(-4.4, 2.0, 1.2), Vector3(1.0, 2.9, -7.5), Vector3(-1.4, 0, -3.2), 0.0, Vector3(1.0, 0, -9.5), 180.0],
	"hall": [Vector3(2.9, 2.5, -7.4), Vector3(-1.8, 2.6, -16.0), Vector3(0.8, 0, -11.2), 10.0, Vector3(-2.2, 0, -15.0), 160.0],
	"hall_back": [Vector3(-3.4, 2.3, -16.4), Vector3(0.8, 2.4, -6.0), Vector3(-1.2, 0, -12.4), 200.0, Vector3(1.4, 0, -8.4), 20.0],
	"stairs": [Vector3(3.2, 2.7, 9.0), Vector3(9.6, 1.7, -1.6), Vector3(7.6, 0, 3.8), -30.0, Vector3(10.0, 3.0, -4.0), 180.0],
	"west": [Vector3(-2.2, 2.5, 5.2), Vector3(-10.0, 1.2, 0.4), Vector3(-5.6, 0, 2.6), 70.0, Vector3(-8.6, 0, 0.2), 250.0],
	"slab": [Vector3(0.5, 1.75, 2.1), Vector3(-0.1, 0.35, 0.1), Vector3(-1.5, 0, -0.2), 250.0, Vector3(20, 0, 20), 0.0],
	"slab_b": [Vector3(-2.2, 1.6, 7.7), Vector3(-3.0, 0.0, 5.9), Vector3(20, 0, 20), 0.0, Vector3(20, 0, 20), 0.0],
	"crack": [Vector3(1.1, 2.0, -13.6), Vector3(0.0, 1.35, -18.0), Vector3(1.2, 0, -15.6), 0.0, Vector3(20, 0, 20), 0.0],
	"near_wall": [Vector3(-4.6, 1.7, -2.6), Vector3(-6.2, 1.5, -6.0), Vector3(-7.4, 0, -4.6), 20.0, Vector3(20, 0, 20), 0.0],
}

## HeroLight の置き方の比べ [体から見た位置, 強さ]。0 番が art.md の始めの値。
const HERO_LIGHTS: Array = [[Vector3(0, 2.4, 1.2), 0.5], [Vector3(0, 2.7, 0.35), 0.5]]

## 仕掛け・自然・遠景は kit_props.gd で撮る。
const PROPS: PackedStringArray = ["rest_bell", "toll_bell", "fog_gate", "lift_6", "chain_4", "rubble_2", "rock_4", "echo_pool", "far_tower", "far_town"]

var p: Node3D          # kit_preview.gd


func _init(preview: Node3D) -> void:
	p = preview


func build() -> void:
	for x: int in range(-12, 13, 4):
		for z: int in range(-20, 13, 4):
			if x > 8 and z < 0:
				continue
			p.put("floor_4", Vector3(x, 0, z))
	# 北の壁と大きな口
	p.put("arch_4", Vector3(0, 0, -6), 0.0, 0)
	for x: int in [-5, 5]:
		p.put("wall_4h", Vector3(x, 0, -6), 0.0, 0 if x < 0 else 1)
	p.put("wall_4h", Vector3(-9, 0, -6), 0.0, 2)
	for x: int in [-3, 3]:
		p.put("pillar_6", Vector3(x, 0, -5.62), 0.0, 0 if x < 0 else 1)
	# 部屋: 12 x 12 m、天井 6 m
	for x: int in [-4, 0, 4]:
		for z: int in [-8, -12, -16]:
			p.put("vault_4", Vector3(x, 5.0, z), 90.0 * floorf(p.pick(Vector3(x, 0, z), 2.0) * 4.0))
	for z: int in [-8, -12, -16]:
		p.put("wall_4h", Vector3(-6, 0, z), 90.0)
		p.put("wall_4h", Vector3(6, 0, z), -90.0)
	for x: int in [-4, 4]:
		p.put("wall_4h", Vector3(x, 0, -18))
	for x: int in [-2, 2]:
		for z: int in [-10, -14]:
			p.put("pillar_6", Vector3(x, 0, z), 0.0, -1, 0.835)     # 丸天井の付け根 (y 5.0) に合わせて縮める
	p.put("arch_2", Vector3(0, 0, -18), 0.0, 1)
	p.put("wall_4", Vector3(0, 3, -18))
	p.put("wall_crack_2", Vector3(0, 0, -18))
	# 西の壁: 小さい口と扉、崩れた壁
	p.put("wall_4", Vector3(-11, 0, -4), 90.0, 3)
	p.put("arch_2", Vector3(-11, 0, 0), 90.0, 0)
	p.put_mesh("door_2_door", Vector3(-11, 0, 0) + Vector3(0, 0, 0.93), 90.0 - 38.0)
	p.put("wall_2", Vector3(-11, 0, 3), 90.0, 0)
	p.put("wall_broken_4", Vector3(-11, 0, 6), -90.0, 0)
	p.put("wall_broken_4", Vector3(-11, 0, 10), 90.0, 1)
	# 東: 階段で 3 m 上の床へ。縁は胸壁
	p.put("stair_4", Vector3(10, 0, 1), 0.0, 0)
	for z: int in [-4, -8]:
		p.put("floor_4", Vector3(10, 3, z))
	p.put("wall_4", Vector3(8.25, 0, -4), 90.0, 1)
	p.put("wall_4", Vector3(12.25, 0, -4), 90.0, 2)
	for z: float in [-3.0, -5.0]:
		p.put("parapet_2", Vector3(8.2, 3, z), -90.0, 0 if z > -4.0 else 1)
	p.put("parapet_2", Vector3(11.0, 3, -9.8), 180.0, 2)
	p.put("parapet_2", Vector3(9.0, 3, -9.8), 180.0, 1)
	# 南: 小さい床と碑文
	p.put("read_slab", Vector3(0, 0, 0.2), 0.0, 0)
	p.put("read_slab", Vector3(-3.0, 0, 6.0), 20.0, 1)
	for at: Vector3 in [Vector3(-3.6, 3.6, -9.5), Vector3(3.8, 3.4, -15.5)]:      # 屋内: 窓の光 (art.md 4 章)
		var lamp := OmniLight3D.new()
		lamp.position = at
		lamp.light_color = Color("#C9D8DE")
		lamp.light_energy = 1.0
		lamp.omni_range = 7.0
		p.root.add_child(lamp)


func shoot(only: PackedStringArray) -> void:
	for view: String in VIEWS:
		if not only.is_empty() and not only.has(view):
			continue
		_place(view)
		p.save(await p.shot(), "corner_" + view)


func _place(view: String) -> void:
	var v: Array = VIEWS[view]
	p.stand(p.hero, v[2], v[3])
	p.stand(p.folk, v[4], v[5])
	p.look(v[0], v[1])


# --- 明るさの測定 (art.md 2 章の合格) ------------------------------------------

func measure() -> void:
	# 名前: [主人公の位置, 主人公の向き, 民の位置, 民の向き]
	var spots: Dictionary = {
		"日なた": [Vector3(0, 0, 3.0), 0.0, Vector3(4.6, 0, -4.4), 180.0],
		"日陰": [Vector3(0, 0, 3.0), 0.0, Vector3(4.6, 0, -4.4), 180.0],       # 同じ場所で月だけを消す (影の中と同じ明るさ)
		"屋内": [Vector3(0, 0, -10.0), 0.0, Vector3(1.4, 0, -16.6), 180.0],
	}
	for spot: String in spots:
		var s: Array = spots[spot]
		p.suns[0].visible = spot != "日陰"
		p.stand(p.hero, s[0], s[1])
		p.stand(p.folk, s[2], s[3])
		var facing := Vector3(0, 0, 1).rotated(Vector3.UP, deg_to_rad(s[1]))
		p.look(s[0] + facing * 4.2 + Vector3(0, 2.45, 0), s[0] + Vector3(0, 1.35, 0) - facing * 1.0)
		var lamp: OmniLight3D = p.hero.find_children("*", "OmniLight3D", true, false)[0]
		for trial: Array in HERO_LIGHTS:
			lamp.position = trial[0]
			lamp.light_energy = trial[1]
			var img: Image = await p.shot()
			p.save(img, "measure_%s_%d" % [["sun", "shade", "hall"][spots.keys().find(spot)], HERO_LIGHTS.find(trial)])
			_report_hero("%s HeroLight %s %.2f" % [spot, trial[0], trial[1]], img, s[0], facing)
		await _measure_folk(spot, s)
	p.suns[0].visible = true


func _report_hero(title: String, img: Image, at: Vector3, facing: Vector3) -> void:
	var cloak: Vector3 = _lab(img, at + facing * 0.25 + Vector3(0, 1.0, 0), 0.14)
	var helm: Color = _mean(img, at + Vector3(0, 1.66, 0), 0.09)
	var right := facing.cross(Vector3.UP)
	var around := Vector3.ZERO          # 体のまわりの床 6 か所の平均
	var lit := Vector3.ZERO             # そのうち、主人公の影に入らない 5 か所 (影は北東へ伸びる)
	var each: PackedStringArray = []
	for q: Vector2 in [Vector2(-0.8, 0.2), Vector2(0.8, 0.2), Vector2(-0.8, -0.7), Vector2(0.8, -0.7), Vector2(-0.45, 1.0), Vector2(0.45, 1.0)]:
		var one: Vector3 = _lab(img, at + right * q.x + facing * q.y, 0.16)
		around += one / 6.0
		if not (q.x < 0.0 and q.y < 0.0):
			lit += one / 5.0
		each.append(str(snappedf(cloak.distance_to(one), 0.1)))
	print("MEASURE ", title, " 外套 L*=", snappedf(cloak.x, 0.1), " 床 L*=", snappedf(around.x, 0.1), " ΔE=", snappedf(cloak.distance_to(around), 0.1),
			" 影の外 L*=", snappedf(lit.x, 0.1), " ΔE=", snappedf(cloak.distance_to(lit), 0.1), " (", "/".join(each), ") 兜の色相=", snappedf(helm.h * 360.0, 1.0), " S=", snappedf(helm.s, 0.01))


func _measure_folk(spot: String, s: Array) -> void:
	var at: Vector3 = s[2]
	p.look(at + Vector3(0, 2.2, 5.0), at + Vector3(0, 1.0, 0))
	p.hero.visible = false
	var img: Image = await p.shot()
	var body: Vector3 = _lab(img, at + Vector3(0, 0.95, 0.1), 0.12)
	var wall_l: Vector3 = _lab(img, at + Vector3(-0.85, 1.0, 0), 0.14)
	var wall_r: Vector3 = _lab(img, at + Vector3(0.85, 1.0, 0), 0.14)
	print("MEASURE ", spot, " 民 L*=", snappedf(body.x, 0.1), " 後ろ L*=", snappedf(wall_l.x, 0.1), "/", snappedf(wall_r.x, 0.1),
			" ΔE=", snappedf(body.distance_to(wall_l), 0.1), "/", snappedf(body.distance_to(wall_r), 0.1))
	p.save(img, "measure_folk_" + ["sun", "shade", "hall"][["日なた", "日陰", "屋内"].find(spot)])


## 場所 at (部品の座標) のまわり、半径 r m の四角の平均の色。
func _mean(img: Image, at: Vector3, r: float) -> Color:
	var world: Vector3 = p.root.position + at
	var scale: Vector2 = Vector2(img.get_size()) / Vector2(p.get_viewport().get_visible_rect().size)
	var c: Vector2 = p.camera.unproject_position(world) * scale
	var e: Vector2 = p.camera.unproject_position(world + p.camera.global_basis.x * r) * scale
	var h: int = maxi(2, int(c.distance_to(e)))
	var sum := Vector3.ZERO
	var n: int = 0
	for y: int in range(maxi(0, int(c.y) - h), mini(img.get_height(), int(c.y) + h), 2):
		for x: int in range(maxi(0, int(c.x) - h), mini(img.get_width(), int(c.x) + h), 2):
			var q: Color = img.get_pixel(x, y)
			sum += Vector3(q.r, q.g, q.b)
			n += 1
	sum /= maxf(n, 1)
	return Color(sum.x, sum.y, sum.z)


func _lab(img: Image, at: Vector3, r: float) -> Vector3:
	var c: Color = _mean(img, at, r).srgb_to_linear()
	var x: float = (c.r * 0.4124 + c.g * 0.3576 + c.b * 0.1805) / 0.95047
	var y: float = c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722
	var z: float = (c.r * 0.0193 + c.g * 0.1192 + c.b * 0.9505) / 1.08883
	var f := func(t: float) -> float: return pow(t, 1.0 / 3.0) if t > 0.008856 else 7.787 * t + 16.0 / 116.0
	return Vector3(116.0 * f.call(y) - 16.0, 500.0 * (f.call(x) - f.call(y)), 200.0 * (f.call(y) - f.call(z)))


# --- 床 20 x 20 m の繰り返し、部品の一覧 ----------------------------------------

func floor_test() -> void:
	for x: int in range(-10, 11, 4):
		for z: int in range(-10, 11, 4):
			p.put("floor_4", Vector3(x, 0, z))
	for z: int in range(-11, 12, 2):          # 小さい床を横に並べ、2 m ずれた格子でも合うかを見る
		p.put("floor_2", Vector3(13, 0, z), 90.0 * (absi(z) % 4), 0)
	for x: int in [-10, -6, -2, 2, 6, 10]:
		p.put("wall_4", Vector3(x, 0, -12.25))
	p.flush()
	p.stand(p.hero, Vector3(0, 0, 4), 0.0)
	p.folk.visible = false
	p.look(Vector3(-6, 6.5, 14), Vector3(1, 0, -2))
	p.save(await p.shot(), "floor_20m")
	p.look(Vector3(0, 14, 0.1), Vector3(0, 0, 0))
	p.save(await p.shot(), "floor_top")


func sheets(only: PackedStringArray) -> void:
	p.environment.fog_enabled = false
	var cells: Array[Image] = []
	for part: String in p.table:
		if not only.is_empty() and not only.has(part) or PROPS.has(part):
			continue
		var kinds: Array = (p.table[part]["meshes"] as Array).filter(func(n: String) -> bool: return not (n.ends_with("_marks") or n.contains("shard") or n.contains("bar")))
		p.restart(3.0)
		var step: float = {"arch_4": 7.5, "read_slab": 2.0, "floor_2": 2.6, "door_2": 1.86, "door_4": 3.72, "pillar_6": 2.4, "parapet_2": 2.6}.get(part, 4.8)
		var wide: float = step * (kinds.size() - 1)
		for i: int in kinds.size():
			var at := Vector3(i * step - wide / 2.0, 1.5 if part == "vault_4" else 0.0, 0)
			if part.begins_with("door"):
				p.put_mesh(kinds[i], at if kinds.size() > 1 else Vector3(-0.93, 0, 0))
			else:
				p.put(part, at, 0.0, i)
		if part == "door_2":
			p.put_mesh("door_2_bar", Vector3(-0.93, 0, 0))
		if part == "wall_crack_2":
			for piece: Dictionary in p.table[part]["shards"]:
				var a: Array = piece["at"]
				p.put_mesh(str(piece["node"]), Vector3(2.6 + a[0] * 1.35, a[1] * 1.2, 0.3))
		p.flush()
		p.folk.visible = false
		p.stand(p.hero, Vector3(-wide / 2.0 - (4.0 if part == "arch_4" else 2.6 if part.begins_with("door") or part.begins_with("p") or part == "wall_crack_2" else 3.0), 0, 1.0), 160.0)
		var tall: float = {"wall_4h": 6.0, "arch_4": 6.0, "pillar_6": 6.0, "door_4": 4.5}.get(part, 2.6)
		var far: float = maxf(tall * 1.35 + 1.2, wide * 0.62 + 5.0)
		for side: float in [0.42, -0.55]:
			var up: float = -0.6 if part == "vault_4" else tall * 0.28 + 1.5
			p.look(Vector3(sin(side) * far, up, cos(side) * far), Vector3(-0.6, 2.0 if part == "vault_4" else tall * 0.42, 0), 58.0)
			cells.append(await p.shot(Vector2i(960, 600)))
	for i: int in range(0, cells.size(), 8):
		p.save_sheet(cells.slice(i, i + 8), 2, "parts_%d" % (i / 8 + 1) if only.is_empty() else "parts_" + "_".join(only))
	p.environment.fog_enabled = true
