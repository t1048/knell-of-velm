class_name HudBars
extends HudPart
## 体力とスタミナ。胸の小鐘から左右へ伸びる 2 本の波で、減ると両端から鐘へ縮む（docs/design/ui.md 5.1・5.2）。

const RECT := Rect2(566, 936, 788, 90)
const MIDDLE := 394.0  ## 鐘の中央
const GAP := 44.0  ## 中央から棒の始まりまで
const HEALTH_TOP := 36.0
const HEALTH_HEIGHT := 16.0
const HEALTH_PER := 0.45  ## 体力 1 あたりの、片側の長さ px
const HEALTH_LIMIT := 342.0
const STAMINA_TOP := 60.0
const STAMINA_HEIGHT := 10.0
const STAMINA_PER := 1.2
const STAMINA_LIMIT := 162.0
const TIP := 6.0  ## 棒の先の斜め px
const LOST_WAIT := 0.4  ## 減った分が残る秒
const LOST_CHASE := 0.3  ## その後、追いつくまでの秒
const HEAL_TIME := 0.5
const GROW_TIME := 0.5  ## 上限が伸びる秒
const SHAKE := 6.0
const SHAKE_TIME := 0.25
const PULSE := 1.2  ## 体力が少ないときの脈の間隔 秒
const LOW := 0.3  ## 少ないとみなす割合

var _health: float = 0.0
var _health_max: float = 0.0
var _shown: float = 0.0  ## 今描いている体力
var _shown_max: float = 0.0
var _lost: float = 0.0  ## 減った分の外の端
var _lost_wait: float = 0.0
var _heal_speed: float = 0.0
var _lost_speed: float = 0.0
var _grow_speed: float = 0.0
var _stamina: float = 0.0
var _stamina_max: float = 0.0
var _shake: float = 0.0
var _pulse: float = 0.0


## snap は、復帰など、つながりの無い変化。
func set_health(current: float, maximum: float, snap: bool = false) -> void:
	if current != _health or maximum != _health_max:
		bump()
	if snap or _health_max <= 0.0:
		_shown = current
		_shown_max = maximum
		_lost = current
	elif current < _health:
		_lost = maxf(_lost, _shown)
		_lost_wait = LOST_WAIT
		_shown = minf(_shown, current)
	elif current > _health:
		_heal_speed = (current - _shown) / HEAL_TIME
	_health = current
	_health_max = maximum
	_grow_speed = absf(maximum - _shown_max) / GROW_TIME


func set_stamina(current: float, maximum: float) -> void:
	if maximum != _stamina_max:
		bump()
	_stamina = current
	_stamina_max = maximum


## スタミナが足りずに、押した行動が出なかった。
func deny() -> void:
	_shake = SHAKE_TIME
	bump()


func is_hurt() -> bool:
	return _health < _health_max


func is_low() -> bool:
	return _health > 0.0 and _health <= _health_max * LOW


func is_resting() -> bool:
	return _stamina >= _stamina_max


func advance(delta: float) -> void:
	_shown = move_toward(_shown, _health, _heal_speed * delta) if _shown < _health else _health
	_shown_max = move_toward(_shown_max, _health_max, _grow_speed * delta)
	if _lost_wait > 0.0:
		_lost_wait -= delta
		_lost_speed = (_lost - _health) / LOST_CHASE
	else:
		_lost = move_toward(_lost, _shown, _lost_speed * delta)
	_lost = maxf(_lost, _shown)
	_shake = maxf(_shake - delta, 0.0)
	_pulse = fmod(_pulse + delta, PULSE) if is_low() else 0.0


func _get_look() -> Array:
	return [_shown, _shown_max, _lost, _stamina, _stamina_max, _shake, _pulse]


func _draw() -> void:
	var full := _get_health_length(_shown_max)
	UiStyle.draw_band(self, Rect2(MIDDLE - GAP - full - 20.0, HEALTH_TOP - 6.0, (GAP + full + 20.0) * 2.0, 46.0))
	var beat := 1.0 - 0.35 * maxf(sin(_pulse / PULSE * TAU), 0.0)
	var slide := sin((1.0 - _shake / SHAKE_TIME) * TAU * 2.0) * SHAKE if _shake > 0.0 else 0.0
	for side: float in [-1.0, 1.0]:
		var from := MIDDLE + side * GAP
		draw_line(Vector2(from, 55.0), Vector2(from + side * full, 55.0), UiStyle.RULE, 2.0)
		_draw_wave(from, side, _get_health_length(_shown), _get_health_length(_lost), HEALTH_TOP, HEALTH_HEIGHT, UiStyle.LOST)
		_draw_wave(from, side, 0.0, _get_health_length(_shown), HEALTH_TOP, HEALTH_HEIGHT, Color(UiStyle.HEALTH, beat))
		from += slide
		if _stamina > 0.0:
			_draw_wave(from, side, 0.0, _get_stamina_length(_stamina), STAMINA_TOP, STAMINA_HEIGHT, UiStyle.STAMINA)
		else:
			var y := STAMINA_TOP + STAMINA_HEIGHT * 0.5
			draw_dashed_line(Vector2(from, y), Vector2(from + side * _get_stamina_length(_stamina_max), y), UiStyle.STAMINA, 3.0, 8.0)


## 鐘の側の近い端から遠い端まで。先は斜めに切る。
func _draw_wave(from: float, side: float, near: float, far: float, top: float, height: float, color: Color) -> void:
	if far - near < 0.5:
		return
	var tip := minf(TIP, far)
	var base := maxf(near - (tip if near > 0.0 else 0.0), 0.0)
	draw_colored_polygon(PackedVector2Array([
			Vector2(from + side * near, top), Vector2(from + side * far, top),
			Vector2(from + side * (far - tip), top + height), Vector2(from + side * base, top + height)]), color)


func _get_health_length(value: float) -> float:
	return minf(value * HEALTH_PER, HEALTH_LIMIT)


func _get_stamina_length(value: float) -> float:
	return minf(value * STAMINA_PER, STAMINA_LIMIT)
