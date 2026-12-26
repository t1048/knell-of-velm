class_name LancerBrain
extends EnemyBrain
## 塩の槍兵の判断（combat.md 13 章）: 今の間合いで届く技だけを選ぶ。懐へ入られたら、下がるか払う。遠ければ、道が空いているときだけ突進する。
## 間合いは data/moves/salt_lancer.json の range。割合と秒は data/enemies.json の special。

const SWEEP := &"atk_sweep"
const CHARGE := &"atk_charge"
const LANE_TICKS := 8  ## 突進の道を調べ直す間隔 刻み
const LANE_WIDTH := 0.6  ## 仲間がこれより近くを塞いでいれば突進しない m
const LANE_END := 0.6  ## 相手の手前は調べない m
const CHARGE_LEVEL := 0.6  ## 突進するときの、相手との高さの差の上限 m
const THINK := 1.0  ## 突進するかを決め直す間隔 秒
const SIDE_ROOM := 2.3  ## 払いの槍が左右へ届く長さ m
const SIDE_ANGLE := 75.0  ## その向き。正面からの片側の度
const SIDE_HEIGHT := 0.8
const CRAMPED := 0.001  ## 槍が壁に当たる払いの重みに掛ける。ほかに届く技が無いときだけ使う
const LEFT_POCKET := 2.2  ## これより離れたら、懐を出たとみなす m
const UNASKED := -1.0

var _charge_ready: bool = false  ## 突進すると決めているか
var _think: float = 0.0
var _lane_open: bool = false
var _lane_tick: int = -LANE_TICKS
var _answer_in: float = UNASKED  ## 懐へ入られてから、払うまでの残り。UNASKED なら入られていない
var _calm: float = 0.0  ## 被弾の後、攻め返さない残り 秒


func reset() -> void:
	super()
	_charge_ready = false
	_think = 0.0
	_answer_in = UNASKED
	_calm = 0.0


func think(delta: float) -> void:
	super(delta)
	_calm = maxf(_calm - delta, 0.0)
	if _enemy.is_aggro():
		_consider_charge(delta)
		_answer_pocket(delta)


func delay_attack(seconds: float) -> void:
	super(seconds)
	_calm = maxf(_calm, seconds)


## 遠くから突進すると決めているか。普段の間合い（approach_range）より遠くで順番を取るため。
func wants_charge() -> bool:
	return _charge_ready


## 最後の技が突進か。
func was_charge() -> bool:
	return _last == CHARGE


## 決めた技が、寄っても届かない間合いになっていたら、選び直す。
func try_attack() -> bool:
	if _plan != null and _unseen <= 0.0 and not _suits(_plan, get_distance(), true):
		_plan = _draw(INF, 0.0)
		_answering = false
		if _plan == null:
			drop_turn()
	return super()


## 間合いを問わない抽選（INF）でも、今の間合いから出せる技だけにする。遠くで払いと決めて、懐へ歩いて行かないように。
## 続けて 2 回使った技は、待ち時間の残る別の技が無いときだけ、もう 1 回使う。追い詰められたら、待ち時間を気にしない。
func _draw(distance: float, angle_deg: float) -> MoveData:
	var planning := distance == INF
	if planning:
		distance = get_distance()
	var ready: Array[MoveData] = []
	var cooling: Array[MoveData] = []
	var worn: Array[MoveData] = []
	for id: StringName in _enemy.get_enemy_data().moves:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move == null or not _suits(move, distance, planning) or not planning and angle_deg > move.angle:
			continue
		if id == CHARGE:
			return move  # 突進するかは _consider_charge が決めてある
		if id == _last and _repeats >= MAX_REPEAT:
			worn.append(move)
		elif _cooldowns.get(id, 0.0) > 0.0:
			cooling.append(move)
		else:
			ready.append(move)
	if ready.is_empty() and (not worn.is_empty() or not _can_retreat()):
		ready = cooling if not cooling.is_empty() else worn
	return _pick(ready)


