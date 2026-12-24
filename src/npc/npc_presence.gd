class_name NpcPresence
extends Node3D
## その人がいる間だけある物（炉の火・開いた戸）と、いない間だけある物（閉じた戸・開かない理由の文）の親。
## 子は当たりも含めて一緒に出入りする。替わるのは、人と同じ時（休息・復帰・区域に入った時）だけ。

@export var npc_id: StringName  ## data/npcs.json の ID
@export var place: StringName  ## 同じ行の places の部屋
@export var while_away: bool = false  ## true なら、いない間だけある


func _ready() -> void:
	add_to_group(LevelRoot.RESETTABLE)
	reset()


## 休息・復帰で LevelRoot が呼ぶ。
func reset() -> void:
	NpcRoster.set_present(self, NpcRoster.is_at(npc_id, place) != while_away)
