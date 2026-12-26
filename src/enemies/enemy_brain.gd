class_name EnemyBrain
extends Node
## 判断（combat.md 12 章）: 気づく・追う・あきらめる、攻める順番を取る、どの技を出すか。EnemyBase の子。
## どこへどう動くかは states/ の各状態。値は data/enemies.json と data/moves/<ID>.json。

const MAX_REPEAT := 2  ## 同じ技を続けてよい回数
const REACH_SHARE := 0.92  ## 技の range の上限の、この割合まで近づいてから始める
const LEVEL := 1.2  ## 技を出すのは、相手との高さの差がこれ以内のとき m
const GUARDED_TIME := 0.5  ## 相手がこれだけ続けて盾を構えていたら、崩す技を選びやすくする 秒
const PRESS_SHARE := 0.5  ## 盾を構え続ける相手には、次の技までの間をこの割合に縮める（崩す技を持つ敵）
const SEIZE_MARGIN := 0.8  ## 攻めどきを突くのは、間合いの外側からこれだけ離れた所まで m
const BARRED_TIME := 4.0  ## 相手が道の届かない所（灯鐘の部屋など）にいるまま、これだけたったら持ち場へ戻る 秒
const BARRED_RANGE := 2.8  ## 道が届かなくても、これより近ければ戦い続ける m
const CALL_DELAY := Vector2(0.25, 0.7)  ## 仲間の知らせを聞いてから気づくまでの秒

var _enemy: EnemyBase
var _known: Vector3  ## 最後に分かっている、相手の場所
var _unseen: float = 0.0  ## 続けて見えていない秒
var _barred: float = 0.0  ## 道が届かないまま、続けて過ぎた秒
var _wait: float = 0.0  ## 次に攻めるまでの秒
var _plan: MoveData  ## 順番を取った時に決めた技。順番が無ければ null
var _plan_time: float = 0.0
var _answering: bool = false  ## _plan が、連打から抜けた後の返しか
var _cooldowns: Dictionary[StringName, float] = {}
var _cut: Dictionary[StringName, bool] = {}  ## 予備動作で止められて、出せなかった技。次に出すまで残る
var _last: StringName
var _repeats: int = 0
var _call_wait: float = -1.0  ## 仲間の知らせを聞いてから気づくまでの残り。負なら聞いていない
var _caller_target: ActorBase
var _guarded: float = 0.0  ## 相手が続けて盾を構えている秒
var _was_open: bool = false  ## 前の刻みに、相手に隙があったか
var _reason: StringName  ## 何で気づいたか（確認用）

@onready var _tuning := DataDB.get_enemy_tuning()


func setup(enemy: EnemyBase) -> void:
	_enemy = enemy


func reset() -> void:
	drop_turn()
	_unseen = 0.0
	_barred = 0.0
	_wait = 0.0
	_cooldowns.clear()
	_cut.clear()
	_last = &""
	_repeats = 0
	_guarded = 0.0
	_was_open = false
	_call_wait = -1.0
	_caller_target = null
	_reason = &""


## 物理の刻みごとに 1 回、状態の判断の前に。
func think(delta: float) -> void:
	_wait = maxf(_wait - delta, 0.0)
	for id: StringName in _cooldowns:
		_cooldowns[id] = maxf(_cooldowns[id] - delta, 0.0)
	if _plan != null:
		_plan_time += delta
	if not _enemy.is_alive():
		return
	if _enemy.is_aggro():
		_follow(delta)
		_read_target(delta)
	else:
		_watch(delta)


# --- 気づく・見失う ---

## 相手に気づく。すでに戦っていれば何もしない。reason は確認用: sight・run・close・fight・call・hit・wake。
func notice(target: ActorBase, reason: StringName) -> void:
	if _enemy.is_aggro() or not _enemy.is_alive() or target == null or not target.is_alive():
		return
	var state := _enemy.get_current_state()
	_reason = reason
	_call_wait = -1.0
	_known = target.global_position
	_unseen = 0.0
	_barred = 0.0
	_enemy.get_senses().mark_seen()
	_enemy.set_target(target)
	if state.name == EnemyBase.DORMANT:
		state.machine.force(EnemyBase.WAKE)
	elif state.can_notice():
		state.machine.force(EnemyBase.ALERT)
	var director := _enemy.get_director()
	if director != null:
		director.call_allies(_enemy, target)


