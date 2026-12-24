class_name SettingRow
extends UiItem
## 設定 1 つの行（docs/design/ui.md 6.4）。左に名前、右に値。数は線の長さと %、選ぶ物は左右の印。
## 次の値を答えるだけで、変えるのは SettingsScreen。

const VALUE := Vector2(620.0, 1040.0)  ## 値の欄の左右の端
const GAUGE := Vector2(672.0, 872.0)
const ARROW := 18.0  ## 欄の端から、左右の印まで
const REACH := 24.0  ## 線の端の外でも、マウスで押せる px

var key: StringName


func _init(of_key: StringName) -> void:
	super(DataDB.get_text("set_" + of_key.get_slice("/", 1)))
	key = of_key


## 決定の音は、値が変わったかどうかで変わるので、画面の側が出す。
func accept() -> void:
	accepted.emit()


func is_gauge() -> bool:
	return Settings.LIMITS.has(key)


## 左右で動かした値。count は 1 度に進む歩数。
func get_moved(way: int, count: int = 1) -> Variant:
	var value: Variant = Settings.get_value(key)
	if is_gauge():
		var limit := Settings.LIMITS[key]
		return clampf(snappedf(value + limit.z * way * count, limit.z), limit.x, limit.y)
	if value is bool:
		return not value
	var choices := Settings.CHOICES[key]
	var next := choices.find(value) + way
	return choices[posmod(next, choices.size()) if choices.size() == 2 else clampi(next, 0, choices.size() - 1)]


## 決定で替わる値。選ぶ物だけで、端の次は始めに戻る。
func get_next() -> Variant:
	if is_gauge() or Settings.get_value(key) is bool:
		return Settings.get_value(key) if is_gauge() else get_moved(1)
	var choices := Settings.CHOICES[key]
	return choices[(choices.find(Settings.get_value(key)) + 1) % choices.size()]


## マウスで押した所の値。x は行の左から。値の欄の外なら null。
func get_value_at(x: float) -> Variant:
	if x < VALUE.x:
		return null
	if is_gauge() and x > GAUGE.x - REACH and x < GAUGE.y + REACH:
		var limit := Settings.LIMITS[key]
		return snappedf(lerpf(limit.x, limit.y, clampf(inverse_lerp(GAUGE.x, GAUGE.y, x), 0.0, 1.0)), limit.z)
	return get_moved(-1 if x < (VALUE.x + VALUE.y) * 0.5 else 1)


func _draw_face() -> void:
	super()
	var middle := size.y * 0.5
	var color := UiStyle.TEXT_WEAK.lerp(UiStyle.TEXT, _light)
	var value: Variant = Settings.get_value(key)
	if is_gauge():
		var limit := Settings.LIMITS[key]
		var x := lerpf(GAUGE.x, GAUGE.y, inverse_lerp(limit.x, limit.y, value))
		draw_line(Vector2(GAUGE.x, middle), Vector2(GAUGE.y, middle), UiStyle.RULE, 4.0)
		draw_line(Vector2(GAUGE.x, middle), Vector2(x, middle), color, 8.0)
		draw_circle(Vector2(x, middle), 11.0, UiStyle.PANEL)
		draw_circle(Vector2(x, middle), 11.0, UiStyle.ROPE if _light > 0.5 else color, false, 4.0, true)
		UiStyle.draw_text(self, "%d%%" % roundi(value * 100.0), Vector2(VALUE.y - ARROW * 2.0, middle), UiStyle.SIZE_BODY, color,
				HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		var id: String = ("on" if value else "off") if value is bool else value
		UiStyle.draw_text(self, DataDB.get_text("value_" + id), Vector2((VALUE.x + VALUE.y) * 0.5, middle), UiStyle.SIZE_ITEM, color,
				HORIZONTAL_ALIGNMENT_CENTER)
	if _light > 0.0:
		_draw_mark(VALUE.x + ARROW, -1)
		_draw_mark(VALUE.y - ARROW * 0.5, 1)


## 左右で変えられる印。動かせない側は線だけ。
func _draw_mark(x: float, way: int) -> void:
	var y := size.y * 0.5
	var points := PackedVector2Array([Vector2(x + 9.0 * way, y), Vector2(x - 7.0 * way, y - 11.0), Vector2(x - 7.0 * way, y + 11.0)])
	if get_moved(way) != Settings.get_value(key):
		draw_colored_polygon(points, Color(UiStyle.ROPE, _light))
	else:
		points.append(points[0])
		draw_polyline(points, Color(UiStyle.RULE, _light), 2.0, true)
