class_name BossActState
extends BossState
## 演出の動き（登場・段階の変わり目）。攻撃を受けず、動かない。
## params: clip … クリップ。blend … つなぎの秒。from … 始める秒。wait … true なら、終わりの姿勢で次の指示を待つ。

var _clip: StringName
var _wait: bool = false
var _over: bool = false


func enter(_from: StringName, params: Dictionary) -> void:
	_clip = params["clip"]
	_wait = params.get("wait", false)
	_over = false
	enemy.get_anim().play_clip(_clip, params.get("blend", 0.1), params.get("from", 0.0))


func decide() -> void:
	if not _over and enemy.get_anim().get_time() >= looks.get_length(_clip) - TIME_EPSILON:
		finish()


func physics_update(delta: float) -> void:
	motor.stand(delta)


func allows(_to: StringName) -> bool:
	return false


func uses_gait() -> bool:
	return false


func resists_hurt() -> bool:
	return true


## 終わる。飛ばしたときは途中で呼ばれる。
func finish() -> void:
	if _over:
		return
	_over = true
	boss.act_finished.emit()
	if not _wait and machine.get_current() == name:
		resume()
