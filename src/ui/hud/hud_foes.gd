class_name HudFoes
extends Control
## ロックオンしていない相手の体力。当てた相手の頭の上に、しばらく線を出す（docs/design/ui.md 5.2）。

const SIZE := Vector2(96, 6)
const STAY := 3.0
const LIMIT := 4
const LOST_TIME := 0.3
const FADE := 0.2
const HEAD := 1.6  ## 頭の上の高さ。lock_height（胸）に対する倍率
const HEAD_ROOM := 0.3  ## さらに上へ m


class Entry:
	var actor: ActorBase
	var at: Vector2 = Vector2.INF
	var ratio: float = 1.0
	var lost: float = 1.0
	var age: float = 0.0


var _entries: Array[Entry] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


## 主人公の攻撃が当たった。
func note_hit(target: ActorBase, damage: float) -> void:
	var health := target.get_node_or_null(^"Health") as Health
	if health == null or health.get_maximum() <= 0.0:
		return
	var entry: Entry = null
	for other: Entry in _entries:
		if is_instance_valid(other.actor) and other.actor == target:
			entry = other
	if entry == null:
		entry = Entry.new()
		entry.actor = target
	_entries.erase(entry)
	_entries.append(entry)  # 新しい順に後ろ
	if _entries.size() > LIMIT:
		_entries.pop_front()
	entry.ratio = health.get_current() / health.get_maximum()
	entry.lost = minf(entry.ratio + damage / health.get_maximum(), 1.0)
	entry.age = 0.0


func advance(locked: ActorBase, delta: float) -> void:
	if _entries.is_empty():
		return
	var camera := get_viewport().get_camera_3d()
	for entry: Entry in _entries.duplicate():
		entry.age += delta
		if entry.age >= STAY or not is_instance_valid(entry.actor) or camera == null:
			_entries.erase(entry)
			continue
		var actor := entry.actor
		var point := actor.get_global_transform_interpolated().origin \
				+ Vector3.UP * (actor.lock_height * HEAD + HEAD_ROOM)
		entry.at = Vector2.INF if actor == locked or not actor.is_alive() and entry.age > LOST_TIME \
				or camera.is_position_behind(point) else camera.unproject_position(point)
	queue_redraw()


func _draw() -> void:
	for entry: Entry in _entries:
		if not entry.at.is_finite():
			continue
		var alpha := clampf((STAY - entry.age) / FADE, 0.0, 1.0)
		var rect := Rect2(entry.at - SIZE * 0.5, SIZE)
		draw_rect(rect.grow(2.0), Color(UiStyle.PANEL, 0.6 * alpha))
		if entry.age < LOST_TIME:
			draw_rect(Rect2(rect.position, Vector2(SIZE.x * entry.lost, SIZE.y)), Color(UiStyle.LOST, alpha))
		draw_rect(Rect2(rect.position, Vector2(SIZE.x * entry.ratio, SIZE.y)), Color(UiStyle.HEALTH, alpha))
