class_name NpcRoster
extends RefCounted
## 話せる人が、今どこにいるか（data/npcs.json の places。story.md 4.1、world.md 10 章）。
## 1 人の場所は、places の並びで「印が立っている、いちばん後ろの行」の 1 つだけ。だから、同じ人が 2 か所に同時にいない。
## 切り替わって見えるのは、休息・復帰・区域に入った時だけ（Npc と NpcPresence が、その時に聞き直す）。
## waits_rest の人（トルク）は、印が立っても、次に休むか復帰するまで前の場所にいる。歩いて区域を渡っても動かない。

static var _rested: Dictionary[StringName, StringName] = {}  ## 最後に休んだか復帰した時の場所。保存しない（続きからも復帰なので、決め直す）


## 休息・復帰・灯鐘の移動・続きから。Game が、区域の人を戻す前に呼ぶ。
static func settle() -> void:
	for id: StringName in DataDB.get_ids(&"npc"):
		_rested[id] = _find_place(id)


static func get_place(id: StringName) -> StringName:
	return _rested[id] if DataDB.get_npc(id).waits_rest and _rested.has(id) else _find_place(id)


static func is_at(id: StringName, place: StringName) -> bool:
	return get_place(id) == place


## 見せるか、消すか。消した物は、当たり・音・動きも止まる。
static func set_present(node: Node3D, present: bool) -> void:
	node.visible = present
	node.process_mode = Node.PROCESS_MODE_INHERIT if present else Node.PROCESS_MODE_DISABLED


static func _find_place(id: StringName) -> StringName:
	var found: StringName = &""
	var places := DataDB.get_npc(id).places
	for place: StringName in places:
		if places[place] == &"" or GameState.has_flag(places[place]):
			found = place
	return found