## 仲間が気づいた。少し遅れて気づく（全員が同時に振り向かない）。
func hear_call(target: ActorBase) -> void:
	if _call_wait < 0.0:
		_call_wait = randf_range(CALL_DELAY.x, CALL_DELAY.y)
		_caller_target = target


func get_reason() -> StringName:
	return _reason


## 最後に分かっている、相手の場所。見えている間は今の場所。
func get_known_position() -> Vector3:
	return _known


## 見失っているか（memory_time を過ぎて、居場所が分からない）。
func is_lost() -> bool:
	return _unseen > _tuning.memory_time


## 分かっている場所までの水平の距離と、正面からの角度（度）。
func get_distance() -> float:
	var gap := _known - _enemy.global_position
	return Vector2(gap.x, gap.z).length()


func get_angle() -> float:
	return rad_to_deg(_enemy.get_facing().angle_to(get_direction()))


## 相手への水平の向き。長さ 1。
func get_direction() -> Vector3:
	var gap := _known - _enemy.global_position
	gap.y = 0.0
	return gap.normalized() if gap.length_squared() > 0.0001 else _enemy.get_facing()


## 相手のことを忘れ、持ち場へ戻る。
func give_up() -> void:
	_enemy.set_target(null)
	_enemy.get_senses().reset()
	_enemy.get_current_state().machine.force(EnemyBase.RETURN)


func _watch(delta: float) -> void:
	if _call_wait >= 0.0:
		_call_wait -= delta
		if _call_wait < 0.0 and is_instance_valid(_caller_target):
			notice(_caller_target, &"call")
			return
	var player := Game.get_player()
	if player == null or not player.is_alive():
		return
	var state := _enemy.get_current_state()
	var senses := _enemy.get_senses()
	if state.name == EnemyBase.DORMANT:
		if senses.is_close(player, _enemy.get_enemy_data().wake_range):
			notice(player, &"wake")
	elif state.can_notice() and _is_near_home() and senses.watch(player, delta):
		notice(player, senses.get_reason())


func _follow(delta: float) -> void:
	var target := _enemy.get_target()
	var state := _enemy.get_current_state()
	if target == null or not target.is_alive():
		if state.can_leave():
			give_up()
		return
	_unseen = 0.0 if _enemy.get_senses().track(target, delta) else _unseen + delta
	if not is_lost():
		_known = target.global_position
	_barred = _barred + delta if _is_barred() and get_distance() > BARRED_RANGE else 0.0
	if not state.can_leave():
		return
	var data := _enemy.get_enemy_data()
	if _enemy.global_position.distance_to(_enemy.get_home().origin) > data.leash_range or _barred >= BARRED_TIME:
		give_up()
	elif _unseen >= data.lose_time and state.name != EnemyBase.SEARCH:
		state.machine.request(EnemyBase.SEARCH)


## 相手が、歩いて行けない所にいるか。寄らずに戦う種類は上書きする。
func _is_barred() -> bool:
	return _enemy.get_motor().is_barred()


## 追う限界まで離れた直後に気づき直して、境目で行き来するのを防ぐ。
func _is_near_home() -> bool:
	return _enemy.global_position.distance_to(_enemy.get_home().origin) \
			<= _enemy.get_enemy_data().leash_range * _tuning.return_notice


# --- 攻める ---

## 攻める順番を取り、出す技を決める。待つ時間が残っているか、枠が無ければ false。
func take_turn() -> bool:
	if _plan != null:
		return true
	if _wait > 0.0 or _unseen > 0.0:
		return false
	var director := _enemy.get_director()
	if director != null and not director.request_attack(_enemy):
		return false
	_plan = _draw(INF, 0.0)
	_plan_time = 0.0
	if _plan == null:
		drop_turn()
	return _plan != null


func drop_turn() -> void:
	_plan = null
	_answering = false
	var director := _enemy.get_director()
	if director != null:
		director.release_attack(_enemy)


## 出すつもりの技。順番が無ければ null。
func get_plan() -> MoveData:
	return _plan


## 順番を持ったまま、技を出せない時間が長すぎるか。
func is_turn_stale() -> bool:
	return _plan != null and _plan_time > _tuning.approach_time


