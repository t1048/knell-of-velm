class_name Stamina
extends Node
## スタミナ（architecture.md 4.3、combat.md 3 章）。使った後しばらく止まり、毎秒戻る。

signal changed(current: float, maximum: float)
signal exhausted

@export var regen_delay: float = 0.45  ## 使った後に回復が止まる秒
@export var empty_delay: float = 0.9  ## 0 まで使い切ったときに止まる秒

var _current: float = 0.0
var _maximum: float = 0.0
var _regen_per_sec: float = 0.0
var _regen_scale: float = 1.0
var _regen_wait: float = 0.0


func setup(maximum: float, regen_per_sec: float) -> void:
	_maximum = maxf(maximum, 0.0)
	_current = _maximum
	_regen_per_sec = maxf(regen_per_sec, 0.0)
	_regen_scale = 1.0
	_regen_wait = 0.0
	changed.emit(_current, _maximum)


func _physics_process(delta: float) -> void:
	if _current >= _maximum:
		return
	if _regen_wait > 0.0:
		_regen_wait -= delta
		return
	var amount := _regen_per_sec * _regen_scale * delta
	if amount > 0.0:
		_current = minf(_current + amount, _maximum)
		changed.emit(_current, _maximum)


## 1 以上あれば行動を始められる。
func can_start() -> bool:
	return _current >= 1.0


## 足りない分は 0 で止まる（最後の一振りは必ず出る）。exhausted は 0 になった瞬間の 1 回だけ。
func spend(amount: float) -> void:
	if amount <= 0.0:
		return
	var had_some := _current > 0.0
	_current = maxf(_current - amount, 0.0)
	_regen_wait = maxf(_regen_wait, regen_delay if _current > 0.0 else empty_delay)
	if had_some:
		changed.emit(_current, _maximum)
		if _current <= 0.0:
			exhausted.emit()


## ダッシュなど、使い続ける行動。尽きたら false。
func drain(amount_per_sec: float, delta: float) -> bool:
	spend(amount_per_sec * delta)
	return _current > 0.0


## 回復の倍率。ガード中や清鐘の間に変え、終わりに 1 を入れる。
func set_regen_scale(value: float) -> void:
	_regen_scale = maxf(value, 0.0)


func get_current() -> float:
	return _current


func get_maximum() -> float:
	return _maximum
