class_name CameraGlide
extends RefCounted
## カメラの最後のひと押し。行きたい所が急に離れても、1 コマに決まった長さまでしか動かさず、壁や岩には入れずに表面を滑らせる。
## 腕（CameraBoom）の先読みで間に合わない動き（転がる・殴られる・ボスが横へ走る）と、演出から戻る途中で使う。
## 間に岩があれば、上か横の空いた所を回る。それも塞がっていれば（部屋の口を抜けた直後）、体の通った道をたどって口をくぐる。
## 回り道を探すのは数コマに分け、1 コマの計算を長くしない。
## ふだんは行きたい所がすぐ近くなので、何も探らずそのまま置く。

const RADIUS := 0.2  ## 腕の球（probe_radius）より細くする。行きたい所は必ず空いている
const SKIN := 0.02
const WARM_REACH := 4.0  ## 暗転の間の試しで、頭から下へ調べる長さ m
const SLIDES := 3
const DETOURS: Array[Vector2] = [
	Vector2(0, 1.5), Vector2(1.5, 0.5), Vector2(-1.5, 0.5), Vector2(0, 3), Vector2(3, 1), Vector2(-3, 1),
	Vector2(3, 3), Vector2(-3, 3), Vector2(0, 5),
	Vector2(1.5, 0), Vector2(-1.5, 0), Vector2(3, 0), Vector2(-3, 0), Vector2(4.5, 0), Vector2(-4.5, 0),
	Vector2(4.5, 1.5), Vector2(-4.5, 1.5), Vector2(0, -1),
]  ## 回り道の候補。行き先へ向いて（右・上）m
const NEAR_DETOURS := 9  ## DETOURS のうち、先に調べる数。残りは、これと体の通った道で見つからないときに使う
const SHARES: Array[float] = [0.5, 0.15, 0.85, 0.0]  ## 回り道を置く所。行き先までの割合
const NEAR_SHARES := 3  ## SHARES のうち、先に調べる数
const CASTS := 32  ## 回り道と体の通った所を探すのに、1 コマで球を動かす回数の目安。残りは次のコマに続ける（全部を 1 度に調べると 1 ms を超える）
const SEARCH_USEC := 500  ## 回数が残っていても、回り道を探すのをこの時間 µs で切る。昇降機の口のように、1 回が重い所のため
const CRUMB := 0.3  ## 体の通った道を覚える間隔 m
const CRUMBS := 16
const STALL := 0.2  ## 1 コマに進める長さの、この割合も近づけなければ、引っかかったとみなす
const STALL_TIME := 0.25  ## 引っかかったまま、この秒が過ぎたら、行きたい所へ移す
const TRAIL_TIME := 0.6  ## 体の通った道をたどっても、この秒で追いつけなければ、行きたい所へ移す

var _at: Vector3
var _fresh: bool = true
var _cold: bool = true  ## この起動で、当たりの調べ方を全部は使っていない
var _stalled: float = 0.0
var _turning: bool = false  ## 回り道の途中
var _way: Vector3  ## 回り道で通る所
var _trail: Array[Vector3] = []  ## 体の中の空いている点が通った所。新しい順
var _trailing: float = 0.0  ## 体の通った道をたどっている秒
var _on_trail: bool = false
var _tried: int = 0  ## 今の壁で、調べた回り道の数。コマをまたいで続ける
var _casts: int = 0  ## このコマで球を動かした回数
var _ways: Array[Vector2i] = []  ## 調べる順の回り道。x = DETOURS の番号、y = SHARES の番号（-1 なら、壁に沿う 2 段）
var _query := PhysicsShapeQueryParameters3D.new()


func _init() -> void:
	var ball := SphereShape3D.new()
	ball.radius = RADIUS
	_query.shape = ball
	_query.collision_mask = CameraBoom.WALL_MASK
	for near: bool in [true, false]:
		for share: int in SHARES.size():
			for detour: int in DETOURS.size():
				if (detour < NEAR_DETOURS and share < NEAR_SHARES) == near:
					_ways.append(Vector2i(detour, share))
	for detour: int in DETOURS.size():
		_ways.append(Vector2i(detour, -1))


## 次の follow で、行きたい所へそのまま置く（場面の切り替え・復帰）。
func cut() -> void:
	_fresh = true
	_stalled = 0.0
	_turning = false
	_tried = 0
	_trailing = 0.0
	_trail.clear()


