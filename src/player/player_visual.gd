class_name PlayerVisual
extends Node
## 主人公の見た目: クリップの速さ合わせ、斜め移動のひねり、上半身の重ね（盾の構え・飲む・持ち替え）、武器・盾・小瓶。Player の子。
## 再生そのものは AnimDriver。

const WEAPON_PATH := "res://assets/characters/weapons/%s.glb"
const SHIELD := &"keeper_shield"
const HANDS: Array[StringName] = [&"WeaponR", &"WeaponL"]
const VIAL := preload("res://assets/characters/player/clear_vial.glb")
const AURA := "res://assets/fx/clear_aura.gdshader"
const AURA_TINT := Color(0.373, 0.722, 1.0)  ## 清鐘の光の色。響きの青（art.md 1 章）
const FLUSH_TIME := 1.1  ## 1 度だけの光が消えるまで 秒
const WARM_FRAMES := 3  ## 現れてすぐ、暗転の間に薄い描き方を 1 度使っておくフレームの数。初めて薄くなる瞬間に、描き方の用意で止まらない
const WARM_CLEAR := 0.004  ## その間の透け具合。目には見えない
const COARSE_SHADOW := preload("res://src/fx/coarse_shadow.gd")
const LIGHT_LAYER := 0b10  ## 主人公だけを照らす光 HeroLight が当たる、見た目の層 2（art.md 2 章）
const RATE_MIN := 0.35  ## 走り出しで足が止まって見えないようにする、再生の速さの下限
const RATE_MAX := 1.3
const TWIST_MAX := 45.0  ## 見た目だけを進む向きへひねる角度の上限 度
const TWIST_SPEED := 540.0  ## 度/秒
const AT_EASE := &"at_ease"  ## data/weapons.json の grips のうち、クリップでなく、話す間の持ち方
const EASE_SECONDS := 0.35  ## 話し始めに、武器を下ろす秒

var _anim: AnimDriver
var _character: StringName
var _clips: Dictionary = {}
var _weapon: StringName
var _weapons_shown: bool = true
var _asked: Array[StringName] = []  ## 裏で読み始めて、まだ受け取っていない武器
var _held: Node3D  ## 右手の武器の見た目。無ければ null
var _grip_default: Vector2  ## WeaponData.grip
var _grips: Dictionary[StringName, Vector2] = {}  ## クリップ → 持ち方。この武器だけの技は 0
var _grip: Vector2  ## 今の持ち方。x = 起こす角度 度、y = 手を先の側へずらす m
var _grip_from: Vector2
var _grip_to: Vector2
var _grip_time: float = 0.0
var _grip_blend: float = 0.0
var _grip_upper: bool = false  ## _grip_to が、上半身に重ねた動きのものか
var _at_ease: bool = false  ## 話している。武器を相手へ向けない
var _base_yaw: float = 0.0  ## AnimDriver.setup が入れた向き
var _twist: float = 0.0
var _wanted_twist: float = 0.0
var _parts: Array[GeometryInstance3D] = []  ## 体・武器・盾の、今ある全部
var _clear: float = 0.0  ## 透け具合。0 = ふつう
var _thin := ThinLook.new()
var _warm_up: int = WARM_FRAMES
var _aura: float = 0.0  ## 清鐘の光 0〜1
var _blade_glow: bool = false  ## 溜め終えて、波を出せる
var _flush := Vector2.ZERO  ## 1 度だけの光の強さ。x = 体、y = 手の武器
var _flush_left: float = 0.0  ## 1 → 0
var _flush_tint := AURA_TINT
var _lit := Vector2i.ZERO  ## 光を重ねているか。x = 体、y = 手の武器
var _aura_body := ShaderMaterial.new()
var _aura_blade := ShaderMaterial.new()
var _overlay: StringName  ## 上半身に 1 回だけ重ねている動き


func setup(anim: AnimDriver, character: StringName) -> void:
	_anim = anim
	_character = character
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
	_flush_left = 0.0
	_light_up()
	stop_overlay()
	_at_ease = false
	show_vial(false)
	show_weapons(true)
	_anim.rotation.y = _base_yaw


## 体が動いた後に、物理の刻みごとに 1 回。
func update(delta: float) -> void:
	_twist = move_toward(_twist, _wanted_twist, TWIST_SPEED * delta)
	_anim.rotation.y = _base_yaw + deg_to_rad(_twist)
	_update_grip(delta)
	if _flush_left > 0.0:
		_flush_left = maxf(_flush_left - delta / FLUSH_TIME, 0.0)
		_light_up()


## 判定や盾の向き（体の向き）は変えず、見た目だけをひねる。度。左が正。
func set_twist(degrees: float) -> void:
	_wanted_twist = clampf(degrees, -TWIST_MAX, TWIST_MAX)


func show_weapon(id: StringName) -> void:
	if id == _weapon:
		return
	_weapon = id
	_anim.attach_weapon(HANDS[0], _take_weapon(id))
	var hand := _anim.get_skeleton().get_node_or_null(NodePath(HANDS[0]))
	_held = hand.get_child(0) as Node3D if hand != null else null
	_read_grips(DataDB.get_weapon(id))
	show_weapons(_weapons_shown)
	_collect_parts()


# --- 武器の持ち方。長い武器が、ほかの武器と共用の動きで床や体に入らないようにする ---

