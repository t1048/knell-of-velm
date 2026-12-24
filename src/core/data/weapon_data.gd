class_name WeaponData
extends DataRow
## 武器 1 本。data/weapons.json（combat.md 8 章）。攻撃力の式は combat.md 1 章。

const REQUIRED: Array[String] = [
	"name", "power", "strength_scale", "resonance_scale", "critical", "blade_length", "stop_distance",
	"light", "heavy", "run", "dodge",
]

var name: String  ## 画面に出す名前
var description: String
var power: float = 0.0  ## 基本値
var strength_scale: float = 0.0  ## 筋力の補正
var resonance_scale: float = 0.0  ## 共鳴の補正
var critical: float = 1.0  ## 致命の倍率
var blade_length: float = 1.0  ## 握りから刃先まで m
var blade_radius: float = 0.08  ## 判定の厚みの片側 m
var blade_edge: Vector2 = Vector2.ZERO  ## 判定の幅。握りの軸から x = 背の側へ、y = 刃の側へ m。0 なら軸に沿った丸い棒
var stop_distance: float = 0.9  ## 技の前進が止まる、相手の手前 m
var shaft_length: float = 0.0  ## 握りからここまでは柄で、効きが弱い m。0 なら全部が刃
var shaft_mult: float = 1.0  ## 柄で当たったときの、ダメージ・体幹・停止の倍率
var grip: Vector2 = Vector2.ZERO  ## ほかの武器と共用の動きでの持ち方。x = 握りの中で起こす角度 度、y = 手を先の側へずらす m
var grips: Dictionary[StringName, Vector2] = {}  ## クリップごとの持ち方。書いていなければ grip。この武器だけの技は、いつも 0
var light: Array[StringName] = []  ## 軽攻撃の技 ID。並びが連撃の順
var heavy: StringName  ## 強攻撃の技 ID
var run: StringName  ## 走り攻撃の技 ID
var dodge: StringName  ## 回避後攻撃の技 ID
var wave_mult: float = 0.0  ## 溜めた強攻撃が出す波の倍率。0 なら出さない
var wave_range: float = 0.0  ## 波の届く距離 m
var wave_angle: float = 0.0  ## 波の広がり。正面からの片側の度
var wave_speed: float = 0.0  ## m/秒
var wave_height: float = 0.0  ## m
var wave_thickness: float = 0.0  ## 前後の幅 m
var wave_poise: float = 0.0  ## 波の体幹ダメージ


static func from_dict(id: StringName, source: Dictionary) -> WeaponData:
	var data := WeaponData.new()
	data.read(id, source, REQUIRED)
	return data