## goal は行きたい所、head は体の中の必ず空いている点、carry は体がこのコマで動いた分（いつも一緒に動く）、step はそのほかに動ける長さ。
## careful なら、近くても途中の壁を調べる（goal が壁の中を通ることがある、演出の間のつなぎ）。
func follow(space: PhysicsDirectSpaceState3D, goal: Vector3, head: Vector3, carry: Vector3, step: float, careful: bool, delta: float) -> Vector3:
	_note(head)
	if _cold:
		_warm_up(space, head)
	var rest := goal - _at - carry
	if _fresh or rest.length() <= step and not careful:
		_fresh = false
		_stalled = 0.0
		_turning = false
		_tried = 0
		_trailing = 0.0
		_at = goal
		return _at
	var left := rest.length()
	_on_trail = false
	_at = _slide(space, _at, carry + (_get_target(space, goal - carry, step, careful) - _at).limit_length(step))
	_trailing = _trailing + delta if _on_trail else 0.0
	var gained := left - _at.distance_to(goal)
	if _turning or _on_trail or _at.distance_to(goal) <= step or gained >= step * STALL or not _is_free(space, goal):
		_stalled = 0.0
	elif _tried == 0 or _tried >= _ways.size():  # 回り道を探している途中（ひととおり調べ終えるまで）は、引っかかったと数えない
		_stalled += delta
	if _stalled > STALL_TIME or _trailing > TRAIL_TIME:
		_stalled = 0.0
		_tried = 0
		_trailing = 0.0
		_at = goal
	return _at


## 初めて使う調べ方は、その 1 回だけ 10〜45 ms 掛かることがある（沈王を倒した瞬間の引っかかりが、演出で初めて使う接触点の計算だった）。
## 主人公が初めて立つ暗転の間に、床へ向けて全部を 1 度使っておく。床に当たるまで、毎コマ試す。
func _warm_up(space: PhysicsDirectSpaceState3D, head: Vector3) -> void:
	var down := Vector3.DOWN * WARM_REACH
	_is_free(space, head)
	_cold = _slide(space, head, down).is_equal_approx(head + down)


## 体の通った所を、間を空けて覚える。先頭は、いつも今の所。
func _note(head: Vector3) -> void:
	if _trail.size() < 2 or _trail[1].distance_to(head) >= CRUMB:
		_trail.push_front(head)
		if _trail.size() > CRUMBS:
			_trail.pop_back()
	else:
		_trail[0] = head


## まっすぐ行けるなら goal。間に岩があれば、上か横へ回る所。それも無ければ、体の通った所のうち、見えているいちばん新しい所。
## 回り道は数コマに分けて探す。体の通った所は、近い回り道が無いと分かったら使い始める（全部を調べるまで待つと、壁際で跳ぶ回数が増えた）。
## 演出の間（careful）は、主人公へ寄る絵にしないよう、全部を調べた後に使う。
func _get_target(space: PhysicsDirectSpaceState3D, goal: Vector3, step: float, careful: bool) -> Vector3:
	if _at.distance_to(goal) <= step or _is_clear(space, _at, goal):
		_turning = false
		_tried = 0
		return goal
	if _turning and _at.distance_to(_way) > step and _is_clear(space, _at, _way):
		return _way
	_turning = false
	if not _is_free(space, goal):
		return goal  # 行き先が岩の中を通っている間は、表面を滑って付いていく
	var trailed := _tried >= (_ways.size() if careful else NEAR_DETOURS * NEAR_SHARES)
	if _find_detour(space, goal, 0.5 if trailed else 1.0):
		_turning = true
		_tried = 0
		return _way
	if trailed:
		for crumb: Vector3 in _trail:
			if _is_clear(space, _at, crumb):
				_on_trail = true
				return crumb
	return goal


## 見つかれば _way に入れる。前のコマの続きから調べ、上限（CASTS と SEARCH_USEC の share 倍）に届いたら次のコマへ回す。
func _find_detour(space: PhysicsDirectSpaceState3D, goal: Vector3, share: float) -> bool:
	var ahead := goal - _at
	var right := ahead.cross(Vector3.UP).normalized()
	if right == Vector3.ZERO:
		right = Vector3.RIGHT
	var began := Time.get_ticks_usec()
	_casts = 0
	for turn: int in _ways.size():
		if _casts >= CASTS * share or Time.get_ticks_usec() - began >= SEARCH_USEC * share:
			break
		var pick := _ways[_tried % _ways.size()]
		_tried += 1
		var shift := right * DETOURS[pick.x].x + Vector3.UP * DETOURS[pick.x].y
		if pick.y >= 0:
			_way = _at + ahead * SHARES[pick.y] + shift
			if _is_clear(space, _at, _way) and _is_clear(space, _way, goal):
				return true
		else:
			_way = _at + shift
			var far := goal + shift
			if _is_clear(space, _at, _way) and _is_clear(space, _way, far) and _is_clear(space, far, goal):
				return true
	return false


func _is_clear(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3) -> bool:
	_casts += 1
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
