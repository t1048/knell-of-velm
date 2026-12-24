class_name BossPhaseData
extends DataRow
## ボスの段階 1 つ。data/bosses.json の phases の 1 項目（combat.md 14 章）。
## 始まり方は 2 通り: 前の段階の体力が尽きて、自分の health で始まる／start_below を書いて、前の段階の体力の続きで始まる。

const REQUIRED: Array[String] = ["health", "poise", "moves"]
const REQUIRED_SHARED: Array[String] = ["moves"]  ## start_below を書いた段階

var health: float = 0.0
var poise: float = 0.0  ## 0 なら前の段階のまま
var start_below: float = 0.0  ## 前の段階の体力の割合がこれ以下になったら始まる。0 なら、尽きたら始まる
var clip: StringName  ## 変わり目の動き。その間は無敵。空なら、その場で変わる
var clip_from: float = 0.0  ## clip を途中から始める秒
var scene: BossSceneData  ## 変わり目の演出。無ければ null（操作を止めない）
var moves: Array[StringName] = []  ## この段階で使う技 ID
var unlock_below: Dictionary[StringName, float] = {}  ## 技 ID → この段階の体力の割合がこれ以下で使う
var weights: Dictionary[StringName, float] = {}  ## 技 ID → 抽選の重み。書かなければ技の weight_ai
var wait: Vector2 = Vector2(0.5, 1.2)  ## 技の間の秒。x = 最短、y = 最長
var walk_speed: float = 0.0  ## m/s。下の 4 つは、0 なら前の段階のまま
var run_speed: float = 0.0
var turn_speed: float = 0.0  ## 度/秒
var keep_distance: Vector2  ## 保つ間合い m
var camera_distance: float = 6.0  ## ロックオン中のカメラの距離 m


static func from_dict(id: StringName, source: Dictionary) -> BossPhaseData:
	var data := BossPhaseData.new()
	data.read(id, source, REQUIRED_SHARED if source.has("start_below") else REQUIRED)
	return data


## 自分の体力を持つか。false なら、前の段階の体力の続き。
func has_own_health() -> bool:
	return start_below <= 0.0


func _read_field(key: String, value: Variant) -> void:
	if key == "scene" and value is Dictionary:
		scene = BossSceneData.from_dict(StringName("%s.scene" % id), value as Dictionary)
	else:
		super(key, value)
