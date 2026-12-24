class_name HurtVeil
extends CanvasLayer
## 被弾で画面の縁が一瞬暗くなる。HUD（UiRoot）の下に敷く。FeelDirector の子。

const SHADER := preload("res://assets/fx/hurt_veil.gdshader")
const LAYER := 0  ## UiRoot より下
const FADE := 0.45  ## 消えるまでの秒

var _level: float = 0.0
var _rect := ColorRect.new()
var _material := ShaderMaterial.new()


func _ready() -> void:
	layer = LAYER
	_material.shader = SHADER
	_rect.material = _material
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_rect)
	hide()


## 途中にもっと弱いものが来ても、今の濃さから下げない。
func play(strength: float) -> void:
	_level = maxf(_level, strength)
	_material.set_shader_parameter(&"level", _level)
	show()


func _process(delta: float) -> void:
	if not visible:
		return
	_level -= delta / FADE
	if _level <= 0.0:
		_level = 0.0
		hide()
	_material.set_shader_parameter(&"level", _level)
