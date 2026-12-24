class_name LockedNote
extends Interactable
## 調べると、開かない理由の文が出る所（story.md 8.2）。閉じた門・片側からしか開かない扉の裏・空き小屋。
## 扉（Door）は自分で裏に置く。扉の無い所には、区域の担当が Interactables に置いて text_key を書く。+Z が読む人の側。

@export var text_key: StringName = &"locked_side"
@export var until_flags: Array[StringName] = []  ## この印が全部立ったら無くなる。空なら、いつまでもある
@export var counts_flags: bool = false  ## 立った印の数で文を替える。文のキーは text_key に _0・_1・_2 を付けた物
@export var sound: StringName = &"door_locked"  ## 空なら鳴らさない


func _init() -> void:
	super()
	action = &"look"
	prompt_key = &"prompt_look"


func can_interact(player: Player) -> bool:
	return not is_behind(player) and not is_over()


func is_over() -> bool:
	return not until_flags.is_empty() and _count() == until_flags.size()


# STUB: UI-3 … 碑文の形（kind = "read"）ができるまでは、知らせと同じ板で出る。
func interact(player: Player) -> void:
	super(player)
	if sound != &"":
		AudioManager.play_sfx_at(sound, global_position + Vector3.UP * 1.2)
	Game.set_scripted(true)
	var key := StringName("%s_%d" % [text_key, _count()]) if counts_flags else text_key
	var board := Game.get_ui().open_screen(&"message", {"kind": "read", "text": DataDB.get_text(key)}) as MessageScreen
	await board.answered
	Game.set_scripted(false)


func _count() -> int:
	return until_flags.filter(func(flag: StringName) -> bool: return GameState.has_flag(flag)).size()
