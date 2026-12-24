extends PlayerState
## 落下。離れたときの勢いのまま落ちる。高い所からの着地（ダメージと land）は Player が決める。


func enter(_from: StringName, _params: Dictionary) -> void:
	player.get_looks().loop(&"fall", 0.2)


func decide() -> void:
	if player.get_motor().is_grounded():
		machine.request(Player.MOVE)


func physics_update(delta: float) -> void:
	player.get_motor().drift(delta)
