extends PlayerState
## 物を使う: （物が答えた点を歩いて回る →）立つ位置へ寄る → 手を合わせる動き → （ひざまずいて待つ → 立ち上がる）。combat.md 5 章、architecture.md 4.7。
## 何をするかは物の InteractData、いつ知らせるかはクリップの events の "use"。それより前に中断されたら、物へは知らせない。
## 立つ位置に着けない・物が消えた・操作が来ないなどのどの場合も、時間か入力で必ず move へ戻る。
## params: target … Interactable。stand … Transform3D（立つ所。−Z が体の向き）。

enum Phase { COME, ALIGN, ACT, HOLD, LEAVE }

const TIME_EPSILON := 0.0001
const BLEND := 0.12
const CLOSE := 0.004  ## 着いたとみなす距離 m
const FACED := 0.01  ## 向き終えたとみなす角度（ラジアン）
const STALL_TICKS := 4  ## 物に当たって、これだけ進めなければ、そこを着いた所とする
const PASSED := 0.15  ## 回る途中の点に着いたとみなす距離 m
const COME_LIMIT := 3.0  ## 途中の 1 点へ着けなければ、やめる 秒
const HOLD_MIN := 0.5  ## ひざまずいてから、操作で立てるまでの秒

var _target: Interactable
var _data: InteractData
var _stand: Transform3D
var _way: Array[Vector3] = []  ## 立つ位置へ寄る前に、歩いて通る点の残り
var _phase := Phase.ALIGN
var _time: float = 0.0  ## 今の段階に入ってからの秒
var _length: float = 0.0
var _left: float = INF  ## 立つ位置までの、前の刻みの距離
var _stall: int = 0
var _begun: bool = false
var _used: bool = false
var _mask: int = 0


func enter(_from: StringName, params: Dictionary) -> void:
	_target = params["target"]
	_stand = params["stand"]
	_data = _target.get_action()
	_begun = false
	_used = false
	_mask = player.collision_mask
	player.get_anim().action_event.connect(_on_action_event)
	_way = _target.get_way(player)
	if _way.is_empty():
		_begin_align()
	else:
		_phase = Phase.COME
		_time = 0.0


func exit(_to: StringName) -> void:
	player.collision_mask = _mask
	player.get_anim().action_event.disconnect(_on_action_event)
	player.get_motor().set_nudge(Vector3.ZERO)
	player.get_looks().show_weapons(true)
	if _begun and is_instance_valid(_target):
		_target.end_use(_used)
	_target = null


func decide() -> void:
	match _phase:
		Phase.COME:
			if not player.try_dodge() and (not is_instance_valid(_target) or _time >= COME_LIMIT):
				machine.force(Player.MOVE)
		Phase.ALIGN:
			if not is_instance_valid(_target) or _time >= tuning.interact_limit:
				machine.force(Player.MOVE)
		Phase.ACT:
			if _is_over():
				_go_on()
			elif _is_free():
				_leave_early()
		Phase.HOLD:
			if _time >= HOLD_MIN and (player.get_wish() != Vector3.ZERO
					or player.get_input().peek_intent() != PlayerInput.Intent.NONE):
				player.get_input().clear_buffer()
				stand_up()
		Phase.LEAVE:
			if _is_over():
				machine.force(Player.MOVE)


func allows(to: StringName) -> bool:
	return to == Player.FALL or _is_free() or _phase == Phase.COME and to == Player.DODGE


func physics_update(delta: float) -> void:
	_time += delta
	if _phase == Phase.COME:
		_come(delta)
	elif _phase == Phase.ALIGN:
		_align(delta)
	else:
		player.get_motor().drive(Vector3.ZERO, delta)
	if _phase == Phase.ACT and is_instance_valid(_target) and _data.clip != &"":
		# 体の時計はこの後に進む。物も同じ時刻の形にする。
		_target.advance_use(minf(player.get_anim().get_time() + delta, _length))


func is_untouchable() -> bool:
	return _used and _data.safe


func is_kneeling() -> bool:
	return _phase == Phase.HOLD


