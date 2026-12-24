class_name ForgeRow
extends TradeRow
## 打ち直す武器 1 つの行（docs/design/ui.md 6.9）。影絵・名前・強化の刻み 5 つ。

const TALL := 112.0
const PICTURE := 88.0
const NAME_Y := 40.0
const MARKS_Y := 84.0
const MARK := Vector2(44.0, 10.0)
const MARK_STEP := 54.0

var level: int = 0:  ## 見せている段階。槌の音が終わるまでは、前の段階のまま
	set(value):
		level = value
		queue_redraw()


func get_bell_y() -> float:
	return NAME_Y


func _draw_face() -> void:
	_draw_name(PICTURE, size.y * 0.5, NAME_Y)
	var left := SHIFT * _light + PICTURE + GAP
	for index: int in DataDB.get_growth().upgrade_shards.size():
		var x := left + MARK_STEP * index
		if index < level:
			var fresh := _flash / FLASH if index == level - 1 else 0.0
			draw_rect(Rect2(Vector2(x, MARKS_Y - MARK.y * 0.5), MARK), UiStyle.ROPE.lerp(UiStyle.RESONANCE, fresh))
		else:
			draw_line(Vector2(x, MARKS_Y), Vector2(x + MARK.x, MARKS_Y), UiStyle.RULE, 2.0)
	var right := size.x - RIGHT
	UiStyle.draw_text(self, "+%d" % level, Vector2(right, NAME_Y), UiStyle.SIZE_NUMBER, _get_color(), HORIZONTAL_ALIGNMENT_RIGHT)
	if id == GameState.get_current_weapon():
		UiStyle.draw_text(self, DataDB.get_text(&"pause_in_use"), Vector2(right, MARKS_Y), UiStyle.SIZE_NOTE, _get_color(),
				HORIZONTAL_ALIGNMENT_RIGHT)
