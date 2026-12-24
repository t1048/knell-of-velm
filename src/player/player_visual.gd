class_name PlayerVisual
extends Node
## 主人公の見た目: クリップの速さ合わせ、斜め移動のひねり、上半身の重ね（盾の構え・飲む・持ち替え）、武器・盾・小瓶。Player の子。
## 再生そのものは AnimDriver。

const WEAPON_PATH := "res://assets/characters/weapons/%s.glb"
const SHIELD := &"keeper_shield"
const HANDS: Array[StringName] = [&"WeaponR", &"WeaponL"]
const VIAL := preload("res://assets/characters/player/clear_vial.glb")
const AURA := "res://assets/fx/clear_aura.gdshader"
const WARM_FRAMES := 3  ## 現れてすぐ、暗転の間に薄い描き方を 1 度使っておくフレームの数。初めて薄くなる瞬間に、描き方の用意で止まらない
const WARM_CLEAR := 0.004  ## その間の透け具合。目には見えない
const LIGHT_LAYER := 0b10  ## 主人公だけを照らす光 HeroLight が当たる、見た目の層 2（art.md 2 章）
const RATE_MIN := 0.35  ## 走り出しで足が止まって見えないようにする、再生の速さの下限
const RATE_MAX := 1.3
const TWIST_MAX := 45.0  ## 見た目だけを進む向きへひねる角度の上限 度
const TWIST_SPEED := 540.0  ## 度/秒

var _anim: AnimDriver
var _clips: Dictionary = {}
var _weapon: StringName
var _base_yaw: float = 0.0  ## AnimDriver.setup が入れた向き
var _twist: float = 0.0
var _wanted_twist: float = 0.0
var _parts: Array[GeometryInstance3D] = []  ## 体・武器・盾の、今ある全部
var _clear: float = 0.0  ## 透け具合。0 = ふつう
var _thin := ThinLook.new()
var _warm_up: int = WARM_FRAMES
var _aura: float = 0.0  ## 清鐘の光 0〜1
var _aura_body := ShaderMaterial.new()
var _aura_blade := ShaderMaterial.new()
var _overlay: StringName  ## 上半身に 1 回だけ重ねている動き


func setup(anim: AnimDriver, character: StringName) -> void:
	_anim = anim
	_clips = DataDB.get_clips(character)
	_anim.setup(character)
	_base_yaw = _anim.rotation.y
	_anim.attach_weapon(&"WeaponL", load(WEAPON_PATH % SHIELD) as PackedScene)
	_aura_body.shader = load(AURA)
	_aura_blade.shader = _aura_body.shader
	_aura_blade.set_shader_parameter(&"blade", 1.0)
	_add_vial()
	_collect_parts()


## 瞬間移動の後。
func reset() -> void:
	_twist = 0.0
	_wanted_twist = 0.0
	stop_overlay()
	show_vial(false)
	show_weapons(true)
	_anim.rotation.y = _base_yaw


## 体が動いた後に、物理の刻みごとに 1 回。
func update(delta: float) -> void:
	_twist = move_toward(_twist, _wanted_twist, TWIST_SPEED * delta)
	_anim.rotation.y = _base_yaw + deg_to_rad(_twist)


## 判定や盾の向き（体の向き）は変えず、見た目だけをひねる。度。左が正。
func set_twist(degrees: float) -> void:
	_wanted_twist = clampf(degrees, -TWIST_MAX, TWIST_MAX)


func show_weapon(id: StringName) -> void:
	if id == _weapon:
		return
	_weapon = id
	_anim.attach_weapon(&"WeaponR", load(WEAPON_PATH % id) as PackedScene if has_model(id) else null)
	_collect_parts()


## 持ち替える相手を裏で読み始める。替わる瞬間に引っかからないようにする。
func prepare_weapon(id: StringName) -> void:
	if has_model(id):
		ResourceLoader.load_threaded_request(WEAPON_PATH % id)


func has_model(id: StringName) -> bool:
	return ResourceLoader.exists(WEAPON_PATH % id)


func has_clip(clip: StringName) -> bool:
	return _anim.has_clip(clip)


