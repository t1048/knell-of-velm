class_name BossBrain
extends EnemyBrain
## ボスの判断（combat.md 14 章「技の選び方」）。気づきと見失いは無く、BossArena が始めた相手だけを追う。
## 技は 3 通りで決まる: 今の間合いからの抽選（pick）、相手の動きへの答え（data の rules。far・close・behind・drink）、続けて出す（chain）。ほかに、寄れないとき（blocked）。

signal move_started(id: StringName, reason: StringName)  ## 確認用。reason は上の名前

const OPENING := 0.9  ## 戦いの始まりから、最初の技まで 秒
const PHASE_OPENING := 0.6
const BREATH := 0.25  ## 答えの技でも、前の技の終わりからこれだけは空ける 秒
const PATIENCE := 1.2  ## 答えると決めてから、出せずにあきらめるまで 秒
const FORGET := 2.0  ## 条件から外れている間、続いた秒が減る速さ（1 秒あたり）
const APPROACHING: Array[StringName] = [BossRuleData.FAR, BossRuleData.CLOSE]
const GIVE_UP := 1.5  ## 決めた技を出せなければ、この秒で選び直す
const GIVE_UP_CLOSE := 0.8
const GIVE_UP_FAR := 4.0
const STEP_BACK := 0.6  ## これだけ間が空けば届く技なら、横へ開きながら待つ m
const REPEAT_MEMORY := 1.3  ## 同じ技しか届かないとき、また出すまでの秒
const BLOCKED_ANGLE := 25.0  ## 阻まれたときに技を出す、正面からの片側の度
const OLDER_WEIGHT := 0.7  ## 2 つ前と同じ技の重みに掛ける


## rules の 1 行と、その続き具合。
class Watch:
	var rule: BossRuleData
	var held: float = 0.0  ## 条件が続いた秒
	var rest: float = 0.0
	var on: bool = false  ## 前の刻みに条件がそろっていた（drink の始まりを見る）
	var pending: float = 0.0  ## 答えると決めた残りの秒。0 なら決めていない


var _boss: BossBase
var _watches: Array[Watch] = []
var _since: float = INF  ## 前の技が終わってからの秒
var _older: StringName  ## 2 つ前の技


func setup(enemy: EnemyBase) -> void:
	super(enemy)
	_boss = enemy as BossBase


func reset() -> void:
	super()
	_since = INF
	_older = &""
	_watches.clear()
	var data := _boss.get_boss_data()
	if data == null:
		return
	for rule: BossRuleData in data.rules:
		_watch_rule(rule)
	if data.punish_chance > 0.0:
		var drink := BossRuleData.new()
		drink.on = BossRuleData.DRINK
		drink.hold = data.punish_delay
		drink.chance = data.punish_chance
		_watch_rule(drink)


## BossArena が戦いを始めた。
func engage(target: ActorBase) -> void:
	_known = target.global_position
	_unseen = 0.0
	_wait = OPENING
	_enemy.set_target(target)


## 段階が変わった。前の段階の間合い・待ちは忘れる。
func start_phase() -> void:
	drop_turn()
	_cooldowns.clear()
	_wait = PHASE_OPENING
	for watch: Watch in _watches:
		watch.held = 0.0
		watch.pending = 0.0


func think(delta: float) -> void:
	super(delta)
	_since += delta
	# 崩れ・致命・よろけの間は数えない（反撃の隙に踏み込んだ人を、立ち直りざまに罰しない）。
	if _boss.is_fighting() and _enemy.get_target() != null and not _enemy.get_state() in [EnemyBase.STAGGER, EnemyBase.CRITICAL, BossBase.REEL]:
		for watch: Watch in _watches:
			_update(watch, delta)


# --- 気づきは使わない ---

func notice(_target: ActorBase, _why: StringName) -> void:
	pass


func hear_call(_target: ActorBase) -> void:
	pass


func _watch(_delta: float) -> void:
	pass


## 柱の陰にいても、居場所は分かる。
func _follow(_delta: float) -> void:
	_unseen = 0.0
	var target := _enemy.get_target()
	if target != null and target.is_alive():
		_known = target.global_position


# --- 選ぶ ---

## 今の間合いで届く技から決める。届く技が無ければ、寄って出す技。
func take_turn() -> bool:
	if _plan != null:
		return true
	if _wait > 0.0:
		return false
	var move := _draw(get_distance(), 0.0)
	if move == null:
		move = _draw(INF, 0.0)
		if move != null and move.range.x > get_distance() + STEP_BACK:
			move = null  # 近すぎる。離れるのを待たず、届く技が使えるようになるまで間合いを保つ
	return _set_plan(move, &"pick")


