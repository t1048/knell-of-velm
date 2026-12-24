class_name FireLight
extends OmniLight3D
## 火の光 1 つ（提灯・火の玉・火だまり）。明るさは strength に書く。実際に灯すかは FireLights が決める。

const GROUP := &"fire_light"
const FIRE := Color("#FF9440")  ## 提灯の火（art.md 1 章）

var strength: float = 0.0
var casts: bool = false  ## 近ければ影を落としてよいか（提灯だけ）
var share: float = 0.0  ## 灯っている割合 0〜1。FireLights が動かす


func _init() -> void:
	light_color = FIRE
	light_energy = 0.0
	shadow_enabled = false
	visible = false
	add_to_group(GROUP)


func apply(delta: float, wanted: bool, seconds: float) -> void:
	share = move_toward(share, 1.0 if wanted else 0.0, delta / seconds)
	light_energy = strength * share
	visible = light_energy > 0.01