## 順番を取ってから、まだ技を出せずにいる秒。
func get_plan_time() -> float:
	return _plan_time if _plan != null else 0.0


## 今の間合いで技を出せるなら始める。近すぎて予定の技が使えなければ、使える技に替える。
func try_attack() -> bool:
	if _plan == null or _unseen > 0.0:
		return false
	var distance := get_distance()
	if distance < _plan.range.x:
		var other := choose_move(distance, get_angle())
		if other != &"":
			_plan = DataDB.get_move(_enemy.actor_id, other)
			_answering = false
	var director := _enemy.get_director()
	if not _is_in_reach(_plan, distance) or director != null and not director.may_start():
		return false
	return _enemy.start_move(_plan.id)


## 距離（m）と角度（正面からの度）が合う技から、重みで抽選する。使わないなら &""。
func choose_move(distance: float, angle_deg: float) -> StringName:
	var move := _draw(distance, angle_deg)
	return move.id if move != null else &""


## 盾で防いだ直後に、盾の陰から出せる技で打ち返す。始まれば true。
func counter() -> bool:
	var ready: Array[MoveData] = []
	for id: StringName in _enemy.get_enemy_data().moves:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move != null and not move.guard.is_empty() and _cooldowns.get(id, 0.0) <= 0.0 \
				and _is_in_reach(move, get_distance()) and not (id == _last and _repeats >= MAX_REPEAT):
			ready.append(move)
	var director := _enemy.get_director()
	if ready.is_empty() or director != null and not (director.may_start() and director.request_attack(_enemy)):
		return false
	_plan = _pick(ready)
	_plan_time = 0.0
	return _enemy.start_move(_plan.id)


## 連打から抜けた後の返し（data の break_away）。in_place は、跳ばずにその場で返すとき。
## 始められれば true。届かない・間が空いていないときは、順番と技だけを持って false を返す（chase が寄って出す）。
## 順番が空いていなければ、何も持たずに false。
func answer(in_place: bool) -> bool:
	var target := _enemy.get_target()
	if target == null or not target.is_alive():
		return false
	var move := _draw_answer(in_place) if _unseen <= 0.0 else null
	var director := _enemy.get_director()
	if move == null or director != null and not director.request_attack(_enemy):
		return false
	_plan = move
	_plan_time = 0.0
	_answering = true
	if get_distance() > move.range.y or get_angle() > move.angle or absf(_known.y - _enemy.global_position.y) > LEVEL \
			or director != null and not director.may_start():
		return false
	return _enemy.start_move(move.id)


## 予定の技か、出している技が、連打から抜けた後の返しか。
func is_answering() -> bool:
	return _answering


## 今の間合いで届く技を先に、無ければ approach だけ寄って届く技を選ぶ。
## 予備動作で止められた技は、待ち時間が残っていても出し直せる（撒き損ねた火を、下がって撒く）。
## それでも使える技が 1 つも無ければ、待ち時間を見ずに選ぶ。抜けたのに返さない、を作らない。
func _draw_answer(in_place: bool) -> MoveData:
	var plan := _enemy.get_enemy_data().break_away
	var lists: Array[Array] = [plan.moves, plan.near]
	if in_place:
		lists.reverse()
	for rested: bool in [true, false]:
		for slack: float in [0.0, plan.approach]:
			for list: Array[StringName] in lists:
				var ready := _list_answers(list, slack, rested)
				if not ready.is_empty():
					return _pick(ready)
	return null


## list のうち、slack だけ寄れば届く技。rested なら、待ち時間の残る技を外す。
func _list_answers(list: Array[StringName], slack: float, rested: bool) -> Array[MoveData]:
	var found: Array[MoveData] = []
	for id: StringName in list:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move == null or not _suits_answer(id) or rested and _cooldowns.get(id, 0.0) > 0.0 and not _cut.has(id):
			continue
		if get_distance() >= move.range.x and get_distance() <= move.range.y + slack:
			found.append(move)
	return found


## 場所のせいで出せない技を外す。
func _suits_answer(_id: StringName) -> bool:
	return true


## 技が始まった。
func note_move(move: MoveData) -> void:
	_repeats = _repeats + 1 if move.id == _last else 1
	_last = move.id
	_cooldowns[move.id] = move.cooldown
	_cut.erase(move.id)
	var director := _enemy.get_director()
	if director != null:
		director.note_start()


