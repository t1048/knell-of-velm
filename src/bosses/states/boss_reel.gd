extends BossState
## 物に激しくぶつかった後のよろけ。崩れの動きを短く使う: 膝を着き、すぐ立ち上がる。攻撃は受けるが、致命の姿勢ではない。
## params: way … 押し戻される向き。seconds … 全部の長さ 秒。使うボスは、シーンの StateMachine に reel の名前で足す（手本 izel.tscn）。

const RISE := 0.65  ## 立ち上がる動きの長さ。崩れのクリップの終わりから 秒
const PUSH := Vector2(0.5, 0.25)  ## 距離 m と、進み切るまでの秒

var _time: float = 0.0
var _seconds: float = 1.5
var _rising: bool = false


func enter(_from: StringName, params: Dictionary) -> void:
	_time = 0.0
	_seconds = maxf(params["seconds"], RISE)
	_rising = false
	enemy.get_anim().play_clip(&"stagger", 0.06)
	motor.start_shove(params["way"], PUSH)


func decide() -> void:
	if not _rising and _time >= _seconds - RISE:
		_rising = true
		enemy.get_anim().play_clip(&"stagger", 0.2, looks.get_length(&"stagger") - RISE)
	if _time >= _seconds - TIME_EPSILON:
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


func uses_gait() -> bool:
	return false


func resists_hurt() -> bool:
	return true
