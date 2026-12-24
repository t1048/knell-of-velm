class_name UiTabs
extends Control
## 横に並ぶ札（docs/design/ui.md 6.3・6.4）。選ばれた札の下にだけ綱が張る。どれを開くかは画面の側が決める。
## マウスで押された札は、画面が click の中で get_tab_at に聞く。

const WIDE := 240.0  ## 札 1 つの幅

var _labels: Array[String] = []
var _current: int = 0


func _init(labels: Array[String] = []) -> void:
	_labels = labels
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func get_current() -> int:
	return _current


func set_current(index: int) -> void:
	_current = index
	queue_redraw()


## その場所の札。無ければ -1。
func get_tab_at(at: Vector2) -> int:
	var inside := at - global_position
	if inside.x < 0.0 or inside.y < 0.0 or inside.y > size.y or inside.x >= WIDE * _labels.size():
		return -1
	return int(inside.x / WIDE)


func _draw() -> void:
	draw_line(Vector2(0, size.y), size, UiStyle.RULE, 2.0)
	for index: int in _labels.size():
		var chosen := index == _current
		var rect := Rect2(WIDE * index, 0.0, WIDE, size.y)
		if chosen:
			UiShapes.draw_glow(self, rect, 0.30, true)
			draw_line(Vector2(rect.position.x, size.y), rect.end, UiStyle.ROPE, 4.0)
		UiStyle.draw_text(self, _labels[index], rect.get_center(), UiStyle.SIZE_ITEM,
				UiStyle.TEXT if chosen else UiStyle.TEXT_WEAK, HORIZONTAL_ALIGNMENT_CENTER)