## 剣と盾を見せるか（大鐘の綱を両手で引く間は隠す）。
func show_weapons(shown: bool) -> void:
	for hand: StringName in HANDS:
		var holder := _anim.get_skeleton().get_node_or_null(NodePath(hand)) as Node3D
		if holder != null:
			holder.visible = shown


## 剣と同じ手の指で持つ、澄み水の小瓶。
func show_vial(shown: bool) -> void:
	(_anim.get_skeleton().get_node(^"Vial") as Node3D).visible = shown


func _add_vial() -> void:
	var holder := BoneAttachment3D.new()
	holder.name = "Vial"
	holder.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # 武器と同じ（AnimDriver.attach_weapon）
	_anim.get_skeleton().add_child(holder)
	holder.bone_name = &"WeaponR"
	holder.add_child(VIAL.instantiate())
	holder.visible = false


## 0 = ふつう、1 = 見えない。カメラが近すぎるときに、毎フレーム呼んでよい。薄くても、体の中や奥の面は見せない（ThinLook）。
func set_transparency(clear: float) -> void:
	if _warm_up > 0:
		_warm_up -= 1
		clear = maxf(clear, WARM_CLEAR)
	if clear == _clear:
		return
	var toggled := (clear > 0.0) != (_clear > 0.0)
	_clear = clear
	for part: GeometryInstance3D in _parts:
		part.transparency = clear
	if toggled:
		_show_thin()


func _show_thin() -> void:
	_thin.show(_parts, _clear > 0.0)
	for material: ShaderMaterial in [_aura_body, _aura_blade]:
		material.render_priority = ThinLook.LIGHT_ORDER if _clear > 0.0 else 0


## 清鐘の光。0 = 無し、1 = いっぱい。体と盾は輪郭だけ、手の剣は刃も光る。
func set_aura(level: float) -> void:
	if level == _aura:
		return
	var toggled := (level > 0.0) != (_aura > 0.0)
	_aura = level
	for material: ShaderMaterial in [_aura_body, _aura_blade]:
		material.set_shader_parameter(&"level", level)
	if toggled:
		_show_aura()


func _show_aura() -> void:
	var sword := _anim.get_skeleton().get_node_or_null(NodePath(HANDS[0]))
	for part: GeometryInstance3D in _parts:
		var material := _aura_blade if sword != null and sword.is_ancestor_of(part) else _aura_body
		part.material_overlay = material if _aura > 0.0 else null


## 見た目の部品を集め直す。付け替えるたびに呼ぶ。ふだんの層に加えて HeroLight の層にも載せ、透け具合をそろえる。
func _collect_parts() -> void:
	_parts.assign(_anim.find_children("*", "GeometryInstance3D", true, false))
	for part: GeometryInstance3D in _parts:
		if part is MeshInstance3D:
			part.layers |= LIGHT_LAYER
		part.transparency = _clear
	if _clear > 0.0:
		_show_thin()
	_show_aura()


## 移動の動き。speed は体の速さ m/s で、足の運びをそれに合わせる。
func loop_stride(clip: StringName, speed: float) -> void:
	var natural: float = _clips.get(clip, {}).get("speed", 0.0)
	_anim.play_loop(clip, clampf(speed / natural, RATE_MIN, RATE_MAX) if natural > 0.0 else 1.0)


func loop(clip: StringName, blend: float = 0.15) -> void:
	_anim.play_loop(clip, 1.0, blend)


func play_once(clip: StringName, blend: float = 0.08) -> void:
	_anim.play_clip(clip, blend)


## 歩きながらの動き（飲む・持ち替え）を、上半身へ 1 回重ねる。盾の構えより優先する。
func play_overlay(clip: StringName) -> void:
	_overlay = clip
	_anim.play_upper_body(clip)


func stop_overlay() -> void:
	_overlay = &""


## 上半身だけの盾の構え。刻みごとに呼ばれ、重ねている動きがあればそちらを続ける。
func show_guard(up: bool) -> void:
	if _overlay != &"":
		_anim.set_upper_body(_overlay, 1.0)
	else:
		_anim.set_upper_body(&"guard_idle", 1.0 if up else 0.0)


## data の長さ。
func get_length(clip: StringName) -> float:
	return _clips.get(clip, {}).get("length", 0.0)


func is_loop(clip: StringName) -> bool:
	return _clips.get(clip, {}).get("loop", false)
