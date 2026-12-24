extends EnemyState
## 死亡。体は床に残り、当たりは消える（EnemyBase）。倒れ切ったら処理を止める。戻るのは reset_to_spawn だけ。

const LINGER := 0.5  ## 倒れ切ってから処理を止めるまで 秒
const FALL_LIMIT := 6.0  ## 穴へ落ちて着かないなら、この秒で消す

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	enemy.get_anim().play_clip(&"death", 0.08)


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


## 止めるのは EnemyDirector。体の処理の途中で止めると、物理の空間から外れた体を動かしてエラーになる。
func can_rest() -> bool:
	if _time >= FALL_LIMIT:
		enemy.hide()
		return true
	return motor.is_grounded() and _time >= looks.get_length(&"death") + LINGER


func allows(_to: StringName) -> bool:
	return false


func uses_gait() -> bool:
	return false


func resists_hurt() -> bool:
	return true
