class_name LevelRoot
extends Node3D
## 各区域のシーンの根（architecture.md 5.9）。子ノードの形は全区域で同じ。
## 印を探す、敵を置く・戻す、部屋ごとに見せ消しする、響き溜まりを置く。

const RESETTABLE := &"resettable"
const REST_BELL := &"rest_bell"
const ENEMY_SCENE := "res://src/enemies/%s/%s.tscn"
const LANTERN_BEARER := &"lantern_bearer"  ## 火の玉のモデルも要る敵
const ECHO_POOL := preload("res://src/world/objects/echo_pool.tscn")
const BY_ROOM: Array[NodePath] = [^"Props", ^"Lights"]  ## 部屋と同じ名前の子を、部屋と一緒に見せ消しする
const WORLD_MASK := 0b1
const DROP := 3.0  ## 置く所の床を、下へ探す長さ m
const CROWD := 1.3  ## 敵からこれより近くには置かない m
const RINGS: Array[float] = [1.5, 2.5, 4.0]  ## 空いた所を探す、印からの距離 m

@export var region_id: StringName
@export var far: Array[StringName] = []  ## 見える遠景（FarScenery.PIECES の名前）

var _held: Array[Resource] = []  ## 敵の場面。区域がある間、読んだままにする
var _geometry: LevelGeometry
var _users: Array[Node] = []  ## 木に入ってから、ほかのファイルを読む物（敵の置き場所・人・ボスの場・大鐘）。prepare が集める
var _apart: Array[Array] = []  ## take_apart で外した [物, 元の親]。まだ木に戻していない分
var _seen_from: Array[StringName] = []
var _echo_pool: EchoPool


func _ready() -> void:
	_users.clear()
	_geometry = get_node_or_null(^"Geometry") as LevelGeometry
	Events.enemy_died.connect(_on_enemy_died)
	# 後回しにする。攻撃や領域の知らせの途中では、当たりを木に足せない。
	Events.echo_pool_changed.connect(func(_exists: bool) -> void: _place_echo_pool.call_deferred())


func _process(_delta: float) -> void:
	_update_rooms()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		for row: Array in _apart:
			(row[0] as Node).free()


# --- 読み込み（LevelLoader・LevelLoad が呼ぶ） ---

## 木に入る前に、裏のスレッドで呼ばれる。
func prepare() -> void:
	for node: Node in find_children("*", "", true, false):  # 数千個ある。1 回で済ませる
		if node is LevelGeometry:
			(node as LevelGeometry).prepare()
		elif node is EnemySpawn or node is Npc or node is BossArena or node is GreatBell:
			_users.append(node)


## 木に入ってから要るファイル: 敵とボスの場面、人・敵・ボスのモデル、遠景。裏で読んで hold で持っておく。
## モデルは場面から参照されていない（AnimDriver が名前で読む）。持っていないと、置くたびに本体のスレッドで読み直す。
func get_later_files() -> PackedStringArray:
	var paths := FarScenery.get_files(far)
	for node: Node in _users:
		if node is EnemySpawn:
			var enemy := (node as EnemySpawn).enemy_id
			paths.append(ENEMY_SCENE % [enemy, enemy])
			if enemy == LANTERN_BEARER:
				paths.append(FireShell.MODEL)
		elif node is Npc:
			paths.append(Npc.SPARK)
		elif node is BossArena:
			paths.append((node as BossArena).get_boss_scene())
		elif node is GreatBell:
			paths.append(GreatBell.PART)
	for id: StringName in get_characters():
		paths.append(AnimDriver.MODEL_PATH % [id, id])
	var found := PackedStringArray()
	for path: String in paths:
		if path != "" and not found.has(path) and ResourceLoader.exists(path):
			found.append(path)
	return found


## この区域に出る、動きを持つ体（data の ID）。prepare の後、木に入る前に使う。
func get_characters() -> Array[StringName]:
	var found: Array[StringName] = []
	for node: Node in _users:
		var id: StringName = &""
		if node is EnemySpawn:
			id = (node as EnemySpawn).enemy_id
		elif node is Npc:
			id = (node as Npc).npc_id
		elif node is BossArena and (node as BossArena).get_boss_scene() != "":
			id = (node as BossArena).boss_id
		if id != &"" and not found.has(id):
			found.append(id)
	return found


