class_name BossBar
extends HudPart
## ボスの名・体力・体幹（docs/design/ui.md 5.1・5.2）。綱から水の帯が下がり、減ると左右の端から中央へ縮む。
## 出し入れは Hud が Events を聞いて呼ぶ。値は、戦っているボスの Health と Poise を毎フレーム読む。

const RECT := Rect2(480, 54, 960, 100)
const MIDDLE := 480.0
const HALF := 480.0  ## 体力の、片側の長さ px
const NAME_Y := 22.0
const ROPE_Y := 49.0
const TOP := 50.0
const HEIGHT := 16.0
const POISE_TOP := 72.0
const POISE_HEIGHT := 6.0
const POISE_HALF := 240.0
const TIP := 8.0
const APPEAR := 0.8  ## 始まりに、中央から満ちる秒
const REFILL := 1.2  ## 段階が変わって満ち直す秒
const SPLIT := 0.45  ## 前の帯が割れて離れる秒
const SPLIT_GAP := 60.0
const LOST_WAIT := 0.4
const LOST_CHASE := 0.3
const SAG := 2.0  ## 綱のたわみ px
const SAG_BREAK := 14.0
const SAG_TIME := 0.7
const LINGER := 1.6  ## 倒した後、空の帯を見せておく秒
const NOTCH := 3.0

var _boss: BossBase
var _name: String
var _notches: Array[float] = []  ## 段階の境。体力の割合
var _spent: int = 0  ## 使い切った帯の数
var _shown: float = 0.0  ## 今描いている割合
var _lost: float = 0.0
var _lost_wait: float = 0.0
var _lost_speed: float = 0.0
var _fill: float = 0.0  ## 満ちる動きの残りの秒
var _fill_time: float = APPEAR
var _split: float = 0.0
var _poise: float = 1.0
var _sag: float = 0.0
var _linger: float = 0.0


func begin(boss: BossBase) -> void:
	_boss = boss
	_name = boss.get_boss_data().name
	_spent = 0
	_split = 0.0
	_sag = 0.0
	_linger = 0.0
	_pour(APPEAR)


## 段階が変わった。自分の体力を持つ段階なら、帯が割れて満ち直す。続きの体力なら、刻みを越えただけ。
func change_phase() -> void:
	if not _is_on() or not _boss.get_phase_data().has_own_health():
		return
	_spent += 1
	_split = SPLIT
	_pour(REFILL)


func end(defeated: bool) -> void:
	if defeated and _is_on():
		_shown = 0.0
		_linger = LINGER
	else:
		clear()


func clear() -> void:
	_boss = null
	_linger = 0.0


## 出しておくか。Hud が濃さを決めるのに使う。
func is_wanted() -> bool:
	return _is_on() and (_boss.is_alive() or _linger > 0.0)


func advance(delta: float) -> void:
	_split = maxf(_split - delta, 0.0)
	_sag = maxf(_sag - delta, 0.0)
	_linger = maxf(_linger - delta, 0.0)
	if not _is_on():
		return
	var ratio := _boss.get_health_ratio()
	if _fill > 0.0:
		_fill = maxf(_fill - delta, 0.0)
		_shown = minf(smoothstep(0.0, 1.0, 1.0 - _fill / _fill_time), ratio)
		_lost = _shown
	elif ratio < _shown:
		_lost = maxf(_lost, _shown)
		_lost_wait = LOST_WAIT
		_shown = ratio
	else:
		_shown = ratio
	if _lost_wait > 0.0:
		_lost_wait -= delta
		_lost_speed = (_lost - _shown) / LOST_CHASE
	else:
		_lost = maxf(move_toward(_lost, _shown, _lost_speed * delta), _shown)
	var poise := _boss.get_poise()
	var left := poise.get_current() / poise.get_maximum() if poise.get_maximum() > 0.0 else 1.0
	if left <= 0.0 and _poise > 0.0 and _boss.is_alive():
		_sag = SAG_TIME
	_poise = left if _boss.is_alive() else 0.0


## 帯を中央から満たし、段階の境の刻みを置き直す。
func _pour(seconds: float) -> void:
	_fill = seconds
	_fill_time = seconds
	_shown = 0.0
	_lost = 0.0
	_lost_wait = 0.0
	_poise = 1.0
	_notches.clear()
	var phases := _boss.get_boss_data().phases
	for index: int in range(_boss.get_phase(), phases.size()):
		if phases[index].has_own_health():
			break
		_notches.append(phases[index].start_below)


func _is_on() -> bool:
	return is_instance_valid(_boss)