func _read_grips(weapon: WeaponData) -> void:
	_grip_default = weapon.grip
	_grips = weapon.grips.duplicate()
	for id: StringName in weapon.light + [weapon.heavy, weapon.run, weapon.dodge]:
		_grips[DataDB.get_move(_character, id).clip] = Vector2.ZERO
	_grip_to = _find_grip()
	_grip = _grip_to
	_grip_blend = 0.0
	_apply_grip()


## 話す間は true。剣先を下ろし、長い槍は立てて、相手の体へ向けない。
func set_at_ease(active: bool) -> void:
	_at_ease = active


func _find_grip() -> Vector2:
	if _at_ease and _overlay == &"":
		return _grips.get(AT_EASE, _grip_default)
	return _grips.get(_overlay if _overlay != &"" else _anim.get_clip(), _grip_default)


## クリップのつなぎと同じ秒をかけて移る。武器だけの技は、共用の動きの持ち方をした向きから始まるので、合わせないと武器の向きが跳ぶ。
func _update_grip(delta: float) -> void:
	var wanted := _find_grip()
	if wanted != _grip_to:
		var upper := _overlay != &""
		_grip_blend = AnimUpperLayer.FADE if upper or _grip_upper else EASE_SECONDS if _at_ease else _anim.get_blend()
		_grip_upper = upper
		_grip_from = _grip
		_grip_to = wanted
		_grip_time = 0.0
	if _grip == _grip_to:
		return
	_grip_time += delta
	_grip = _grip_from.lerp(_grip_to, clampf(_grip_time / _grip_blend, 0.0, 1.0) if _grip_blend > 0.0 else 1.0)
	_apply_grip()


func _apply_grip() -> void:
	if _held != null:
		var turn := Basis(Vector3.RIGHT, deg_to_rad(-_grip.x))
		_held.transform = Transform3D(turn, turn * (Vector3.DOWN * _grip.y))


## 持ち替える相手を裏で読み始める。替わる瞬間に引っかからないようにする。
func prepare_weapon(id: StringName) -> void:
	if has_model(id) and not _asked.has(id) and ResourceLoader.load_threaded_request(WEAPON_PATH % id) == OK:
		_asked.append(id)


## 裏で読んだ物は、必ず受け取る（受け取らずに終わると漏れる）。
func _take_weapon(id: StringName) -> PackedScene:
	if _asked.has(id):
		_asked.erase(id)
		return ResourceLoader.load_threaded_get(WEAPON_PATH % id) as PackedScene
	return load(WEAPON_PATH % id) as PackedScene if has_model(id) else null


## 途中でやめた持ち替えの分。
func _exit_tree() -> void:
	for id: StringName in _asked.duplicate():
		_take_weapon(id)


func has_model(id: StringName) -> bool:
	return ResourceLoader.exists(WEAPON_PATH % id)


func has_clip(clip: StringName) -> bool:
	return _anim.has_clip(clip)


## 剣と盾を見せるか（大鐘の綱を両手で引く間は隠す）。
func show_weapons(shown: bool) -> void:
	_weapons_shown = shown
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


## 薄い描き方の用意が終わっていない。
func is_warming() -> bool:
	return _warm_up > 0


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
	_aura = level
	_light_up()


## 手の武器だけを光らせる。溜め終えてから、波を放つか、やめるまで。
func set_blade_glow(shown: bool) -> void:
	if shown != _blade_glow:
		_blade_glow = shown
		_light_up()


## 体の縁か手の武器が、1 度だけ光って消える（澄み水・休息・打ち直し）。清鐘の間は、強いほうの光が見える。
func flush(tint: Color, body: float, blade: float) -> void:
	_flush_tint = tint
	_flush = Vector2(body, blade)
	_flush_left = 1.0
	_light_up()


func _light_up() -> void:
	var glow := _flush * _flush_left * _flush_left
	var blade := maxf(_aura, 1.0 if _blade_glow else 0.0)
	_aura_body.set_shader_parameter(&"tint", _flush_tint if glow.x > _aura else AURA_TINT)
	_aura_blade.set_shader_parameter(&"tint", _flush_tint if glow.y > blade else AURA_TINT)
	blade = maxf(blade, glow.y)
	var body := maxf(_aura, glow.x)
	_aura_body.set_shader_parameter(&"level", body)
	_aura_blade.set_shader_parameter(&"level", blade)
	var lit := Vector2i(int(body > 0.0), int(blade > 0.0))
	if lit != _lit:
		_lit = lit
		_show_aura()


func _show_aura() -> void:
	var sword := _anim.get_skeleton().get_node_or_null(NodePath(HANDS[0]))
	for part: GeometryInstance3D in _parts:
		if sword != null and sword.is_ancestor_of(part):
			part.material_overlay = _aura_blade if _lit.y > 0 else null
		else:
			part.material_overlay = _aura_body if _lit.x > 0 else null


## 見た目の部品を集め直す。付け替えるたびに呼ぶ。ふだんの層に加えて HeroLight の層にも載せ、透け具合をそろえる。
func _collect_parts() -> void:
	COARSE_SHADOW.split(_anim, true)
	_parts.clear()
	for node: Node in _anim.find_children("*", "GeometryInstance3D", true, false):
		var part := node as GeometryInstance3D
		if part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		_parts.append(part)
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
