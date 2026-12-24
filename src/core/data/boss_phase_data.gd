class_name BossPhaseData
extends DataRow
## ボスの段階 1 つ。data/bosses.json の phases の 1 項目（combat.md 14 章）。

const REQUIRED: Array[String] = ["health", "poise", "moves"]

var health: float = 1.0
var poise: float = 1.0
var moves: Array[StringName] = []  ## この段階で使う技 ID
var unlock_below: Dictionary[StringName, float] = {}  ## 技 ID → この段階の体力の割合がこれ以下で使う
var weights: Dictionary[StringName, float] = {}  ## 技 ID → 抽選の重み。書かなければ技の weight_ai
var wait: Vector2 = Vector2(0.5, 1.2)  ## 技の間の秒。x = 最短、y = 最長
var camera_distance: float = 6.0  ## ロックオン中のカメラの距離 m


static func from_dict(id: StringName, source: Dictionary) -> BossPhaseData:
	var data := BossPhaseData.new()
	data.read(id, source, REQUIRED)
	return data
