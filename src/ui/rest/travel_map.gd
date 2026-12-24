class_name TravelMap
extends Control
## 5 つの灯鐘のつながりの図（docs/design/ui.md 6.7）。上が北。打った鐘だけ名前が出て、選んだ鐘が揺れる。

## 図の中の位置 px。部屋の場所（world.md）の東西南北に合わせ、名前が重ならないよう離した。
const SPOTS: Dictionary[StringName, Vector2] = {
	&"bell_d1": Vector2(330, 90), &"bell_a1": Vector2(240, 330), &"bell_b2": Vector2(690, 150),
	&"bell_b1": Vector2(650, 420), &"bell_c1": Vector2(400, 570),
}
const ROPES: Array[Array] = [[&"bell_d1", &"bell_a1"], [&"bell_a1", &"bell_b1"], [&"bell_b1", &"bell_b2"],
	[&"bell_b1", &"bell_c1"], [&"bell_a1", &"bell_c1"]]
const BELL := 64.0
const SAG := 34.0  ## 綱のたるみ px
const STEPS := 16
const SWING := 14.0  ## 度
const SWING_TIME := 1.1
const NAME_GAP := 104.0

var _here: StringName
var _picked: StringName
var _swing: float = 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func setup(here: StringName) -> void:
	_here = here


func select(bell: StringName) -> void:
	_picked = bell
	_swing = SWING_TIME
	queue_redraw()


func _process(delta: float) -> void:
	if _swing > 0.0:
		_swing = maxf(_swing - delta, 0.0)
		queue_redraw()


func _draw() -> void:
	for rope: Array in ROPES:
		_draw_rope(rope[0], rope[1])
	for bell: StringName in SPOTS:
		_draw_bell(bell)


## 両方の鐘を打っていれば綱、そうでなければ細い線。
func _draw_rope(from: StringName, to: StringName) -> void:
	var points := PackedVector2Array()
	for step: int in STEPS + 1:
		var along := float(step) / STEPS
		points.append(SPOTS[from].lerp(SPOTS[to], along) + Vector2(0.0, SAG * 4.0 * along * (1.0 - along)))
	if GameState.is_bell_lit(from) and GameState.is_bell_lit(to):
		draw_polyline(points, Color(UiStyle.ROPE, 0.75), 3.0, true)
	else:
		draw_polyline(points, Color(UiStyle.RULE, 0.45), 1.5, true)


func _draw_bell(bell: StringName) -> void:
	var at := SPOTS[bell]
	if not GameState.is_bell_lit(bell):
		UiShapes.draw_bell(self, at, BELL * 0.7, UiStyle.RULE, UiStyle.PANEL)
		return
	var picked := bell == _picked
	var middle := at + Vector2(0.0, BELL * 0.5)
	if picked:
		for ring: int in 3:
			draw_circle(middle, 84.0 - ring * 16.0, Color(UiStyle.ROPE, 0.07))
	if bell == _here:
		draw_arc(middle, 62.0, 0.0, TAU, 64, Color(UiStyle.TEXT, 0.8), 2.0, true)
	var left := _swing / SWING_TIME if picked else 0.0
	UiShapes.draw_bell(self, at, BELL, UiStyle.ROPE if picked else UiStyle.TEXT_WEAK,
			UiStyle.ROPE.darkened(0.55) if picked else UiStyle.PANEL, SWING * left * sin((1.0 - left) * TAU * 2.0))
	var title := DataDB.get_region(ProgressData.find_region(bell)).bells[bell]
	var name_at := at + Vector2(0.0, NAME_GAP + 12.0)
	var room := Vector2(UiStyle.get_text_width(title, UiStyle.SIZE_NOTE) + 48.0, UiStyle.get_size(UiStyle.SIZE_NOTE) + 14.0)
	UiStyle.draw_band(self, Rect2(name_at - room * 0.5, room), 0.95)  # 綱が文字に重ならないように
	UiStyle.draw_text(self, title, name_at, UiStyle.SIZE_NOTE,
			UiStyle.TEXT if picked else UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_CENTER)
