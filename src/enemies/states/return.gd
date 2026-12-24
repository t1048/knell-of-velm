extends EnemyState
## 持ち場へ歩いて戻り、着いたら体力と体幹を戻す。途中で気づき直せるのは、持ち場に近いときだけ（EnemyBrain）。
## 伏せていた敵は、戻った後は立って待つ。伏せ直すのは reset_to_spawn のとき。

const ARRIVED := 0.4
const GIVE_UP := 20.0  ## 引っかかって戻れなければ、この秒の後に置き直す

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0


func decide() -> void:
	var gap := enemy.get_home().origin - enemy.global_position
	var arrived := Vector2(gap.x, gap.z).length() <= ARRIVED
	if not arrived and motor.is_stuck(1.0) and _time > GIVE_UP:
		enemy.global_position = enemy.get_home().origin
		enemy.reset_physics_interpolation()
		arrived = true
	if arrived:
		enemy.heal_full()
		var next := enemy.get_rest_state()
		machine.request(EnemyBase.IDLE if next == EnemyBase.DORMANT else next)


func physics_update(delta: float) -> void:
	_time += delta
	motor.go_to(enemy.get_home().origin, get_walk_speed(), delta)


func can_notice() -> bool:
	return true
