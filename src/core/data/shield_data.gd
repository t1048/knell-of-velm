class_name ShieldData
extends DataRow
## 盾。data/weapons.json（combat.md 7・8 章）。

const REQUIRED: Array[String] = ["name", "cut_physical", "cut_resonance", "cut_fire", "stability"]

var name: String  ## 画面に出す名前
var description: String
var cut_physical: float = 0.0  ## 防いだときの軽減。0.9 = 90% 減らす
var cut_resonance: float = 0.0
var cut_fire: float = 0.0
var stability: float = 0.0  ## 安定度。スタミナの消費 = 技の guard_stamina ×（1 − これ）
var guard_angle: float = 60.0  ## 防げる角度。正面からの片側の度（正面 120 度 = 60）


static func from_dict(id: StringName, source: Dictionary) -> ShieldData:
	var data := ShieldData.new()
	data.read(id, source, REQUIRED)
	return data
