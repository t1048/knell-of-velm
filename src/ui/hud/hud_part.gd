class_name HudPart
extends Control
## HUD の部品の親。濃さだけを受け持つ（docs/design/ui.md 5.3）。値が変わったら bump() で、しばらく濃くする。

const RISE := 0.10  ## 濃くなる秒
const FALL := 0.8  ## 薄くなる秒
const GONE := 0.2  ## 演出や死亡で消す秒
const HOLD := 2.5  ## 値が変わってから濃いままの秒

var _hold: float = 0.0
var _drawn: Array = []  ## 最後に描いたときの _get_look


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate.a = 0.0


func bump(seconds: float = HOLD) -> void:
	_hold = maxf(_hold, seconds)


## 毎フレーム、Hud が呼ぶ。level は今の状態での濃さ。hidden_now なら、値が変わっていても消す。
func fade(level: float, hidden_now: bool, delta: float) -> void:
	_hold = maxf(_hold - delta, 0.0)
	var wanted := 0.0 if hidden_now else 1.0 if _hold > 0.0 else level
	modulate.a = move_toward(modulate.a, wanted, delta / (RISE if wanted > modulate.a else GONE if hidden_now else FALL))
	visible = modulate.a > 0.0
	if not visible:
		return
	var look := _get_look() + [UiStyle.text_scale, get_window().size]
	if look != _drawn:
		_drawn = look
		queue_redraw()


## 絵を決める値の全部。前のフレームと同じなら描き直さない。_draw で使う値を足したら、ここにも足す。
func _get_look() -> Array:
	return []
