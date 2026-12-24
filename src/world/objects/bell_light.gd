class_name BellLight
extends RefCounted
## 鐘の光の強さ 1 つ。灯る前は 0、灯ると 1。鳴らした瞬間だけ明るくなって、ゆっくり落ち着く。

const RISE := 0.5  ## 灯り切るまで 秒
const SETTLE := 0.7  ## 明るくなった分が、約 1/3 になる秒

var on: float = 0.0  ## 0〜1。灯り具合
var _wanted: float = 0.0
var _flare: float = 0.0


func _init(lit: bool) -> void:
	_wanted = 1.0 if lit else 0.0
	on = _wanted


## 灯す。もう灯っていれば、flare だけ明るくなる（0.5 なら 1.5 倍）。
func strike(flare: float) -> void:
	_wanted = 1.0
	_flare = flare


func advance(delta: float) -> void:
	on = move_toward(on, _wanted, delta / RISE)
	_flare *= exp(-delta / SETTLE)


## 落ち着いて、もう変わらないか。
func is_settled() -> bool:
	return on == _wanted and _flare < 0.002


func get_level() -> float:
	return on * (1.0 + _flare)