func stand_up() -> void:
	if _phase == Phase.HOLD:
		_play_last()


# --- 寄る ---

## 途中の点を順に歩く。まだ使い始めていないので、攻撃も受けるし、ほかの体にも当たる。
func _come(delta: float) -> void:
	var gap := _way[0] - player.global_position
	gap.y = 0.0
	if gap.length() <= PASSED:
		_way.pop_front()
		_time = 0.0
		if _way.is_empty():
			_arrive(delta)
			return
		gap = _way[0] - player.global_position
		gap.y = 0.0
	player.turn_toward(gap, tuning.turn_speed, delta)
	player.get_motor().drive(gap.normalized() * tuning.walk_speed, delta)
	player.get_looks().loop_stride(&"walk_f", player.get_move_speed())


## 打つ所のそばへ来た。ここからは、始めからそばで使ったのと同じ。
func _arrive(delta: float) -> void:
	player.get_motor().drive(Vector3.ZERO, delta)
	if not is_instance_valid(_target) or not _target.can_interact(player):
		machine.force(Player.MOVE)
		return
	_data = _target.get_action()
	_stand = _target.get_stands(player)[0]
	_begin_align()


func _begin_align() -> void:
	_phase = Phase.ALIGN
	_time = 0.0
	_left = INF
	_stall = 0
	player.collision_mask &= ~BodyProbe.ACTOR_MASK  # ほかの体に押されて、手が物から離れないように


func _align(delta: float) -> void:
	var gap := _stand.origin - player.global_position
	gap.y = 0.0
	var left := gap.length()
	var facing := -_stand.basis.z
	player.turn_toward(facing, tuning.turn_speed, delta)
	_stall = _stall + 1 if _left - left < 0.001 else 0
	_left = left
	var there := left <= CLOSE or _stall >= STALL_TICKS and left <= tuning.interact_slack
	if there and player.get_facing().angle_to(facing) < FACED:
		player.get_motor().push(Vector3.ZERO, delta)
		_start(gap)
		return
	var speed := minf(tuning.interact_speed, left / delta)
	player.get_motor().push(gap.normalized() * speed, delta)
	if left > tuning.interact_slack:
		player.get_looks().loop_stride(&"walk_f", speed)
	else:
		player.get_looks().loop(&"idle")


## gap は、体が物に当たって届かなかった分。見た目だけで埋める。
func _start(gap: Vector3) -> void:
	_phase = Phase.ACT
	_time = 0.0
	_begun = true
	_target.begin_use(player)
	if _data.clip == &"":
		_length = 0.0
		_use()
		return
	_length = player.get_looks().get_length(_data.clip)
	player.get_motor().set_nudge(gap + Vector3.UP * _data.raise)
	player.get_looks().show_weapons(_data.weapons)
	player.get_looks().play_once(_data.clip, BLEND)


# --- 使う ---

func _on_action_event(event_name: StringName, value: String) -> void:
	if _phase == Phase.ACT and event_name == &"use" and value == String(_data.use):
		_use()


func _use() -> void:
	if _used or not is_instance_valid(_target) or not _target.can_interact(player):
		return
	_used = true
	_target.interact(player)


func _is_over() -> bool:
	return _data.clip == &"" or player.get_anim().get_time() >= _length - TIME_EPSILON


func _is_free() -> bool:
	return _phase == Phase.ACT and _data.clip != &"" and player.get_anim().get_time() >= _data.free_at - TIME_EPSILON


## 手が離れた後は、最後まで見ずに動ける。
func _leave_early() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	if player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func _go_on() -> void:
	_time = 0.0
	if _data.hold != &"":
		_phase = Phase.HOLD
		player.get_looks().loop(_data.hold, 0.1)
	else:
		_play_last()


func _play_last() -> void:
	if _data.after == &"":
		machine.force(Player.MOVE)
		return
	_phase = Phase.LEAVE
	_time = 0.0
	_length = player.get_looks().get_length(_data.after)
	player.get_looks().play_once(_data.after, 0.1)