## 技が、判定の出る前に止められた。
func note_cut(move: MoveData) -> void:
	_cut[move.id] = true


## 技が終わった。次に攻めるまでの間を決め、順番を返す。画面の外なら長く待つ。
func rest() -> void:
	var wait := _enemy.get_enemy_data().wait
	_wait = randf_range(wait.x, wait.y) * (1.0 if _is_on_screen() else _tuning.offscreen_wait)
	if _guarded >= GUARDED_TIME and _enemy.get_enemy_data().seize_chance > 0.0:
		_wait *= PRESS_SHARE
	drop_turn()


## 被弾のあと、すぐには攻めない。
func delay_attack(seconds: float) -> void:
	_wait = maxf(_wait, seconds)


func get_wait() -> float:
	return _wait


## 次を待つ間合い m。x = 内側、y = 外側。間合いを保つ種類は、順番が空いていれば自分の間合いで待つ。
func get_ring() -> Vector2:
	var keep := _enemy.get_enemy_data().keep_distance
	var director := _enemy.get_director()
	if keep.x > 0.0 and (director == null or director.has_free_turn(_enemy)):
		return keep
	return Vector2(maxf(keep.x, _tuning.wait_ring.x), maxf(keep.y, _tuning.wait_ring.y))


func _is_in_reach(move: MoveData, distance: float) -> bool:
	return distance >= move.range.x and distance <= move.range.y * REACH_SHARE and get_angle() <= move.angle \
			and absf(_known.y - _enemy.global_position.y) <= LEVEL


## distance が INF なら、間合いを問わない（近づいてから出す技を決めるとき）。
## 同じ技が続きすぎるときは、cooldown の残る技でも、別の技を選ぶ。
func _draw(distance: float, angle_deg: float) -> MoveData:
	var ready: Array[MoveData] = []
	var spare: Array[MoveData] = []
	for id: StringName in _enemy.get_enemy_data().moves:
		var move := DataDB.get_move(_enemy.actor_id, id)
		if move == null or distance != INF and (distance < move.range.x or distance > move.range.y
				or angle_deg > move.angle):
			continue
		if id == _last and _repeats >= MAX_REPEAT and _enemy.get_enemy_data().moves.size() > 1:
			continue
		spare.append(move)
		if _cooldowns.get(id, 0.0) <= 0.0:
			ready.append(move)
	if ready.is_empty() and _repeats >= MAX_REPEAT:
		ready = spare
	return _pick(ready)


## 重みで抽選する。空なら null。
func _pick(moves: Array[MoveData]) -> MoveData:
	var total := 0.0
	for move: MoveData in moves:
		total += _get_weight(move)
	var left := randf() * total
	for move: MoveData in moves:
		left -= _get_weight(move)
		if left <= 0.0:
			return move
	return null


func _get_weight(move: MoveData) -> float:
	return move.weight_guarded if move.weight_guarded >= 0.0 and _guarded >= GUARDED_TIME else move.weight_ai


## 相手の構えと隙を読む。間合いを取って待つ間に隙ができたら、seize_chance の確率で、待つのをやめて踏み込む。
func _read_target(delta: float) -> void:
	var player := _enemy.get_target() as Player
	if player == null or player.get_current_state() == null:
		return
	_guarded = _guarded + delta if player.get_current_state().is_guarding() else maxf(_guarded - delta, 0.0)
	var open := _is_open(player)
	var starts := open and not _was_open
	_was_open = open
	if starts and _enemy.get_state() in [EnemyBase.CIRCLE, EnemyBase.RECOVER] \
			and get_distance() <= _enemy.get_enemy_data().keep_distance.y + SEIZE_MARGIN \
			and randf() < _enemy.get_enemy_data().seize_chance:
		_wait = 0.0


## 振り終わり・飲んでいる・盾を崩された。
func _is_open(player: Player) -> bool:
	if player.get_state() in [Player.USE_ITEM, Player.GUARD_BREAK]:
		return true
	var move := player.get_combat().get_move()
	return move != null and not move.active.is_empty() and player.get_anim().get_time() > move.active[-1].y


func _is_on_screen() -> bool:
	var rig := Game.get_camera()
	var camera := rig.get_camera() if rig != null else null
	return camera == null or camera.is_position_in_frustum(_enemy.get_lock_point())
