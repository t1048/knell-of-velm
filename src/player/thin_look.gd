class_name ThinLook
extends RefCounted
## 主人公を、中を見せずに薄くする。PlayerVisual が、薄い間だけ素材を差し替える。
## 部品の transparency だけで薄くすると、体の面が手前と奥を比べずに重なり、兜と鎧の内側が見える。
## そこで、色の無い面で深さだけを先に描き、いちばん手前の面だけに色を付ける。網目で抜く方法は、描画の細かさを下げると点が目立つ。

## 描く順。ほかの透ける物（霧・水・効果。2 まで）を全部描いた後に、深さ → 色 → 清鐘の光。奥の霧と水は、体を透かして見える。
const DEPTH_ORDER := 10
const COLOR_ORDER := 11
const LIGHT_ORDER := 12

var _looks: Dictionary[BaseMaterial3D, BaseMaterial3D] = {}  ## 元の素材 → 薄い間の素材
var _depths: Dictionary[BaseMaterial3D.CullMode, BaseMaterial3D] = {}


## thin が false なら、元の素材へ戻す。
func show(parts: Array[GeometryInstance3D], thin: bool) -> void:
	for part: GeometryInstance3D in parts:
		var body := part as MeshInstance3D
		if body == null or body.mesh == null:
			continue
		for surface: int in body.mesh.get_surface_count():
			var base := body.mesh.surface_get_material(surface) as BaseMaterial3D
			if base != null:
				body.set_surface_override_material(surface, _get_look(base) if thin else null)


func _get_look(base: BaseMaterial3D) -> BaseMaterial3D:
	if not _looks.has(base):
		var look := base.duplicate() as BaseMaterial3D
		look.render_priority = COLOR_ORDER
		look.next_pass = _get_depth(base.cull_mode)
		_looks[base] = look
	return _looks[base]


## 色を付けず、深さだけを書く面。裏表の描き方は、元の素材にそろえる。
func _get_depth(cull: BaseMaterial3D.CullMode) -> BaseMaterial3D:
	if not _depths.has(cull):
		var depth := StandardMaterial3D.new()
		depth.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		depth.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		depth.albedo_color = Color(0.0, 0.0, 0.0, 0.0)
		depth.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS
		depth.disable_fog = true
		depth.cull_mode = cull
		depth.render_priority = DEPTH_ORDER
		_depths[cull] = depth
	return _depths[cull]
