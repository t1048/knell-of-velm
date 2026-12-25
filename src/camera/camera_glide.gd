class_name CameraGlide
extends RefCounted
## カメラの最後のひと押し。行きたい所が急に離れても、1 コマに決まった長さまでしか動かさず、壁や岩には入れずに表面を滑らせる。
## 腕（CameraBoom）の先読みで間に合わない動き（転がる・殴られる・ボスが横へ走る）と、演出から戻る途中で使う。
## 間に岩があれば、上か横の空いた所を回る。それも塞がっていれば（部屋の口を抜けた直後）、体の通った道をたどって口をくぐる。
## ふだんは行きたい所がすぐ近くなので、何も探らずそのまま置く。

const RADIUS := 0.2  ## 腕の球（probe_radius）より細くする。行きたい所は必ず空いている
const SKIN := 0.02
const SLIDES := 3
const DETOURS: Array[Vector2] = [
	Vector2(0, 1.5), Vector2(1.5, 0), Vector2(-1.5, 0), Vector2(1.5, 0.5), Vector2(-1.5, 0.5),
	Vector2(0, 3), Vector2(3, 0), Vector2(-3, 0), Vector2(3, 1), Vector2(-3, 1),
	Vector2(3, 3), Vector2(-3, 3), Vector2(0, 5), Vector2(4.5, 0), Vector2(-4.5, 0),
	Vector2(4.5, 1.5), Vector2(-4.5, 1.5), Vector2(0, -1.0),
]  ## 回り道の候補。行き先へ向いて（右・上）m
const CRUMB := 0.3  ## 体の通った道を覚える間隔 m
const CRUMBS := 16
const STALL := 0.2  ## 1 コマに進める長さの、この割合も近づけなければ、引っかかったとみなす
const STALL_TIME := 0.25  ## 引っかかったまま、この秒が過ぎたら、行きたい所へ移す
const TRAIL_TIME := 0.6  ## 体の通った道をたどっても、この秒で追いつけなければ、行きたい所へ移す

var _at: Vector3
var _fresh: bool = true
var _stalled: float = 0.0
var _turning: bool = false  ## 回り道の途中
var _way: Vector3  ## 回り道で通る所
var _trail: Array[Vector3] = []  ## 体の中の空いている点が通った所。新しい順
var _trailing: float = 0.0  ## 体の通った道をたどっている秒
var _on_trail: bool = false
var _query := PhysicsShapeQueryParameters3D.new()


func _init() -> void:
	var ball := SphereShape3D.new()
	ball.radius = RADIUS
	_query.shape = ball
	_query.collision_mask = CameraBoom.WALL_MASK


## 次の follow で、行きたい所へそのまま置く（場面の切り替え・復帰）。
func cut() -> void:
	_fresh = true
	_stalled = 0.0
	_turning = false
	_trailing = 0.0
	_trail.clear()


## goal は行きたい所、head は体の中の必ず空いている点、carry は体がこのコマで動いた分（いつも一緒に動く）、step はそのほかに動ける長さ。
## careful なら、近くても途中の壁を調べる（goal が壁の中を通ることがある、演出の間のつなぎ）。
func follow(space: PhysicsDirectSpaceState3D, goal: Vector3, head: Vector3, carry: Vector3, step: float, careful: bool, delta: float) -> Vector3:
	_note(head)
	var rest := goal - _at - carry
	if _fresh or rest.length() <= step and not careful:
		_fresh = false
		_stalled = 0.0
		_turning = false
		_trailing = 0.0
		_at = goal
		return _at
	var left := rest.length()
	_on_trail = false
	_at = _slide(space, _at, carry + (_get_target(space, goal - carry, step) - _at).limit_length(step))
	_trailing = _trailing + delta if _on_trail else 0.0
	var gained := left - _at.distance_to(goal)
	if _turning or _on_trail or _at.distance_to(goal) <= step or gained >= step * STALL or not _is_free(space, goal):
		_stalled = 0.0
	else:
		_stalled += delta
	if _stalled > STALL_TIME or _trailing > TRAIL_TIME:
		_stalled = 0.0
		_trailing = 0.0
		_at = goal
	return _at


## 体の通った所を、間を空けて覚える。先頭は、いつも今の所。
func _note(head: Vector3) -> void:
	if _trail.size() < 2 or _trail[1].distance_to(head) >= CRUMB:
		_trail.push_front(head)
		if _trail.size() > CRUMBS:
			_trail.pop_back()
	else:
		_trail[0] = head


## まっすぐ行けるなら goal。間に岩があれば、上か横へ回る所。それも無ければ、体の通った所のうち、見えているいちばん新しい所。
func _get_target(space: PhysicsDirectSpaceState3D, goal: Vector3, step: float) -> Vector3:
	if _at.distance_to(goal) <= step or _is_clear(space, _at, goal):
		_turning = false
		return goal
	if _turning and _at.distance_to(_way) > step and _is_clear(space, _at, _way):
		return _way
	_turning = false
	if not _is_free(space, goal):
		return goal  # 行き先が岩の中を通っている間は、表面を滑って付いていく
	var ahead := goal - _at
	var right := ahead.cross(Vector3.UP).normalized()
	if right.length_squared() < 0.001:
		right = Vector3.RIGHT
	for share: float in [0.5, 0.15, 0.85, 0.0]:
		for detour: Vector2 in DETOURS:
			var way := _at + ahead * share + right * detour.x + Vector3.UP * detour.y
			if _is_clear(space, _at, way) and _is_clear(space, way, goal):
				_turning = true
				_way = way
				return way
	for detour: Vector2 in DETOURS:
		var shift := right * detour.x + Vector3.UP * detour.y
		var way_a := _at + shift
		var way_b := goal + shift
		if _is_clear(space, _at, way_a) and _is_clear(space, way_a, way_b) and _is_clear(space, way_b, goal):
			_turning = true
			_way = way_a
			return way_a
	for crumb: Vector3 in _trail:
		if _is_clear(space, _at, crumb):
			_on_trail = true
			return crumb
	return goal


func _is_clear(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3) -> bool:
	_query.transform = Transform3D(Basis.IDENTITY, from)
	_query.motion = to - from
	return space.cast_motion(_query)[0] >= 1.0


func _slide(space: PhysicsDirectSpaceState3D, from: Vector3, motion: Vector3) -> Vector3:
	var at := from
	for turn: int in SLIDES:
		var length := motion.length()
		if length < 0.0001:
			break
		_query.transform = Transform3D(Basis.IDENTITY, at)
		_query.motion = motion
		var share := space.cast_motion(_query)
		if share[0] >= 1.0:
			return at + motion
		_query.transform.origin = at + motion * share[1]  # ちょうど触れる所
		at += motion * maxf(share[0] - SKIN / length, 0.0)
		_query.motion = Vector3.ZERO
		var touch := space.get_rest_info(_query)
		if touch.is_empty():
			break
		var normal: Vector3 = touch["normal"]
		motion = (motion * (1.0 - share[0])).slide(normal) + normal * SKIN
	return at


func _is_free(space: PhysicsDirectSpaceState3D, at: Vector3) -> bool:
	_query.transform = Transform3D(Basis.IDENTITY, at)
	_query.motion = Vector3.ZERO
	return space.intersect_shape(_query, 1).is_empty()
