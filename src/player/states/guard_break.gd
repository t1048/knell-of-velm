extends PlayerState
## 盾を崩された（combat.md 7 章）。クリップが終わるまで何もできない。攻撃を受ければ hurt へ移る。
## params: hit … HitData。

const TIME_EPSILON := 0.0001

var _left: float = 0.0


func enter(_from: StringName, params: Dictionary) -> void:
	_left = player.get_looks().get_length(&"guard_break")
	player.get_looks().play_once(&"guard_break", 0.05)
	player.get_motor().start_shove((params["hit"] as HitData).direction, tuning.guard_break_push)


## 終わる少し前に押した行動は、終わった瞬間に出る。
func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack():
		return
	machine.request(Player.MOVE)


func allows(_to: StringName) -> bool:
	return _left <= TIME_EPSILON


func physics_update(delta: float) -> void:
	_left -= delta
	player.get_motor().shove(delta)
