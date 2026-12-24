class_name CameraSpring
extends RefCounted
## 目標へ行き過ぎずに追いつく値（臨界減衰のばね）。速さがつながるので、急に動いたり止まったりしない。
## 動く目標には「目標の速さ × time」だけ遅れる。描画の fps が変わっても動きはほぼ同じ。

const SETTLE := 2.37  ## 95% まで追いつくのにかかる時間 ÷ time
const AROUND := deg_to_rad(150.0)  ## 目標がほぼ真後ろのときは、今回っている向きのまま回る

var value: float = 0.0
var velocity: float = 0.0


func jump(to: float) -> void:
	value = to
	velocity = 0.0


func follow(target: float, time: float, delta: float, max_speed: float = INF) -> void:
	if time <= 0.0:
		jump(target)
		return
	var rate := 2.0 / time
	var gap := clampf(value - target, -max_speed * time, max_speed * time)
	var aim := value - gap
	var push := (velocity + rate * gap) * delta
	var decay := exp(-rate * delta)
	velocity = (velocity - rate * push) * decay
	value = aim + (gap + push) * decay


## 遅れの上限 reach を超えない。
func follow_within(target: float, time: float, reach: float, delta: float) -> void:
	follow(target, time, delta)
	value = clampf(value, target - reach, target + reach)


## ラジアン。近いほうへ回る。
func follow_angle(target: float, time: float, delta: float, max_speed: float = INF) -> void:
	var gap := angle_difference(value, target)
	if absf(gap) > AROUND and velocity * gap < 0.0:
		gap += TAU * signf(velocity)
	follow(value + gap, time, delta, max_speed)
	value = wrapf(value, -PI, PI)
