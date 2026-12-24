class_name HudSlots
extends HudPart
## 左下の綱に下がる 3 枚の札: 澄み水・武器・鐘技（docs/design/ui.md 5.1・5.2）。

const RECT := Rect2(96, 930, 296, 96)
const CARD := Vector2(88, 96)
const STEP := 104.0
const ITEM_PATH := "res://assets/ui/items/%s.png"
const FLIP_TIME := 0.15
const DRINK_TIME := 0.3  ## 瓶の水面が下がる秒
const HINT_TIME := 4.0  ## ボタンの絵を出す秒
const HINT_HEIGHT := 28.0
const HINTS: Array[StringName] = [&"heal", &"weapon_switch", &"bell_art"]
const VIAL := Rect2(20, 36, 28, 44)
const SHAKE_TIME := 0.25  ## 残り 0 で飲もうとしたとき、札が震える秒（スタミナ不足と同じ）
const SHAKE := 6.0

var art_ready: bool = false

var _charges: int = 0
var _charges_max: int = 0
var _water: float = 0.0  ## 描いている水の高さ 0〜1
var _shake: float = 0.0
var _weapon: StringName
var _weapon_shown: StringName
var _weapon_picture: Texture2D  ## _weapon_shown の絵。まだ無い武器は null
var _weapon_level: int = 0
var _weapon_flip: float = 0.0
var _weapon_shake: float = 0.0
var _art: StringName
var _art_shown: StringName
var _art_flip: float = 0.0
var _art_shake: float = 0.0
var _hint: float = 0.0
var _icons: Array[GlyphIcon] = []


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for i: int in HINTS.size():
		var icon := GlyphIcon.new()
		icon.action = HINTS[i]
		icon.glyph_height = HINT_HEIGHT
		icon.position = Vector2(STEP * i + CARD.x * 0.5, -HINT_HEIGHT - 10.0)
		add_child(icon)
		_icons.append(icon)


func set_charges(current: int, maximum: int, snap: bool = false) -> void:
	if current != _charges or maximum != _charges_max:
		bump()
	_charges = current
	_charges_max = maximum
	if snap:
		_water = _get_water()


func set_weapon(id: StringName, level: int, snap: bool = false) -> void:
	set_weapon_level(level)
	if id == _weapon:
		return
	_weapon = id
	bump()
	if snap:
		_show_weapon(id)
	else:
		_weapon_flip = FLIP_TIME
		show_hints()


## 強化で段階だけが変わったとき。能力の上昇など、同じ段階なら何も起きない。
func set_weapon_level(level: int) -> void:
	if level != _weapon_level:
		_weapon_level = level
		bump()


func set_art(id: StringName, snap: bool = false) -> void:
	if id == _art:
		return
	_art = id
	bump()
	if snap:
		_art_shown = id
	else:
		_art_flip = FLIP_TIME
		show_hints()


## 澄み水が残っていない。
func deny_heal() -> void:
	_shake = SHAKE_TIME
	bump()


## 替える武器を、まだ持っていない。
func deny_weapon() -> void:
	_weapon_shake = SHAKE_TIME
	bump()
	AudioManager.play_ui(&"ui_denied")


## 替える鐘技を、まだ持っていない。
func deny_art() -> void:
	_art_shake = SHAKE_TIME
	bump()
	AudioManager.play_ui(&"ui_denied")


## 札の上に、しばらくボタンの絵を出す。
func show_hints() -> void:
	_hint = HINT_TIME
	bump(HINT_TIME)


func advance(delta: float) -> void:
	_water = move_toward(_water, _get_water(), delta / DRINK_TIME)
	_shake = maxf(_shake - delta, 0.0)
	_weapon_shake = maxf(_weapon_shake - delta, 0.0)
	_art_shake = maxf(_art_shake - delta, 0.0)
	_weapon_flip = maxf(_weapon_flip - delta, 0.0)
	_art_flip = maxf(_art_flip - delta, 0.0)
	if _weapon_flip <= FLIP_TIME * 0.5 and _weapon_shown != _weapon:
		_show_weapon(_weapon)
	if _art_flip <= FLIP_TIME * 0.5:
		_art_shown = _art
	_hint = maxf(_hint - delta, 0.0)
	for icon: GlyphIcon in _icons:
		icon.modulate.a = move_toward(icon.modulate.a, 1.0 if _hint > 0.0 else 0.0, delta / 0.2)
	_icons[1].visible = GameState.get_owned_weapons().size() > 1


func _get_look() -> Array:
	return [_charges, _water, _shake, _weapon_picture, _weapon_level, _weapon_flip, _weapon_shake, _art_shown, _art_flip, _art_shake, art_ready]


