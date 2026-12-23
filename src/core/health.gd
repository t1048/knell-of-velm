class_name Health
extends Node
## 体力（architecture.md 4.3）。0 になった後は damage と heal を受けない。戻すのは setup。

signal changed(current: float, maximum: float)
signal depleted

var _current: float = 0.0
var _maximum: float = 0.0


## current が負なら満タン。
func setup(maximum: float, current: float = -1.0) -> void:
	_maximum = maxf(maximum, 0.0)
	_current = _maximum if current < 0.0 else minf(current, _maximum)
	changed.emit(_current, _maximum)


## 実際に減った量を返す。
func damage(amount: float) -> float:
	if amount <= 0.0 or _current <= 0.0:
		return 0.0
	var dealt := minf(amount, _current)
	_current -= dealt
	changed.emit(_current, _maximum)
	if _current <= 0.0:
		depleted.emit()
	return dealt


func heal(amount: float) -> void:
	if amount <= 0.0 or _current <= 0.0 or _current >= _maximum:
		return
	_current = minf(_current + amount, _maximum)
	changed.emit(_current, _maximum)


func get_current() -> float:
	return _current


func get_maximum() -> float:
	return _maximum
