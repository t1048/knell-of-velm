extends EnemyState
## 持ち場へ歩いて戻り、着いたら体力と体幹を戻す。途中で気づき直せるのは、持ち場に近いときだけ（EnemyBrain）。
## 伏せていた敵は、戻った後は立って待つ。伏せ直すのは reset_to_spawn のとき。

const ARRIVED := 0.4
const LEVEL := 1.0  ## 高さの差がこれを超えたら、真下や真上にいても着いていない m
const GIVE_UP := 20.0  ## 引っかかって戻れなければ、この秒の後に置き直す
const UNDER_RANGE := 1.0  ## 高さだけが違う所で、行き場がないとみなす水平の距離 m
const UNDER_TIME := 2.0  ## 同じく、そこにとどまる秒。階段の途中で下を通るだけなら超えない

var _time: float = 0.0
var _under: float = 0.0  ## 持ち場の真下か真上に、続けている秒


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	_under = 0.0


func decide() -> void:
	var gap := enemy.get_home().origin - enemy.global_position
	var arrived := Vector2(gap.x, gap.z).length() <= ARRIVED and absf(gap.y) <= LEVEL
	if not arrived and (motor.is_stuck(1.0) or _under > UNDER_TIME) and _time > GIVE_UP:
		enemy.global_position = enemy.get_home().origin
		motor.reset()
		enemy.reset_physics_interpolation()
		arrived = true
	if arrived:
		enemy.heal_full()
		var next := enemy.get_rest_state()
		machine.request(EnemyBase.IDLE if next == EnemyBase.DORMANT else next)


func physics_update(delta: float) -> void:
	_time += delta
	var gap := enemy.get_home().origin - enemy.global_position
	var beside := Vector2(gap.x, gap.z).length() <= UNDER_RANGE and absf(gap.y) > LEVEL
	_under = _under + delta if beside else 0.0
	motor.go_to(enemy.get_home().origin, get_walk_speed(), delta)


func can_notice() -> bool:
	return true