## 地形の部屋と人を外して持つ。木に入れる前に呼ぶ。当たりが数百、人は 1 人 4 ms ほどあり、一度に入れると 1 コマが止まる。
func take_apart() -> void:
	var geometry := get_node_or_null(^"Geometry")
	var parts: Array[Node] = geometry.get_children() if geometry != null else []
	parts.append_array(_users.filter(func(node: Node) -> bool: return node is Npc))
	for part: Node in parts:
		_apart.append([part, part.get_parent()])
		part.owner = null  # 残すと、戻す時に警告が 1 つずつ出て、その書き出しでも止まる
		part.get_parent().remove_child(part)


## 外した物を、budget マイクロ秒を超えるまで元の親へ戻す。全部戻ったら true。
func attach_some(budget: int) -> bool:
	var limit := Time.get_ticks_usec() + budget
	while not _apart.is_empty() and Time.get_ticks_usec() < limit:
		var row: Array = _apart.pop_front()
		(row[1] as Node).add_child(row[0] as Node)
	return _apart.is_empty()


func hold(resource: Resource) -> void:
	_held.append(resource)


## 敵を 2 フレームに 1 体ずつ置き（1 体で約 2.5 ms 掛かる）、響き溜まりを置く。await できる。歩いて出入りする間に倒した敵は、倒れたままにする。
func populate() -> void:
	_place_echo_pool()
	var loader := Game.get_loader()
	for spawn: EnemySpawn in get_enemy_spawns():
		if spawn.get_enemy() == null and (loader == null or not loader.is_fallen(spawn.spawn_id)):
			spawn.spawn(_get_part(^"Spawns"))
			for wait: int in 2:
				await get_tree().process_frame
				if not is_inside_tree():
					return


# --- 印 ---

## Markers の下の Marker3D の位置。
func get_marker(marker_id: StringName) -> Transform3D:
	var marker := _find_marker(marker_id)
	if marker == null:
		push_warning("LevelRoot %s: 印が無い: %s" % [region_id, marker_id])
		return Transform3D.IDENTITY
	return marker.global_transform


func has_marker(marker_id: StringName) -> bool:
	return _find_marker(marker_id) != null


## 開始点か灯鐘の、立つ所。灯鐘は RestBell.get_spawn、無ければ灯鐘と同じ名前の印。
func get_spawn_point(spot_id: StringName) -> Transform3D:
	for node: Node in get_tree().get_nodes_in_group(REST_BELL):
		if is_ancestor_of(node) and node.get(&"bell_id") == spot_id and node.has_method(&"get_spawn"):
			return node.call(&"get_spawn")
	return get_marker(spot_id)


## at の真下の床の上で、敵から離れた所。at に立てなければ、近くの同じ高さの床を探す。
func find_free_spot(at: Transform3D) -> Transform3D:
	var first := _drop_to_floor(at.origin)
	if not first.is_finite():
		push_error("LevelRoot %s: 置く所に床が無い: %s" % [region_id, at.origin])
		return at
	var spots: Array[Vector3] = [first]
	for ring: float in RINGS:
		for step: int in 8:
			var spot := _drop_to_floor(first + at.basis * (Vector3.BACK.rotated(Vector3.UP, TAU * step / 8.0) * ring))
			if spot.is_finite() and absf(spot.y - first.y) < 0.4 and not _is_blocked(first, spot):
				spots.append(spot)
	for spot: Vector3 in spots:
		if not _is_crowded(spot):
			return Transform3D(at.basis, spot)
	return Transform3D(at.basis, first)


# --- 敵 ---

func get_enemy_spawns() -> Array[EnemySpawn]:
	var spawns: Array[EnemySpawn] = []
	for node: Node in find_children("*", "EnemySpawn", true, false):
		spawns.append(node as EnemySpawn)
	return spawns


