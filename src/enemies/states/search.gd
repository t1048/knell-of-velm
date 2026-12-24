extends EnemyState
## 見失った。最後に見た場所で左右を見回す。見つければ追い、search_time が過ぎたら持ち場へ戻る。

const LOOK_ANGLE := 70.0  ## 見回す角度。片側の度
const LOOK_TIME := 1.1  ## 片側を見る秒

var _time: float = 0.0
var _face: Vector3


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	_face = enemy.get_facing()


func decide() -> void:
	var target := enemy.get_target()
	if target != null and not brain.is_lost():
		machine.request(EnemyBase.CHASE)
	elif _time >= tuning.search_time:
		brain.give_up()


func physics_update(delta: float) -> void:
	_time += delta
	var side := 1.0 if fmod(_time, LOOK_TIME * 2.0) < LOOK_TIME else -1.0
	motor.stand(delta, _face.rotated(Vector3.UP, deg_to_rad(LOOK_ANGLE * side)))


func can_leave() -> bool:
	return true