func _get_look() -> Array:
	return [_name, _shown, _lost, _poise, _sag, _split, _spent, _notches.size()]


func _draw() -> void:
	UiStyle.draw_band(self, Rect2(-24.0, ROPE_Y - 6.0, RECT.size.x + 48.0, 40.0))
	UiStyle.draw_text(self, _name, Vector2(MIDDLE, NAME_Y), UiStyle.SIZE_ITEM, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	var swing := _sag / SAG_TIME
	var sag := SAG + SAG_BREAK * swing * absf(cos(swing * TAU * 1.5))
	for side: float in [-1.0, 1.0]:
		_draw_wave(side, _shown, _lost, HALF, TOP, HEIGHT, UiStyle.LOST, sag)
		_draw_wave(side, 0.0, _shown, HALF, TOP, HEIGHT, UiStyle.HEALTH, sag)
		if _split > 0.0:
			_draw_split(side, 1.0 - _split / SPLIT)
		for notch: float in _notches:
			_draw_notch(MIDDLE + side * HALF * notch, sag * (1.0 - notch * notch), notch <= _shown)
		if _poise > 0.0:
			_draw_wave(side, 0.0, _poise, POISE_HALF, POISE_TOP, POISE_HEIGHT, UiStyle.ROPE, 0.0)
	_draw_rope(sag)
	for index: int in _spent:
		_draw_spent(Vector2(MIDDLE - (_spent - 1) * 11.0 + index * 22.0, POISE_TOP + 3.0) + Vector2(0.0, 12.0))


## 両端を留めた綱。中央がたわむ。
func _draw_rope(sag: float) -> void:
	var points := PackedVector2Array()
	for step: int in 33:
		var at := step / 32.0 * 2.0 - 1.0
		points.append(Vector2(MIDDLE + at * (HALF + 14.0), ROPE_Y + sag * (1.0 - at * at)))
	draw_polyline(points, UiStyle.ROPE, 2.0, true)
	for end: int in [0, points.size() - 1]:
		draw_circle(points[end], 4.0, UiStyle.ROPE)


## 中央の側の near から far まで（0〜1）。綱のたわみに沿わせ、先は斜めに切る。
func _draw_wave(side: float, near: float, far: float, half: float, top: float, height: float, color: Color,
		sag: float) -> void:
	if (far - near) * half < 0.5:
		return
	var tip := minf(TIP * height / HEIGHT, far * half) / half
	var above := PackedVector2Array()
	var below := PackedVector2Array()
	for step: int in 9:
		var share := step / 8.0
		var up := lerpf(near, far, share)
		var down := lerpf(maxf(near - (tip if near > 0.0 else 0.0), 0.0), far - tip, share)
		above.append(Vector2(MIDDLE + side * half * up, top + sag * (1.0 - up * up)))
		below.append(Vector2(MIDDLE + side * half * down, top + height + sag * (1.0 - down * down)))
	below.reverse()
	draw_colored_polygon(above + below, color)


func _draw_notch(x: float, drop: float, ahead: bool) -> void:
	var color := UiStyle.PANEL if ahead else UiStyle.RULE
	draw_rect(Rect2(x - NOTCH * 0.5, TOP + drop, NOTCH, HEIGHT + 5.0), color)
	draw_rect(Rect2(x - NOTCH * 0.5 - 1.0, TOP + HEIGHT + drop + 2.0, NOTCH + 2.0, 4.0), UiStyle.ROPE)


## 割れた前の帯。左右へ離れながら落ちて薄れる。
func _draw_split(side: float, done: float) -> void:
	var from := MIDDLE + side * (4.0 + SPLIT_GAP * done)
	var drop := 18.0 * done * done
	draw_colored_polygon(PackedVector2Array([
			Vector2(from, TOP + drop), Vector2(from + side * HALF * 0.9, TOP + drop * 0.4),
			Vector2(from + side * (HALF * 0.9 - 14.0), TOP + HEIGHT + drop * 0.4),
			Vector2(from + side * 12.0, TOP + HEIGHT + drop)]), Color(UiStyle.LOST, 0.7 * (1.0 - done)))


## 使い切った帯の印。空の小さな鐘の輪郭。
func _draw_spent(at: Vector2) -> void:
	var bell := PackedVector2Array([
		at + Vector2(-7, 6), at + Vector2(-5, 2), at + Vector2(-4, -4), at + Vector2(0, -7),
		at + Vector2(4, -4), at + Vector2(5, 2), at + Vector2(7, 6), at + Vector2(-7, 6)])
	draw_polyline(bell, UiStyle.ROPE, 2.0, true)
