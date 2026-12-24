class_name SlotCard
extends UiItem
## 旅の枠 1 つ（docs/design/ui.md 6.2）。左の鐘の印 3 つは、打ち直した三つの鐘の数。

const CARD := Vector2(1600, 208)
const BELL_AT := Vector2(96, 34)
const BELL_HEIGHT := 96.0
const TEXT_X := 200.0

var slot: int
var info: Dictionary


func _init(number: int) -> void:
	super()
	slot = number


## 記録を読み直す。
func refresh() -> void:
	info = SaveManager.get_slot_info(slot)
	queue_redraw()


func get_state() -> String:
	return info["state"]


## 場所の名前。まだ灯鐘を打っていなければ、目覚めた墓。
static func get_place(slot_info: Dictionary) -> String:
	var bells := DataDB.get_region(slot_info["region"]).bells
	return slot_info["place"] if bells.values().has(slot_info["place"]) and slot_info["place"] != "" \
			else DataDB.get_text(&"slot_no_bell")


func _draw_face() -> void:
	var state := get_state()
	var playable := state == "ok"
	var color := UiStyle.TEXT_WEAK.lerp(UiStyle.TEXT, _light)
	var shift := Vector2(SHIFT * _light, 0)
	UiShapes.draw_glow(self, Rect2(-32, 4, size.x + 32.0, size.y - 8.0), 0.20 * _light)
	draw_line(Vector2(0, size.y), Vector2(size.x, size.y), Color(UiStyle.RULE, 0.8), 2.0)
	if _light > 0.0:
		draw_line(Vector2(0, size.y), Vector2(size.x * _light, size.y), UiStyle.ROPE, 4.0)
	UiShapes.draw_bell(self, BELL_AT + shift, BELL_HEIGHT, color, Color(UiStyle.ROPE, 0.30) if playable else Color(0, 0, 0, 0),
			0.0, state == "broken")
	if not playable:
		var key: StringName = {"empty": &"slot_empty", "broken": &"slot_broken"}.get(state, &"slot_newer")
		UiStyle.draw_text(self, DataDB.get_text(key), Vector2(TEXT_X, size.y * 0.5) + shift, UiStyle.SIZE_ITEM, color)
		return
	for i: int in 3:
		var at := BELL_AT + shift + Vector2((i - 1) * 26.0, BELL_HEIGHT + 34.0)
		if i < info["tolls"]:
			draw_circle(at, 8.0, UiStyle.RESONANCE)
		draw_circle(at, 8.0, UiStyle.RESONANCE if i < info["tolls"] else UiStyle.RULE, false, 2.5, true)
	_draw_record(color, shift)


func _draw_record(color: Color, shift: Vector2) -> void:
	var high := 66.0
	var low := 142.0
	UiStyle.draw_text(self, get_place(info), Vector2(TEXT_X, high) + shift, UiStyle.SIZE_ITEM, color)
	var level := DataDB.get_text(&"slot_level").format({"n": info["level"]})
	UiStyle.draw_text(self, level, Vector2(TEXT_X, low) + shift, UiStyle.SIZE_NUMBER, color)
	var echoes := DataDB.get_text(&"slot_echoes").format({"n": UiStyle.format_number(info["echoes"])})
	UiStyle.draw_text(self, echoes, Vector2(TEXT_X + 250.0 * UiStyle.text_scale, low) + shift, UiStyle.SIZE_NUMBER, color)
	var minutes := int(info["play_seconds"] / 60.0)
	var time := DataDB.get_text(&"slot_time").format({"h": minutes / 60, "m": minutes % 60})
	UiStyle.draw_text(self, time, Vector2(size.x - 40.0, high), UiStyle.SIZE_BODY, color, HORIZONTAL_ALIGNMENT_RIGHT)
	var when: String = String(info["saved_at"]).substr(0, 16).replace("-", "/").replace("T", "  ")
	if info["recovered"]:
		when = DataDB.get_text(&"slot_recovered")
	UiStyle.draw_text(self, when, Vector2(size.x - 40.0, low), UiStyle.SIZE_BODY, color, HORIZONTAL_ALIGNMENT_RIGHT)
