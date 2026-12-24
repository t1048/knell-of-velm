class_name SafeGround
extends Node
## 響き溜まりを置く所 = 最後に 0.5 秒以上立っていた、動かない床の上（architecture.md 8.2 の落下死）。
## 主人公の子に置くだけで動く。死んだとき、死に方によらず get_region と get_position を GameState.drop_echoes へ渡す。
## 立っている間は 0.2 秒ごとに更新するので、床の上で死んだときは、ほぼその場になる。
## 境の通路の中では、立っている側の区域の床として覚える（区域が入れ替わる前後でも変わらない）。だから、どちらから行っても拾える。
## 縁のきわは選ばず、まわり EDGE m にも床が続く所だけを覚える（溜まりの半分が、穴の上へはみ出さない）。

const STAND_TIME := 0.5
const AIR_TIME := 0.1  ## これより短く浮いても、立っているとみなす（段差）
const SAMPLE_GAP := 0.2
const REACH := 0.6  ## 足元を調べる長さ m
const WORLD_MASK := 1  ## 物理レイヤー 1
const EDGE := 0.6  ## 縁から、これだけ内側 m
const SIDES := 6  ## まわりの床を調べる向きの数
const DROP := 1.0  ## これより低い所へ落ちる側を、縁とみなす m（階段の途中は縁でない）

var _body: CharacterBody3D
var _region: StringName  ## 最後に入った区域。境の通路の中では、まだ前の区域のまま
var _stood: float = 0.0
var _air: float = 0.0
var _wait: float = 0.0
var _safe_region: StringName
var _safe_position: Vector3


func _ready() -> void:
	_body = get_parent() as CharacterBody3D
	# 主人公が初めて置かれるのは、最初の region_entered の後。
	var loader := Game.get_loader()
	if loader != null and loader.get_current() != null:
		_region = loader.get_current().region_id
	Events.region_entered.connect(func(region: StringName) -> void: _region = region)
	Events.player_spawned.connect(func(player: Player) -> void:
		if player == _body:
			reset())


func _physics_process(delta: float) -> void:
	_air = 0.0 if _body.is_on_floor() else _air + delta
	_stood = _stood + delta if _air <= AIR_TIME else 0.0
	_wait -= delta
	if _stood >= STAND_TIME and _wait <= 0.0:
		_wait = SAMPLE_GAP
		_sample()


## 開始と復帰の位置から覚え直す。
func reset() -> void:
	_stood = 0.0
	_wait = 0.0
	_safe_region = _find_region(_body.global_position)
	_safe_position = _body.global_position


func get_region() -> StringName:
	return _safe_region


## 床の面の位置。
func get_position() -> Vector3:
	return _safe_position


## 体の中心の真下に動かない床があり、まわりにも床が続くときだけ覚える。昇降機の上は選ばない。
func _sample() -> void:
	var at := _body.global_position
	var hit := _cast(at + Vector3.UP * REACH, at + Vector3.DOWN * REACH)
	if not hit.is_empty() and hit["collider"] is StaticBody3D and not hit["collider"] is AnimatableBody3D \
			and not _is_near_edge(at):
		_safe_region = _find_region(at)
		_safe_position = hit["position"]


func _find_region(at: Vector3) -> StringName:
	for node: Node in get_tree().get_nodes_in_group(RegionGate.GROUP):
		var region := (node as RegionGate).get_region_at(at)
		if region != &"":
			return region
	return _region


## 壁や手すりのある側は、落ちないので見ない。
func _is_near_edge(at: Vector3) -> bool:
	var middle := at + Vector3.UP * REACH
	for index: int in SIDES:
		var side := middle + Vector3.FORWARD.rotated(Vector3.UP, TAU * index / SIDES) * EDGE
		if _cast(middle, side).is_empty() and _cast(side, side + Vector3.DOWN * (REACH + DROP)).is_empty():
			return true
	return false


func _cast(from: Vector3, to: Vector3) -> Dictionary:
	return _body.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, to, WORLD_MASK, [_body.get_rid()]))
