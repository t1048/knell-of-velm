extends BossBase
## 検証用のボス。STUB: BOS-1 … ガルム（BOS-2）ができたら、このフォルダと data/regions.json の sample_boss を消してよい。
## 体・技・演出はガルムの物を借り、段階だけを sample_boss.json の 3 つ（始め・体力の続き・自分の体力）に替える。

const PHASES := "res://src/bosses/sample_boss/sample_boss.json"
const LENDER := &"garum"


func _find_data() -> EnemyData:
	var data := DataDB.get_boss(LENDER).copy()
	var source: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PHASES))
	data.phases = []
	for row: Dictionary in source["phases"]:
		data.phases.append(BossPhaseData.from_dict(StringName("sample_boss#%d" % (data.phases.size() + 1)), row))
	return data


func play_cue(_cue_name: StringName, _value: String) -> void:
	pass
