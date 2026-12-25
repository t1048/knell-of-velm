class_name OldrenLook
extends RefCounted
## 沈王の見た目の変わる所: 頭の弔い布がほどけて落ちる（1 段階目 → 2 段階目）、胸の鐘の舌の青白い光。
## 骨と面の名前は characters-notes.md 19 章。布の骨は、クリップが位置と大きさを持たないので、再生中でも書ける。

const SHROUD := "Shroud"  ## 1 段階目の頭（弔い布）
const BARE := "Bare"  ## 2 段階目の頭
const TONGUE := "oldren_tongue"  ## 胸の舌の素材
const PALE := Color("#A9E4F0")  ## 鳴った鐘と同じ色
const ENERGY := 3.4
const DULL := Color(0.45, 0.45, 0.45)  ## 光る間の、元の色の濃さ
const SLIDE: Array[float] = [0.0, 0.40, 0.29, 0.15]  ## 帯（骨 Wrap0〜3）が、王冠の輪の中へ滑り落ちる m
const VEIL := &"Veil_1"  ## 胸へ垂れた端
const VEIL_FALL := 2.6
const SETTLE := 0.8  ## 鳴った時の明るさが落ち着く秒
const DIM := 0.3  ## 防げない技の合図の間の明るさ。赤橙と混ざらないように

var _skeleton: Skeleton3D
var _shroud: Node3D
var _bare: Node3D
var _tongues: Array[BaseMaterial3D] = []
var _wrap := Vector3.ZERO  ## x = ほどけ具合 0〜1、y = 目標、z = 1 秒あたり
var _light := Vector3.ZERO  ## x = 光 0〜1、y = 目標、z = 1 秒あたり
var _dim: float = 1.0
var _flare: float = 0.0
var _breath: float = 0.0


func setup(anim: AnimDriver) -> void:
	if _skeleton != null:
		return
	_skeleton = anim.get_skeleton()
	_shroud = anim.find_child(SHROUD, true, false) as Node3D
	_bare = anim.find_child(BARE, true, false) as Node3D
	for node: Node in anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for surface: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
			if base == null:
				continue
			if base.resource_name == "oldren_void":
				base.set_meta(&"flat_ok", "顔を見せないための兜の中の暗がり（vision 6 章）")
				continue
			if base.resource_name != TONGUE:
				continue
			var own := base.duplicate() as BaseMaterial3D  # 始めから光れる形にしておく（光った瞬間に、描き方の用意で止まらない）
			own.emission_enabled = true
			own.emission_texture = base.albedo_texture
			own.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			own.emission = PALE
			own.emission_energy_multiplier = 0.0
			mesh.set_surface_override_material(surface, own)
			_tongues.append(own)
	if _shroud == null or _bare == null or _tongues.is_empty():
		push_error("OldrenLook: 頭か、胸の舌が無い")


## すぐにその姿にする。unwrapped は布が無い、lit は胸が光っている。
func put(unwrapped: bool, lit: bool) -> void:
	_wrap = Vector3.RIGHT if unwrapped else Vector3.ZERO
	_wrap.y = _wrap.x
	_light = Vector3.RIGHT if lit else Vector3.ZERO
	_light.y = _light.x
	_dim = 1.0
	_flare = 0.0
	_show_wrap()
	_show_light()


func unwrap(share: float, seconds: float) -> void:
	_wrap.y = share
	_wrap.z = 1.0 / maxf(seconds, 0.01)


func light(share: float, seconds: float) -> void:
	_light.y = share
	_light.z = 1.0 / maxf(seconds, 0.01)


## 大鐘が鳴った。胸の舌も一緒に明るくなる。
func ring() -> void:
	_flare = 1.0


func get_light() -> float:
	return _light.x


func is_unwrapped() -> bool:
	return _wrap.x >= 1.0


## 刻みごと。beat は光が息をする秒。warns の間は暗くする。
func advance(delta: float, beat: float, warns: bool) -> void:
	if _wrap.x != _wrap.y:
		_wrap.x = move_toward(_wrap.x, _wrap.y, _wrap.z * delta)
		_show_wrap()
	if _light.x == 0.0 and _light.y == 0.0:
		return
	_light.x = move_toward(_light.x, _light.y, _light.z * delta)
	_dim = move_toward(_dim, DIM if warns else 1.0, 4.0 * delta)
	_flare *= exp(-delta / SETTLE)
	_breath = fposmod(_breath + delta / beat, 1.0)
	_show_light()


func _show_light() -> void:
	var level := _light.x * (0.86 + 0.14 * cos(_breath * TAU)) * _dim
	for own: BaseMaterial3D in _tongues:
		own.emission_energy_multiplier = ENERGY * (level * level + 0.6 * _flare * _light.x)
		own.albedo_color = Color.WHITE.lerp(DULL, clampf(level, 0.0, 1.0))


## 巻いた帯は下から先にゆるみ、王冠の輪の中へ滑り落ちる。胸へ垂れた端は床まで落ちる。
func _show_wrap() -> void:
	var share := _wrap.x
	for index: int in SLIDE.size():
		var loose := clampf(share * 2.6 - 0.35 * maxf(0.0, 3 - index), 0.0, 1.0)
		var wide := 1.0 + 0.62 * smoothstep(0.0, 0.7, loose)
		var flat := 1.0 - 0.45 * loose
		if index == 0:  # 下に張った布は、ほどけ始めたら消す
			wide = 1.0 if share <= 0.0 else 0.01
			flat = wide
		var down := SLIDE[index] * loose * loose + 0.55 * smoothstep(0.75, 1.0, share) * signf(index)
		_drop(StringName("Wrap%d" % index), down, Vector3(wide, flat, wide))
	_drop(VEIL, VEIL_FALL * pow(clampf((share - 0.2) / 0.8, 0.0, 1.0), 2.0), Vector3.ONE)
	_shroud.visible = share < 1.0
	_bare.visible = share > 0.0


func _drop(bone_name: StringName, down: float, size: Vector3) -> void:
	var bone := _skeleton.find_bone(bone_name)
	_skeleton.set_bone_pose_scale(bone, size)
	_skeleton.set_bone_pose_position(bone, _skeleton.get_bone_rest(bone).origin + Vector3.DOWN * down)
