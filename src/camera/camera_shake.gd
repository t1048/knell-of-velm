class_name CameraShake
extends RefCounted
## 命中や着地の揺れ。小さな回転と平行移動だけで、移動の向きには影響しない。強さは設定 game/camera_shake を掛ける。

const SIDE_RATIO := 0.7  ## 横の揺れは縦より小さく、周期をずらす
const SIDE_RATE := 1.31

var _tuning: CameraTuning
var _strength: float = 0.0
var _seconds: float = 0.0
var _age: float = 0.0


func _init(tuning: CameraTuning) -> void:
	_tuning = tuning


## 重なったら、その瞬間に大きいほうが残る。
func start(strength: float, seconds: float) -> void:
	strength = clampf(strength, 0.0, 1.0)
	if seconds <= 0.0 or strength < _get_level():
		return
	_strength = strength
	_seconds = seconds
	_age = 0.0


## 揺れのない姿勢に掛けるずれ。
func advance(delta: float) -> Transform3D:
	var level := _get_level() * clampf(float(Settings.get_value(&"game/camera_shake")), 0.0, 1.0)
	if level <= 0.0:
		return Transform3D.IDENTITY
	var turn := _age * _tuning.shake_rate * TAU
	var up := cos(turn) * level
	var side := sin(turn * SIDE_RATE) * level * SIDE_RATIO
	_age += delta
	var angle := deg_to_rad(_tuning.shake_angle)
	return Transform3D(Basis.from_euler(Vector3(up * angle, side * angle, 0.0)),
			Vector3(side, up, 0.0) * _tuning.shake_offset)


func _get_level() -> float:
	if _age >= _seconds:
		return 0.0
	var left := 1.0 - _age / _seconds
	return _strength * left * left
