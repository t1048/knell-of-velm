extends PlayerState
## 会話・休息・演出。操作を受けず、その場に止まる。抜けるのは Player が force で行う。
## params: clip … 再生するクリップ。無ければ待機（空中にいる間は落下）。

var _clip: StringName


func enter(_from: StringName, params: Dictionary) -> void:
	_clip = params.get("clip", &"")
	var looks := player.get_looks()
	if _clip == &"":
		_stand()
	elif looks.is_loop(_clip):
		looks.loop(_clip)
	else:
		looks.play_once(_clip, 0.1)


func allows(_to: StringName) -> bool:
	return false


func physics_update(delta: float) -> void:
	player.get_motor().drive(Vector3.ZERO, delta)
	if _clip == &"":
		_stand()


func _stand() -> void:
	player.get_looks().loop(&"idle" if player.get_motor().is_grounded() else &"fall", 0.2)
