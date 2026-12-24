extends EnemyState
## 致命に耐えて倒れている。critical_down 秒の後に起き上がり、相手を追う。
## 倒れている間も起き上がる間も攻撃は当たり、当てられるとひるんで立つ（combat.md 7 章）。

const LOW := 0.45  ## ロックオンの印の高さ。身長に対する割合
const TURN_FROM := 0.5  ## 起き上がるクリップの、この割合から向き直る
const BLEND := 0.2
const CALM := 0.5  ## 起き上がってから、次に攻めるまでの最短 秒

var _time: float = 0.0
var _rising: bool = false
var _clip: StringName
var _lock_height: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	_rising = false
	_clip = &"rise" if looks.has_clip(&"rise") else &"wake"
	_lock_height = enemy.lock_height
	enemy.lock_height = data.height * LOW


func exit(_to: StringName) -> void:
	enemy.lock_height = _lock_height


func decide() -> void:
	if not _rising and _time >= tuning.critical_down - TIME_EPSILON:
		_rising = true
		_time = 0.0
		enemy.lock_height = _lock_height
		enemy.get_anim().play_clip(_clip, BLEND)
	elif _rising and _time >= looks.get_length(_clip) - TIME_EPSILON:
		brain.delay_attack(CALM)
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	var turning := _rising and _time >= looks.get_length(_clip) * TURN_FROM and enemy.is_aggro()
	motor.stand(delta, brain.get_direction() if turning else Vector3.ZERO)


func uses_gait() -> bool:
	return false
