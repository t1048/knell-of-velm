extends BossArena
## STUB: BOS-1 … 石の床でボスを試す場の闘技場。`'--' --level=sample_boss --boss=garum` のように選ぶ。書かなければ、シーンの boss_id。
## 最後のボスができたら、フォルダごと消す。

const BOSS_ARG := "--boss="


## 裏のスレッドから、木に入る前にも呼ばれる。
func get_boss_scene() -> String:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with(BOSS_ARG):
			_choose(StringName(arg.trim_prefix(BOSS_ARG)))
	return super()


func _choose(id: StringName) -> void:
	if id == boss_id:
		return
	boss_id = id
	relic = null  # シーンに書いてあるのは、初めに書いてあるボスの物