## その間合いで使う技か。planning なら、寄ってから出す分も入れる。
func _suits(move: MoveData, distance: float, planning: bool) -> bool:
	if move.id == CHARGE:
		return _charge_ready and distance >= move.range.x and distance <= move.range.y and is_lane_open()
	if move.id == SWEEP:
		return distance <= move.range.y * REACH_SHARE
	return distance >= move.range.x and distance <= (_tuning.approach_range if planning else move.range.y)


func _is_in_reach(move: MoveData, distance: float) -> bool:
	if move.id == CHARGE:
		return distance >= move.range.x and distance <= move.range.y and get_angle() <= move.angle
	return super(move, distance)


func _get_weight(move: MoveData) -> float:
	var weight := super(move)
	if move.id != SWEEP:
		return weight
	var special := _enemy.get_enemy_data().special
	weight *= special[&"sweep_near"] if get_distance() < special[&"pocket"] else special[&"sweep_far"]
	return weight if _has_side_room() else weight * CRAMPED


## 突進の間合いに入ったら、間を置いて抽選する。いつも同じ始め方にしない。
func _consider_charge(delta: float) -> void:
	_think = maxf(_think - delta, 0.0)
	var move := DataDB.get_move(_enemy.actor_id, CHARGE)
	var distance := get_distance()
	if _unseen > 0.0 or distance < move.range.x or distance > move.range.y or _cooldowns.get(CHARGE, 0.0) > 0.0:
		_charge_ready = false
	elif _think <= 0.0:
		_think = THINK
		_charge_ready = randf() < _enemy.get_enemy_data().special[&"charge_chance"] and is_lane_open()


## 懐へ入られた。払うか下がるかを 1 回だけ決める。下がり切れないまま張り付かれたら、待たずに払う。
func _answer_pocket(delta: float) -> void:
	var special := _enemy.get_enemy_data().special
	var state := _enemy.get_state()
	var distance := get_distance()
	if distance >= special[&"pocket"] or state not in [EnemyBase.CHASE, EnemyBase.CIRCLE]:
		if distance > LEFT_POCKET or state == EnemyBase.ATTACK:
			_answer_in = UNASKED
		return
	if _answer_in == UNASKED:
		var sweeps := randf() < special[&"pocket_sweep"] and _has_side_room()
		_answer_in = 0.0 if sweeps or not _can_retreat() else special[&"pocket_patience"]
	_answer_in = maxf(_answer_in - delta, 0.0)
	if _answer_in <= 0.0 and _calm <= 0.0:
		_wait = 0.0


func _can_retreat() -> bool:
	return (_enemy as SaltLancer).get_footing().has_way()


## 相手までまっすぐ走れるか。壁・柱・腰までの壁・穴・仲間に遮られない。
func is_lane_open() -> bool:
	var now := Engine.get_physics_frames()
	if now - _lane_tick >= LANE_TICKS:
		_lane_tick = now
		_lane_open = _check_lane()
	return _lane_open


func _check_lane() -> bool:
	var target := _enemy.get_target()
	if target == null:
		return false
	var gap := target.global_position - _enemy.global_position
	if absf(gap.y) > CHARGE_LEVEL:
		return false
	gap.y = 0.0
	var run := gap.limit_length(maxf(gap.length() - LANE_END, 0.0))
	var step := DataDB.get_player().step_height
	if BodyProbe.get_free_share(_enemy, run, step) < 1.0 or not BodyProbe.follow_floor(_enemy, run, step).is_finite():
		return false
	var director := _enemy.get_director()
	return director == null or not director.blocks_lane(_enemy, target.global_position, LANE_WIDTH)


## 左右へ槍を振る場所があるか。幅 2 m の口では無い。
func _has_side_room() -> bool:
	var from := _enemy.global_position + Vector3.UP * SIDE_HEIGHT
	var space := _enemy.get_world_3d().direct_space_state
	for side: float in [1.0, -1.0]:
		var way := _enemy.get_facing().rotated(Vector3.UP, deg_to_rad(SIDE_ANGLE * side))
		if not space.intersect_ray(PhysicsRayQueryParameters3D.create(
				from, from + way * SIDE_ROOM, Hitbox.WALL_MASK)).is_empty():
			return false
	return true
