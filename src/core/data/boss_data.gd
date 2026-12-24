class_name BossData
extends EnemyData
## ボス 1 体。data/bosses.json（combat.md 14 章）。
## health・poise・moves・wait は phases に書く。読んだ後は 1 段階目の値が入る。

const BOSS_REQUIRED: Array[String] = [
	"name", "walk_speed", "run_speed", "height", "echoes", "phases",
]
const PHASE_KEYS: Array[String] = ["health", "poise", "moves", "wait"]

var phases: Array[BossPhaseData] = []  ## 並びが段階の順
var music: StringName = &"boss"  ## 曲 ID
var parry_poise: float = 0.4  ## 受け流されて減る体幹。最大に対する割合
var punish_chance: float = 0.3  ## 澄み水を飲み始めたときに技を選ぶ確率
var punish_delay: float = 0.35  ## そのときの遅れ。秒
var repeat_weight: float = 0.4  ## 直前と同じ技の重みに掛ける。3 回は続けない
var rules: Array[BossRuleData] = []  ## 離れて休む・懐に居続けるなどへの答え方
var intro: BossSceneData  ## 登場。無ければ null（すぐ始まる）
var defeat: BossSceneData  ## 撃破。無ければ null（知らせと霧だけ）


func _init() -> void:
	# ボスに共通の既定値（combat.md 7 章）。
	critical_range = 2.6
	critical_gap.x = 1.6
	can_backstab = false
	back_mult = 1.2


static func from_dict(id: StringName, source: Dictionary) -> BossData:
	var data := BossData.new()
	data.read(id, source, BOSS_REQUIRED)
	if not data.phases.is_empty():
		var first := data.phases[0]
		data.health = first.health
		data.poise = first.poise
		data.moves = first.moves
		data.wait = first.wait
	return data


## 体ごとの写し。段階が変わると、BossBase が自分の写しの速さや技を書き替える。
func copy() -> BossData:
	var data := BossData.new()
	data.id = id
	for key: String in get_keys():
		data.set(key, get(key))
	return data


func _read_field(key: String, value: Variant) -> void:
	if PHASE_KEYS.has(key):
		push_error("%s: %s は phases の中に書く" % [_where(), key])
	elif key == "phases":
		_read_phases(value)
	elif key == "rules" and value is Array:
		for item: Variant in value as Array:
			if item is Dictionary:
				rules.append(BossRuleData.from_dict(StringName("%s.rules#%d" % [id, rules.size() + 1]), item as Dictionary))
			else:
				_bad(key, item)
	elif key in ["intro", "defeat"] and value is Dictionary:
		set(key, BossSceneData.from_dict(StringName("%s.%s" % [id, key]), value as Dictionary))
	else:
		super(key, value)


func _read_phases(value: Variant) -> void:
	if not value is Array or (value as Array).is_empty():
		_bad("phases", value)
		return
	for item: Variant in value as Array:
		if item is Dictionary:
			var phase_id := StringName("%s#%d" % [id, phases.size() + 1])
			phases.append(BossPhaseData.from_dict(phase_id, item as Dictionary))
		else:
			_bad("phases", item)
