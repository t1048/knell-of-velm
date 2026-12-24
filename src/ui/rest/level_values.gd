class_name LevelValues
extends Control
## 能力で変わる値の「前 → 後」（docs/design/ui.md 6.6）。変わる行だけ、光の帯・▲・明るい色が付く。

const KEYS: Array[StringName] = [&"health", &"stamina", &"poise", &"attack", &"art", &"parry_gain"]
const ROW := 104.0
const NAME_Y := 34.0
const NOTE_Y := 76.0
const FLASH := 0.9

var _now: Dictionary[StringName, float] = {}
var _next: Dictionary[StringName, float] = {}
var _planned: bool = false  ## 上げる予定がある。無ければ、選んだ能力を 1 上げたときの見込み
var _flashing: Array[StringName] = []
var _flash: float = 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func show_values(now: Dictionary[StringName, float], next: Dictionary[StringName, float], planned: bool) -> void:
	_now = now
	_next = next
	_planned = planned
	queue_redraw()


## 上がった行を光らせる。
func flash(keys: Array[StringName]) -> void:
	_flashing = keys
	_flash = FLASH


## 表に出す桁。整数で収まる値は整数、ほかは小数 1 桁。
static func format(value: float) -> String:
	return UiStyle.format_number(roundi(value)) if absf(value - roundf(value)) < 0.05 else "%.1f" % value


## 前から後への矢印。書体の「→」は細くて遠くから見えないので、線で描く。
static func draw_arrow(on: CanvasItem, at: Vector2, color: Color) -> void:
	on.draw_line(at + Vector2(-14, 0), at + Vector2(12, 0), color, 3.0, true)
	on.draw_polyline(PackedVector2Array([at + Vector2(4, -8), at + Vector2(13, 0), at + Vector2(4, 8)]), color, 3.0, true)


func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = maxf(_flash - delta, 0.0)
		queue_redraw()


func _draw() -> void:
	for index: int in KEYS.size():
		_draw_row(KEYS[index], ROW * index)


func _draw_row(key: StringName, top: float) -> void:
	var changed := format(_now[key]) != format(_next[key])
	var lit := _flash / FLASH if _flashing.has(key) else 0.0
	var right := size.x - 24.0
	var y := top + NAME_Y
	UiShapes.draw_glow(self, Rect2(0.0, top + 4.0, size.x, ROW - 14.0), maxf((0.30 if _planned else 0.14) if changed else 0.0, 0.62 * lit))
	draw_line(Vector2(0.0, top + ROW - 4.0), Vector2(size.x, top + ROW - 4.0), Color(UiStyle.RULE, 0.6), 2.0)
	UiStyle.draw_text(self, DataDB.get_text(StringName("value_" + key)), Vector2(24.0, y), UiStyle.SIZE_BODY,
			UiStyle.TEXT if changed or lit > 0.0 else UiStyle.TEXT_WEAK)
	var note := _get_note(key)
	if note != "":
		UiStyle.draw_text(self, note, Vector2(24.0, top + NOTE_Y), UiStyle.SIZE_NOTE,
				UiStyle.TEXT if changed or lit > 0.0 else UiStyle.TEXT_WEAK)
	if not changed:
		UiStyle.draw_text(self, format(_now[key]), Vector2(right, y), UiStyle.SIZE_NUMBER,
				UiStyle.TEXT_WEAK.lerp(UiStyle.RESONANCE, lit), HORIZONTAL_ALIGNMENT_RIGHT)
		return
	var strong := UiStyle.RESONANCE if _planned else UiStyle.TEXT
	var next := format(_next[key])
	UiStyle.draw_text(self, next, Vector2(right, y), UiStyle.SIZE_NUMBER, strong, HORIZONTAL_ALIGNMENT_RIGHT)
	var x := right - UiStyle.get_text_width(next, UiStyle.SIZE_NUMBER) - 22.0
	draw_colored_polygon(PackedVector2Array([Vector2(x, y - 10.0), Vector2(x + 10.0, y + 8.0), Vector2(x - 10.0, y + 8.0)]), strong)
	x -= 40.0
	draw_arrow(self, Vector2(x, y), UiStyle.TEXT_WEAK)
	UiStyle.draw_text(self, format(_now[key]), Vector2(x - 28.0, y), UiStyle.SIZE_NUMBER, UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_RIGHT)


## 攻撃力は今持っている武器、鐘技の威力は響撃の値。
func _get_note(key: StringName) -> String:
	match key:
		&"attack":
			return DataDB.get_weapon(GameState.get_current_weapon()).name
		&"art":
			return DataDB.get_art(ProgressData.START_ART).name
	return ""
