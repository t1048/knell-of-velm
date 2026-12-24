class_name WeaponData
extends DataRow
## 武器 1 本。data/weapons.json（combat.md 8 章）。攻撃力の式は combat.md 1 章。

const REQUIRED: Array[String] = [
	"name", "power", "strength_scale", "resonance_scale", "critical", "blade_length",
	"light", "heavy", "run", "dodge",
]

var name: String  ## 画面に出す名前
var description: String
var power: float = 0.0  ## 基本値
var strength_scale: float = 0.0  ## 筋力の補正
var resonance_scale: float = 0.0  ## 共鳴の補正
var critical: float = 1.0  ## 致命の倍率
var blade_length: float = 1.0  ## 刃の長さ m
var light: Array[StringName] = []  ## 軽攻撃の技 ID。並びが連撃の順
var heavy: StringName  ## 強攻撃の技 ID
var run: StringName  ## 走り攻撃の技 ID
var dodge: StringName  ## 回避後攻撃の技 ID
var wave_mult: float = 0.0  ## 溜めた強攻撃が出す波の倍率。0 なら出さない
var wave_range: float = 0.0  ## 波の届く距離 m


static func from_dict(id: StringName, source: Dictionary) -> WeaponData:
	var data := WeaponData.new()
	data.read(id, source, REQUIRED)
	return data
