class_name StatRow
extends UiItem
## 能力 1 つの行（docs/design/ui.md 6.6）。名前と「今 → 後」、下に何が上がるかの 1 行。値を変えるのは LevelUpScreen。

const NAME_Y := 36.0
const NOTE_Y := 82.0
const NOW_X := 520.0
const ARROW_X := 566.0
const NEXT_X := 660.0
const MARKS := Vector2(440.0, 716.0)  ## 左右で変えられる印の位置
const FLASH := 0.9

var stat: Defs.Stat
var steps: int = 0  ## 上げる予定の数
var can_raise: bool = false
var _flash: float = 0.0


func _init(which: Defs.Stat) -> void:
	super(DataDB.get_text(StringName("stat_" + ProgressData.STAT_KEYS[which])))
	stat = which


func show_plan(count: int, raisable: bool) -> void:
	steps = count
	can_raise = raisable
	queue_redraw()


## 決定の音と波紋は、上がったかどうかで変わるので、画面の側が出す。
func accept() -> void:
	accepted.emit()


## 能力が上がった。
func flash() -> void:
	_flash = FLASH
	ring()


func get_bell_y() -> float:
	return NAME_Y


func _process(delta: float) -> void:
	super(delta)
	if _flash > 0.0:
		_flash = maxf(_flash - delta, 0.0)
		queue_redraw()


func _draw_face() -> void:
	var left := SHIFT * _light
	var color := UiStyle.TEXT_WEAK.lerp(UiStyle.TEXT, _light)
	UiShapes.draw_glow(self, Rect2(-32.0, 2.0, size.x + 32.0, size.y - 8.0), maxf(0.42 * _light, 0.62 * _flash / FLASH))
	UiStyle.draw_text(self, text, Vector2(left, NAME_Y), UiStyle.SIZE_ITEM, color)
	if _light > 0.0:
		var line := NAME_Y + UiStyle.get_size(UiStyle.SIZE_ITEM) * 0.5 + 5.0
		var wide := UiStyle.get_text_width(text, UiStyle.SIZE_ITEM)
		draw_line(Vector2(left, line), Vector2(left + wide * _light, line), UiStyle.ROPE, 4.0)
	var full := GameState.get_stat(stat) + steps >= DataDB.get_growth().stat_max
	var note := &"level_full" if full else StringName("stat_%s_desc" % ProgressData.STAT_KEYS[stat])
	UiStyle.draw_text(self, DataDB.get_text(note), Vector2(left, NOTE_Y), UiStyle.SIZE_NOTE,
			UiStyle.TEXT_WEAK.lerp(UiStyle.TEXT, maxf(_light, _flash / FLASH)))
	var now := GameState.get_stat(stat)
	if steps > 0:
		UiStyle.draw_text(self, str(now), Vector2(NOW_X, NAME_Y), UiStyle.SIZE_NUMBER, UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_RIGHT)
		LevelValues.draw_arrow(self, Vector2(ARROW_X, NAME_Y), UiStyle.TEXT_WEAK)
		UiStyle.draw_text(self, str(now + steps), Vector2(NEXT_X, NAME_Y), UiStyle.SIZE_NUMBER, UiStyle.RESONANCE, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		var shown := UiStyle.RESONANCE.lerp(color, 1.0 - _flash / FLASH)
		UiStyle.draw_text(self, str(now), Vector2(NEXT_X, NAME_Y), UiStyle.SIZE_NUMBER, shown, HORIZONTAL_ALIGNMENT_RIGHT)
	if _light > 0.0:
		_draw_mark(MARKS.x, -1.0, steps > 0)
		_draw_mark(MARKS.y, 1.0, can_raise)


## 左右で変えられる印。動かせない側は線だけ。
func _draw_mark(x: float, way: float, usable: bool) -> void:
	var points := PackedVector2Array([Vector2(x + 9.0 * way, NAME_Y), Vector2(x - 7.0 * way, NAME_Y - 11.0),
			Vector2(x - 7.0 * way, NAME_Y + 11.0)])
	if usable:
		draw_colored_polygon(points, Color(UiStyle.ROPE, _light))
	else:
		points.append(points[0])
		draw_polyline(points, Color(UiStyle.RULE, _light), 2.0, true)
