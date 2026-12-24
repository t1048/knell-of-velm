class_name FireLight
extends OmniLight3D
## 火の光 1 つ（提灯・火の玉・火だまり）。明るさは strength に書く。実際に灯すかは FireLights が決める。

const GROUP := &"fire_light"
const FIRE := Color("#FF9440")  ## 提灯の火（art.md 1 章）
const HOLDER_LAYER := 1 << 18  ## 灯の持ち主を描く層（19）。ここだけに置いた体は、火の光の影を落とさない
const SHELL_LAYER := 1 << 17  ## 床と屋根を描く層（18。build_level.gd が付ける）。灯の影には描かない。影は 6 面を描くので、屋根まで数えると三角形が 20 万増える

var strength: float = 0.0
var casts: bool = false  ## 近ければ影を落としてよいか（提灯だけ）
var share: float = 0.0  ## 灯っている割合 0〜1。FireLights が動かす


func _init() -> void:
	light_color = FIRE
	light_energy = 0.0
	shadow_enabled = false
	shadow_caster_mask = ~(HOLDER_LAYER | SHELL_LAYER) & 0xFFFFF  # 灯は提灯の中にある。持ち主の影を数えると、光がほとんど外へ出ない
	visible = false
	add_to_group(GROUP)


func apply(delta: float, wanted: bool, seconds: float) -> void:
	share = move_toward(share, 1.0 if wanted else 0.0, delta / seconds)
	light_energy = strength * share
	visible = light_energy > 0.01