## 縁や柱に阻まれて寄れない。届く技が無ければ、抽選に出る技のうち、いちばん遠くまで届く技をその場で出す（追うだけで固まらない）。
func strike_from_here() -> void:
	drop_turn()
	if _wait > 0.0 or get_angle() > BLOCKED_ANGLE:
		return
	var move := _draw(get_distance(), get_angle())
	if move == null:
		for id: StringName in _boss.get_phase_data().moves:
			var other := DataDB.get_move(_enemy.actor_id, id)
			if other != null and _is_unlocked(id) and not _is_overused(id) and _is_wanted(other) \
					and (move == null or other.range.y > move.range.y):
				move = other
	if _set_plan(move, &"blocked"):
		_enemy.start_move(move.id)


## 決めた技を出せないまま、時間がたちすぎたか。離れていく相手を、短い技でいつまでも追わない。
func is_turn_stale() -> bool:
	if _plan == null:
		return false
	return _plan_time > (GIVE_UP_CLOSE if _reason == BossRuleData.CLOSE else GIVE_UP_FAR if _reason == BossRuleData.FAR else GIVE_UP)


func note_move(move: MoveData) -> void:
	_older = _last
	super(move)
	_since = 0.0
	move_started.emit(move.id, _reason)


## 技が終わったか、止められた。振り終えたなら、続けて出す技を決める。
func rest() -> void:
	var data := _enemy.get_enemy_data()
	_wait = randf_range(data.wait.x, data.wait.y)
	_since = 0.0
	drop_turn()
	if _last == &"":
		return  # 技の途中で始めの姿へ戻された
	var move := DataDB.get_move(_enemy.actor_id, _last)
	if move == null or _enemy.get_anim().get_time() < _enemy.get_looks().get_length(move.clip) - 0.01:
		return
	for watch: Watch in _watches:
		var rule := watch.rule
		if rule.on == BossRuleData.CHAIN and rule.after_move == _last and _is_in_season(watch) and randf() < rule.chance:
			var next := _pick_from(rule.moves, true)
			if _set_plan(next, BossRuleData.CHAIN):
				watch.rest = rule.rest
				_wait = 0.0
				return


## 重みで抽選する。distance が INF なら、間合いを問わない。直前と同じ技は出にくく、3 回は続けない。
## ほかに出せる技が無いまま REPEAT_MEMORY 秒たてば、また同じ技を出す（何もしなくなるのを防ぐ）。
func _draw(distance: float, angle_deg: float) -> MoveData:
	var move := _draw_among(distance, angle_deg, false)
	return _draw_among(distance, angle_deg, true) if move == null and _since >= REPEAT_MEMORY else move


func _draw_among(distance: float, angle_deg: float, again: bool) -> MoveData:
	var phase := _boss.get_phase_data()
	var ready: Array[MoveData] = []
	var weights := PackedFloat32Array()
	var total := 0.0
	for id: StringName in phase.moves:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move == null or not _is_unlocked(id) or _cooldowns.get(id, 0.0) > 0.0 or not again and _is_overused(id):
			continue
		if distance != INF and not _reaches(move, distance, angle_deg):
			continue
		var weight: float = phase.weights.get(id, move.weight_ai)
		if id == _last:
			weight *= _boss.get_boss_data().repeat_weight
		elif id == _older:
			weight *= OLDER_WEIGHT
		weight = _boss.weigh_move(id, weight)
		if weight > 0.0:
			ready.append(move)
			weights.append(weight)
			total += weight
	var pick := randf() * total
	for index: int in ready.size():
		pick -= weights[index]
		if pick <= 0.0:
			return ready[index]
	return ready[-1] if not ready.is_empty() else null


## 今の段階で使える技か。
func _is_unlocked(id: StringName) -> bool:
	var phase := _boss.get_phase_data()
	return phase.moves.has(id) and _boss.get_health_ratio() <= phase.unlock_below.get(id, 1.0)


## もう続けて出しすぎているか。
func _is_overused(id: StringName) -> bool:
	return id == _last and _repeats >= MAX_REPEAT


## 今の段階で、抽選に出る技か（重みが 0 でない）。
func _is_wanted(move: MoveData) -> bool:
	return _boss.weigh_move(move.id, _boss.get_phase_data().weights.get(move.id, move.weight_ai)) > 0.0


func _reaches(move: MoveData, distance: float, angle_deg: float) -> bool:
	return distance >= move.range.x and distance <= move.range.y * REACH_SHARE and angle_deg <= move.angle


func _set_plan(move: MoveData, reason: StringName) -> bool:
	_plan = move
	_plan_time = 0.0
	_reason = reason
	return move != null