func _draw() -> void:
	draw_line(Vector2(0, 1), Vector2(RECT.size.x, 1), UiStyle.ROPE, 4.0)
	_begin_card(0, 0.0, _get_shake(_shake))
	_draw_vial()
	_begin_card(1, _weapon_flip, _get_shake(_weapon_shake))
	_draw_weapon()
	_begin_card(2, _art_flip, _get_shake(_art_shake))
	_draw_art()
	draw_set_transform(Vector2.ZERO)


func _get_shake(left: float) -> float:
	return sin((1.0 - left / SHAKE_TIME) * TAU * 2.0) * SHAKE


## 札の板を描き、以後の座標を札の左上からにする。flip の間は、裏返るように幅が縮む。
func _begin_card(index: int, flip: float, side: float = 0.0) -> void:
	var wide := maxf(absf(1.0 - 2.0 * flip / FLIP_TIME), 0.02) if flip > 0.0 else 1.0
	draw_set_transform(Vector2(STEP * index + CARD.x * 0.5 * (1.0 - wide) + side, 0.0), 0.0, Vector2(wide, 1.0))
	draw_rect(Rect2(0, 6, CARD.x, CARD.y - 6.0), Color(UiStyle.PANEL, 0.72))


func _draw_vial() -> void:
	var line := UiStyle.TEXT if _charges > 0 else UiStyle.DISABLED
	if _water > 0.0:
		var room := VIAL.grow(-5.0)
		var height := room.size.y * _water
		draw_rect(Rect2(room.position.x, room.end.y - height, room.size.x, height), UiStyle.RESONANCE)
	draw_polyline(PackedVector2Array([
			VIAL.position + Vector2(8, 0), VIAL.position + Vector2(0, 8), Vector2(VIAL.position.x, VIAL.end.y), VIAL.end,
			Vector2(VIAL.end.x, VIAL.position.y + 8), VIAL.position + Vector2(20, 0), VIAL.position + Vector2(20, -10),
			VIAL.position + Vector2(8, -10), VIAL.position + Vector2(8, 0)]), line, 3.0, true)
	var at := Vector2(82, 76)
	UiStyle.draw_text(self, str(_charges), at, UiStyle.SIZE_NUMBER, line, HORIZONTAL_ALIGNMENT_RIGHT)
	if _charges <= 0:
		var wide := UiStyle.get_text_width(str(_charges), UiStyle.SIZE_NUMBER)
		draw_line(at + Vector2(-wide - 4.0, 4.0), at + Vector2(4.0, -4.0), UiStyle.TEXT, 3.0, true)


func _draw_weapon() -> void:
	if _weapon_picture != null:
		draw_texture_rect(_weapon_picture, Rect2(12, 14, 64, 64), false)
	for i: int in _weapon_level:
		draw_line(Vector2(20 + i * 12, 86), Vector2(28 + i * 12, 86), UiStyle.ROPE, 4.0)


## 共鳴が足りない間は、細い線だけにする。
func _draw_art() -> void:
	var color := UiStyle.TEXT if art_ready else UiStyle.DISABLED
	var bold := 1.0 if art_ready else 0.0
	if _art_shown == &"art_clear":
		for r: float in [8.0, 19.0, 30.0]:
			draw_arc(Vector2(44, 50), r, 0.0, TAU, 48, color, lerpf(2.0, 5.0, bold), true)
	elif _art_shown == &"art_shockwave":
		for size: Vector3 in [Vector3(58, 18, 18), Vector3(42, 31, 24)]:  # 下の端、幅の半分、高さ。三日月の波が前へ広がる
			_draw_shape(_make_crescent(size), color)
		var bell: PackedVector2Array = [Vector2(39, 66), Vector2(49, 66), Vector2(52, 78), Vector2(57, 84),
				Vector2(31, 84), Vector2(36, 78)]
		_draw_shape(bell, color)


func _make_crescent(size: Vector3) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i: int in 40:  # 0〜20 が外の弧、21〜39 が内の弧を戻る
		var angle := PI + (i if i <= 20 else 40 - i) / 20.0 * PI
		points.append(Vector2(44.0 + cos(angle) * size.y, size.x + sin(angle) * size.z * (1.0 if i <= 20 else 0.68)))
	return points


## 鐘技が出せるなら塗り、足りないなら線だけ。
func _draw_shape(points: PackedVector2Array, color: Color) -> void:
	if art_ready:
		draw_colored_polygon(points, color)
	points.append(points[0])
	draw_polyline(points, color, 2.0, true)


func _show_weapon(id: StringName) -> void:
	_weapon_shown = id
	var path := ITEM_PATH % id
	_weapon_picture = load(path) as Texture2D if ResourceLoader.exists(path) else null


func _get_water() -> float:
	return float(_charges) / _charges_max if _charges_max > 0 else 0.0