## 休息・死亡で敵を戻す。倒した敵も戻る。グループ resettable の reset() を呼ぶ。
## 倒したボスを戻さないのは、ボスの部屋が自分の印を見て決める。
func reset_actors() -> void:
	var loader := Game.get_loader()
	if loader != null:
		loader.forget_fallen()
	for spawn: EnemySpawn in get_enemy_spawns():
		if spawn.get_enemy() == null:
			spawn.spawn(_get_part(^"Spawns"))
	for node: Node in get_tree().get_nodes_in_group(RESETTABLE):
		if is_ancestor_of(node) and node.has_method(&"reset"):
			node.call(&"reset")


## EnemyDirector が無ければ null。
func get_director() -> EnemyDirector:
	return get_node_or_null(^"EnemyDirector") as EnemyDirector


func _on_enemy_died(enemy: EnemyBase, _echoes: int) -> void:
	var loader := Game.get_loader()
	if loader == null:
		return
	for spawn: EnemySpawn in get_enemy_spawns():
		if spawn.get_enemy() == enemy:
			loader.note_fallen(spawn.spawn_id)


# --- 部屋の見せ消し ---

## 今、見せている元の部屋（主人公とカメラのいる部屋）。確認用。
func get_seen_from() -> Array[StringName]:
	return _seen_from


## 見せる部屋を選び直す。地形を後から戻したとき。
func refresh_rooms() -> void:
	_seen_from = []
	_update_rooms()


## 主人公かカメラのいる部屋から見える部屋だけを描く。どちらも部屋の外（通路・屋外の端）なら、前のまま。
func _update_rooms() -> void:
	var player := Game.get_player()
	if _geometry == null or player == null:
		return
	var from: Array[StringName] = []
	for point: Vector3 in [player.global_position + Vector3.UP, Game.get_camera().get_camera().global_position]:
		var room := _geometry.find_room(point, 0.3)
		if room != &"" and not from.has(room):
			from.append(room)
	from.sort()
	if from.is_empty() or from == _seen_from:
		return
	_seen_from = from
	var shown := _geometry.show_from(from)
	for path: NodePath in BY_ROOM:
		var parent := get_node_or_null(path)
		for child: Node in parent.get_children() if parent != null else []:
			if child is Node3D and _geometry.rooms.has(child.name):
				(child as Node3D).visible = shown.has(String(child.name))


# --- 響き溜まり ---

## GameState の溜まりに形を合わせる。前の溜まりは、拾われたか消えたかの動きをしてから、自分で消える。
func _place_echo_pool() -> void:
	if is_instance_valid(_echo_pool):
		_echo_pool.vanish()
	_echo_pool = null
	var pool := GameState.get_echo_pool()
	if pool.is_empty() or not _holds_pool(pool["region"], pool["position"]):
		return
	_echo_pool = ECHO_POOL.instantiate() as EchoPool
	_echo_pool.position = pool["position"]
	_get_part(^"Interactables").add_child(_echo_pool)


## この区域の溜まりか。境の通路の中央の物は、両方の区域に置く（入れ替わる前と後のどちらでも見える）。
func _holds_pool(region: StringName, at: Vector3) -> bool:
	if region == region_id:
		return true
	return find_children("*", "RegionGate", true, false).any(func(node: Node) -> bool:
		var gate := node as RegionGate
		return region in [gate.region_a, gate.region_b] and gate.is_middle(at))


# --- 中身 ---

## 決まった名前の子。無ければ根。
func _get_part(path: NodePath) -> Node3D:
	var part := get_node_or_null(path) as Node3D
	return part if part != null else self


func _find_marker(marker_id: StringName) -> Marker3D:
	return get_node_or_null("Markers/" + marker_id) as Marker3D if marker_id != &"" else null


## 床が無ければ INF。
func _drop_to_floor(at: Vector3) -> Vector3:
	var hit := _cast(at + Vector3.UP, at + Vector3.DOWN * DROP)
	return hit["position"] if not hit.is_empty() else Vector3.INF


func _is_blocked(from: Vector3, to: Vector3) -> bool:
	return not _cast(from + Vector3.UP, to + (to - from).normalized() * 0.5 + Vector3.UP).is_empty()


func _is_crowded(spot: Vector3) -> bool:
	for spawn: EnemySpawn in get_enemy_spawns():
		var enemy := spawn.get_enemy()
		if enemy != null and enemy.is_alive() and enemy.global_position.distance_to(spot) < CROWD:
			return true
	return false


func _cast(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, WORLD_MASK))
