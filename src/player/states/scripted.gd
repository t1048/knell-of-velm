extends PlayerState
## 会話・休息・演出。操作を受けず、その場に止まる。抜けるのは Player が force で行う。
## params: clip … 再生するクリップ。無ければ待機（空中にいる間は落下）。
##         to … Transform3D。そこへ歩き、着いたらその向き（−Z）へ向いて待つ。

const ARRIVED := 0.12  ## 着いたとみなす距離 m
const GIVE_UP := 4.0  ## 引っかかって着けなければ、この秒でやめる

var _clip: StringName
var _to: Transform3D
var _walking: bool = false
var _turning: bool = false
var _time: float = 0.0


func enter(_from: StringName, params: Dictionary) -> void:
	_clip = params.get("clip", &"")
	_walking = params.has("to")
	_turning = _walking
	_to = params.get("to", Transform3D.IDENTITY)
	_time = 0.0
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
	_time += delta
	if _walking:
		_walk(delta)
		return
	if _turning:
		player.turn_toward(-_to.basis.z, tuning.turn_speed, delta)
	player.get_motor().drive(Vector3.ZERO, delta)
	if _clip == &"":
		_stand()


func _stand() -> void:
	player.get_looks().loop(&"idle" if player.get_motor().is_grounded() else &"fall", 0.2)


func _walk(delta: float) -> void:
	var gap := _to.origin - player.global_position
	gap.y = 0.0
	if gap.length() <= ARRIVED or _time > GIVE_UP:
		_walking = false
		player.get_motor().drive(Vector3.ZERO, delta)
		return
	player.turn_toward(gap, tuning.turn_speed, delta)
	player.get_looks().loop(&"walk_f")
	player.get_motor().drive(gap.normalized() * tuning.walk_speed, delta)
