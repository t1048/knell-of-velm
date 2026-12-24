extends BossArena
## STUB: BOS-1 … 石の床でボスを試す場の闘技場。`'--' --level=sample_boss --boss=garum` のように選ぶ。書かなければ、シーンの boss_id。
## 最後のボスができたら、フォルダごと消す。

const BOSS_ARG := "--boss="
const OPEN_FLOOR := &"oldren"
const BELL := "res://src/world/objects/great_bell.tscn"


func _ready() -> void:
	super()
	if boss_id == OPEN_FLOOR:
		_hang_bell()
	_clear_floor.call_deferred()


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
	keeps_corpse = id == OPEN_FLOOR


## 沈王の時だけ、場の真ん中に大鐘を吊る。
func _hang_bell() -> void:
	var bell := (load(BELL) as PackedScene).instantiate() as GreatBell
	bell.defeat_flag = defeat_flag
	add_child(bell)
	bell.position = Vector3.UP * GreatBell.ABOVE_FLOOR


## 沈王の場には、隠れる物が無い。塩の柱を外し、柱の所で切れている敵の道（柱が折れた時の物）をつなぐ。
func _clear_floor() -> void:
	if boss_id != OPEN_FLOOR:
		return
	for pillar: Node in get_tree().get_nodes_in_group(SaltPillar.GROUP):
		var passage := pillar.find_children("*", "NavigationRegion3D", true, false)[0] as NavigationRegion3D
		passage.reparent(self)
		passage.enabled = true
		pillar.queue_free()
