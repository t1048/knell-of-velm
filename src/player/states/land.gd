extends PlayerState
## 高い所からの着地。クリップが終わるまで動けない。

var _left: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_left = player.get_looks().get_length(&"land")
	player.get_looks().play_once(&"land", 0.05)


func decide() -> void:
	machine.request(Player.MOVE)


func allows(_to: StringName) -> bool:
	return _left <= 0.0001  # 刻みを足した誤差で 1 刻み延びないようにする


func physics_update(delta: float) -> void:
	_left -= delta
	player.get_motor().drive(Vector3.ZERO, delta)