# --- 相手の動きに答える ---

func _watch_rule(rule: BossRuleData) -> void:
	var watch := Watch.new()
	watch.rule = rule
	_watches.append(watch)


func _update(watch: Watch, delta: float) -> void:
	var rule := watch.rule
	if rule.on == BossRuleData.CHAIN:
		watch.rest = maxf(watch.rest - delta, 0.0)
		return
	watch.rest = maxf(watch.rest - delta, 0.0)
	var on := _is_met(rule)
	if watch.pending > 0.0:
		if _enemy.get_state() != EnemyBase.ATTACK:
			watch.pending -= delta  # 技の途中で決めた答えは、振り終わるまで取っておく
		if (on or rule.on == BossRuleData.DRINK) and _answer(watch):
			watch.pending = 0.0
		return
	if rule.on == BossRuleData.DRINK:
		# 飲み始めた瞬間に 1 回だけ引き、hold 秒の後に答える。
		if on and not watch.on and _is_in_season(watch) and randf() < rule.chance:
			watch.held = delta
		elif watch.held > 0.0:
			watch.held += delta
			if watch.held >= rule.hold:
				watch.held = 0.0
				watch.pending = PATIENCE
	else:
		watch.held = watch.held + delta if on else maxf(watch.held - FORGET * delta, 0.0)
		if watch.held >= rule.hold and on and _is_in_season(watch):
			watch.held = 0.0
			if randf() < rule.chance:
				watch.pending = PATIENCE
	watch.on = on


func _is_met(rule: BossRuleData) -> bool:
	match rule.on:
		BossRuleData.FAR:
			return get_distance() >= rule.distance
		BossRuleData.CLOSE:
			# 殴られてよろけている・倒れている間は、居座りに数えない。
			var close := _enemy.get_target() as Player
			return get_distance() <= rule.distance and (close == null or close.get_state() != Player.HURT)
		BossRuleData.BEHIND:
			return get_distance() <= rule.distance and get_angle() >= rule.angle
		BossRuleData.DRINK:
			var player := _enemy.get_target() as Player
			return player != null and player.get_state() == Player.USE_ITEM
	return false


func _is_in_season(watch: Watch) -> bool:
	var rule := watch.rule
	return watch.rest <= 0.0 and (rule.phase == 0 or rule.phase == _boss.get_phase()) \
			and _boss.get_health_ratio() <= rule.below


## 手が空いていれば、待ちを飛ばして技を決める。離れた相手と懐の相手へは、届く所まで寄って出す。ほかは、今届く技だけ。
func _answer(watch: Watch) -> bool:
	var state := _enemy.get_state()
	if _since < BREATH or state != EnemyBase.CHASE and state != EnemyBase.RECOVER:
		return false
	var rule := watch.rule
	var move := _pick_from(rule.moves, not rule.on in APPROACHING) if not rule.moves.is_empty() \
			else _draw(get_distance(), get_angle())
	if move == null:
		return false
	watch.rest = rule.rest
	_wait = 0.0
	if state != EnemyBase.CHASE:
		_enemy.get_current_state().machine.request(EnemyBase.CHASE)
	return _set_plan(move, rule.on)


## ids のうち、今の間合いで届く物から 1 つ。無いか、ボスの事情でどれも重み 0 なら、寄れば届く物から（reach_only なら選ばない）。
## 次に使うまでの秒は見ない。今の段階で使わない技は出さない。3 回は続けない。
func _pick_from(ids: Array[StringName], reach_only: bool) -> MoveData:
	var near: Array[MoveData] = []
	var others: Array[MoveData] = []
	for id: StringName in ids:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move == null or not _is_unlocked(id) or _is_overused(id):
			continue
		if _reaches(move, get_distance(), 0.0):
			near.append(move)
		elif get_distance() > move.range.x:
			others.append(move)
	var picked := _pick_weighed(near)
	return _pick_weighed(others) if picked == null and not reach_only else picked


## どれも同じ重みから、ボスの事情だけを掛けて 1 つ引く。重み 0 の技は引かない。全部 0 なら null。
func _pick_weighed(moves: Array[MoveData]) -> MoveData:
	var ready: Array[MoveData] = []
	var weights := PackedFloat32Array()
	var total := 0.0
	for move: MoveData in moves:
		var weight := _boss.weigh_move(move.id, 1.0)
		if weight > 0.0:
			ready.append(move)
			weights.append(weight)
			total += weight
	if ready.is_empty():
		return null
	var pick := randf() * total
	for index: int in ready.size():
		pick -= weights[index]
		if pick <= 0.0:
			return ready[index]
	return ready[-1]
