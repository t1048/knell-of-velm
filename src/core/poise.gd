class_name Poise
extends Node
## 体幹（architecture.md 4.3、combat.md 3 章）。最後に減ってから regen_delay 秒後に、毎秒戻る。

signal changed(current: float, maximum: float)
signal broken

var _current: float = 0.0
var _maximum: float = 0.0
var _regen_delay: float = 0.0
var _regen_per_sec: float = 0.0
var _regen_wait: float = 0.0
var _armor: float = 0.0


func setup(maximum: float, regen_delay: float, regen_per_sec: float) -> void:
	_maximum = maxf(maximum, 0.0)
	_regen_delay = maxf(regen_delay, 0.0)
	_regen_per_sec = maxf(regen_per_sec, 0.0)
	_armor = 0.0
	restore_full()


func _physics_process(delta: float) -> void:
	if _current >= _maximum:
		return
	if _regen_wait > 0.0:
		_regen_wait -= delta
		return
	if _regen_per_sec > 0.0:
		_current = minf(_current + _regen_per_sec * delta, _maximum)
		changed.emit(_current, _maximum)


## 減らした後に 0 なら true。踏ん張りがあれば先にそちらを減らす。
## broken を出すのは 0 になった瞬間の 1 回だけ。
func damage(amount: float) -> bool:
	if amount <= 0.0 or _maximum <= 0.0:
		return false
	var absorbed := minf(amount, _armor)
	_armor -= absorbed
	var rest := amount - absorbed
	if rest <= 0.0:
		return false
	var was_up := _current > 0.0
	_current = maxf(_current - rest, 0.0)
	_regen_wait = _regen_delay
	if was_up:
		changed.emit(_current, _maximum)
		if _current <= 0.0:
			broken.emit()
	return _current <= 0.0


func restore_full() -> void:
	_current = _maximum
	_regen_wait = 0.0
	changed.emit(_current, _maximum)


## 攻撃中の踏ん張り。技の armor の区間で入れ、終わりに 0 を入れて消す。
func set_armor(bonus: float) -> void:
	_armor = maxf(bonus, 0.0)


## 残っている踏ん張り。0 より大きければ、軽い攻撃で動きを止めない。
func get_armor() -> float:
	return _armor


func get_current() -> float:
	return _current


func get_maximum() -> float:
	return _maximum
