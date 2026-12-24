class_name Pendulum
extends RefCounted
## 吊った物の揺れ（鐘・舌・綱・丸太）。角度は度。だんだん弱まり、rest の角度で止まる。

const STILL := 0.02  ## 角度と速さがこれ未満なら、止まったとみなす

var angle: float = 0.0
var speed: float = 0.0  ## 度/秒

var _rate: float
var _fade: float


## period は 1 往復の秒、fade は 1 秒あたりの弱まり（1 なら、1 秒で振れ幅が約 1/3 になる）。
func _init(period: float, fade: float) -> void:
	_rate = TAU / period
	_fade = fade


## 正の向きへ打つ。揺れている途中でも、振れ幅は swing 度を超えない。
func kick(swing: float) -> void:
	speed = swing * _rate * sqrt(maxf(1.0 - pow(angle / swing, 2.0), 0.0))


## 手で動かされている。離れた後は、このときの勢いで揺れ続ける。
func carry(to: float, delta: float) -> void:
	speed = (to - angle) / delta
	angle = to


func swing_free(delta: float, rest: float = 0.0) -> void:
	speed -= (_rate * _rate * (angle - rest) + 2.0 * _fade * speed) * delta
	angle += speed * delta
	if absf(angle - rest) < STILL and absf(speed) < STILL:
		angle = rest
		speed = 0.0
