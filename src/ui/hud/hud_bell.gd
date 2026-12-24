class_name HudBell
extends HudPart
## 共鳴。胸の小鐘の中に、青白い水が溜まる（docs/design/ui.md 5.2）。鐘技に足りると、舌が下がって輪が広がる。

const RECT := Rect2(924, 940, 72, 86)
const PIVOT := Vector2(36, 8)
const TOP := 9.0  ## 水が満ちたときの高さ
const BOTTOM := 74.0
const BELL: PackedVector2Array = [
	Vector2(25, 8), Vector2(47, 8), Vector2(54, 16), Vector2(57, 40), Vector2(61, 58), Vector2(70, 74),
	Vector2(2, 74), Vector2(11, 58), Vector2(15, 40), Vector2(18, 16)]
const CRACK: PackedVector2Array = [Vector2(48, 9), Vector2(42, 24), Vector2(49, 32), Vector2(40, 48)]
const SMOOTH := 0.2
const RING_TIME := 0.5
const SWING_TIME := 0.45
const SWING := 9.0  ## 度
const CLEAR_CENTER := Vector2(36, 47)  ## 清鐘の残りの輪。鐘の角と、左右の波の始まりの間を通る
const CLEAR_RADIUS := 45.5
const CLEAR_WIDTH := 3.0
const CLEAR_DOTS := 30  ## 点線の、1 周の区切りの数

var cracked: bool = false  ## 体力が少ない

var _current: float = 0.0
var _maximum: float = 100.0
var _shown: float = 0.0
var _speed: float = 0.0
var _cost: float = 0.0
var _ring: float = 0.0
var _swing: float = 0.0
var _clear: float = 0.0  ## 清鐘の残り 0〜1
var _clear_ending: bool = false


func set_resonance(current: float, maximum: float, snap: bool = false) -> void:
	if current != _current and not snap:
		bump()
		if _current < _cost and current >= _cost:
			_ring = RING_TIME
			AudioManager.play_ui(&"ui_art_ready")
	_current = current
	_maximum = maxf(maximum, 1.0)
	_speed = absf(current - _shown) / SMOOTH
	if snap:
		_shown = current


## 今の鐘技の費用。その高さに刻みを出す。
func set_cost(cost: float) -> void:
	_cost = cost


## 清鐘の残り 秒。効いている間は、濃いままにする。ending なら点線になり、鐘がほのかに震える。
func set_clear(left: float, total: float, ending: bool) -> void:
	_clear = clampf(left / total, 0.0, 1.0) if total > 0.0 else 0.0
	if _clear > 0.0:
		bump()
		if ending and not _clear_ending:
			_swing = SWING_TIME
	_clear_ending = ending and _clear > 0.0


## 共鳴が足りずに、鐘技が出なかった。
func deny() -> void:
	_swing = SWING_TIME
	bump()
	AudioManager.play_ui(&"ui_denied")


func is_full() -> bool:
	return _current >= _maximum


func is_art_ready() -> bool:
	return _current >= _cost


func advance(delta: float) -> void:
	_shown = move_toward(_shown, _current, _speed * delta)
	_ring = maxf(_ring - delta, 0.0)
	_swing = maxf(_swing - delta, 0.0)


func _get_look() -> Array:
	return [_shown, _maximum, _cost, _ring, _swing, cracked, is_art_ready(), snappedf(_clear, 0.002), _clear_ending]


func _draw() -> void:
	if _ring > 0.0:
		var spread := 1.0 - _ring / RING_TIME
		draw_arc(Vector2(36, 44), lerpf(34.0, 78.0, spread), 0.0, TAU, 64, Color(UiStyle.RESONANCE, 1.0 - spread), 3.0, true)
	_draw_clear()
	var angle := deg_to_rad(SWING) * sin((1.0 - _swing / SWING_TIME) * TAU) * (_swing / SWING_TIME)
	draw_set_transform_matrix(Transform2D(angle, PIVOT) * Transform2D(0.0, -PIVOT))
	draw_colored_polygon(BELL, Color(UiStyle.PANEL, 0.85))
	var level := lerpf(BOTTOM, TOP, clampf(_shown / _maximum, 0.0, 1.0))
	if level < BOTTOM - 0.5:
		var water := PackedVector2Array([Vector2(0, level), Vector2(72, level), Vector2(72, 80), Vector2(0, 80)])
		for piece: PackedVector2Array in Geometry2D.intersect_polygons(BELL, water):
			draw_colored_polygon(piece, UiStyle.RESONANCE)
	if _cost > 0.0:
		var mark := lerpf(BOTTOM, TOP, clampf(_cost / _maximum, 0.0, 1.0))
		var half := _get_half_width(mark)
		for side: float in [-1.0, 1.0]:
			draw_line(Vector2(36 + side * half, mark), Vector2(36 + side * (half - 9.0), mark), UiStyle.TEXT, 3.0)
	var outline := BELL.duplicate()
	outline.append(BELL[0])
	draw_polyline(outline, UiStyle.TEXT, 3.0, true)
	if cracked:
		draw_polyline(CRACK, UiStyle.PANEL, 6.0)
		draw_polyline(CRACK, UiStyle.TEXT, 2.0, true)
	draw_circle(Vector2(36, 81.0 if is_art_ready() else 77.0), 5.0, UiStyle.TEXT)


## 真上から時計回りに縮む。後ろの暗い帯は、明るい床の前でも読めるように。
func _draw_clear() -> void:
	if _clear <= 0.0:
		return
	var from := -PI * 0.5 + TAU * (1.0 - _clear)
	var to := TAU - PI * 0.5
	draw_arc(CLEAR_CENTER, CLEAR_RADIUS, from, to, 64, Color(UiStyle.PANEL, 0.6), CLEAR_WIDTH + 4.0, true)
	if not _clear_ending:
		draw_arc(CLEAR_CENTER, CLEAR_RADIUS, from, to, 64, UiStyle.RESONANCE, CLEAR_WIDTH, true)
		return
	var step := TAU / CLEAR_DOTS
	for index: int in CLEAR_DOTS:
		var end := to - step * index
		if end > from:
			draw_arc(CLEAR_CENTER, CLEAR_RADIUS, maxf(end - step * 0.45, from), end, 4, UiStyle.RESONANCE, CLEAR_WIDTH, true)


## その高さでの、鐘の幅の半分。
func _get_half_width(y: float) -> float:
	for i: int in range(1, 5):
		if y <= BELL[i + 1].y:
			return remap(y, BELL[i].y, BELL[i + 1].y, BELL[i].x, BELL[i + 1].x) - 36.0
	return 30.0
