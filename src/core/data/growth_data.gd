class_name GrowthData
extends DataRow
## 主人公の能力・費用・回復・ゲージの係数。data/growth.json（combat.md 1・3・7・9 章）。
## 「_soft」は stat_soft を超えた分の 1 あたり。式は combat.md 1 章。

const REQUIRED: Array[String] = [
	"stat_start", "stat_soft", "stat_max",
	"health_base", "health_per", "health_per_soft",
	"stamina_base", "stamina_per", "stamina_per_soft", "stamina_regen",
	"poise_base", "poise_per",
	"level_cost_base", "level_cost_rate", "upgrade_shards", "upgrade_echoes",
]

var stat_start: int = 10  ## 始めの能力。式の基準でもある
var stat_soft: int = 20
var stat_max: int = 30
var health_base: float = 1.0
var health_per: float = 0.0
var health_per_soft: float = 0.0
var stamina_base: float = 1.0
var stamina_per: float = 0.0
var stamina_per_soft: float = 0.0
var stamina_regen: float = 0.0  ## 毎秒
var stamina_regen_delay: float = 0.45  ## Stamina.regen_delay に入れる
var stamina_empty_delay: float = 0.9  ## Stamina.empty_delay に入れる
var stamina_guard_scale: float = 0.35  ## ガード中の回復の倍率
var poise_base: float = 1.0
var poise_per: float = 0.0
var poise_regen_delay: float = 3.0
var poise_regen: float = 1000.0  ## 毎秒。「3 秒で全快」なので一気に戻す
var weapon_stat_per: float = 0.02  ## 能力の補正 1 あたりの攻撃力
var weapon_level_per: float = 0.12  ## 強化 1 段階あたりの攻撃力
var art_power_per: float = 0.04  ## 共鳴 1 あたりの鐘技の威力
var resonance_max: float = 100.0  ## 共鳴ゲージ
var resonance_gain_per: float = 0.01  ## 共鳴 1 あたりの、得るゲージの増え方
var resonance_light: float = 6.0  ## 軽攻撃の命中で得るゲージ
var resonance_heavy: float = 10.0
var resonance_parry: float = 30.0
var resonance_critical: float = 20.0
var backstab_mult: float = 0.85  ## 背後攻撃。致命の倍率に掛ける
var level_cost_base: float = 0.0  ## 費用 = base × rate^(レベル − 1)
var level_cost_rate: float = 1.0
var level_cost_round: int = 10  ## 費用を丸める単位
var upgrade_shards: Array[int] = []  ## 武器の強化 +1 からの鐘片
var upgrade_echoes: Array[int] = []  ## 武器の強化 +1 からの残響
var heal_start: int = 3  ## 澄み水の初期の数
var heal_max: int = 7
var heal_ratio: float = 0.45  ## 1 回で戻る量。最大体力に対する割合
var heal_time: float = 0.5  ## 戻り切るまでの秒


static func from_dict(id: StringName, source: Dictionary) -> GrowthData:
	var data := GrowthData.new()
	data.read(id, source, REQUIRED)
	return data


# --- 式（combat.md 1 章）。今の値は GameState が渡す ---

func get_health(vitality: int) -> float:
	return health_base + _grow(vitality, health_per, health_per_soft)


func get_stamina(endurance: int) -> float:
	return stamina_base + _grow(endurance, stamina_per, stamina_per_soft)


func get_poise(endurance: int) -> float:
	return poise_base + poise_per * (endurance - stat_start)


func get_weapon_power(weapon: WeaponData, level: int, strength: int, resonance: int) -> float:
	return weapon.power * (1.0 + weapon_level_per * level) * (1.0 + weapon_stat_per
			* (weapon.strength_scale * (strength - stat_start) + weapon.resonance_scale * (resonance - stat_start)))


## 鐘技の威力に掛ける倍率。
func get_art_scale(resonance: int) -> float:
	return 1.0 + art_power_per * (resonance - stat_start)


## 得る共鳴ゲージに掛ける倍率。
func get_gain_scale(resonance: int) -> float:
	return 1.0 + resonance_gain_per * (resonance - stat_start)


## level から次のレベルへ上がる費用。
func get_level_cost(level: int) -> int:
	return roundi(level_cost_base * pow(level_cost_rate, level - 1) / level_cost_round) * level_cost_round


## 能力が stat_start を超えた分の増え方。stat_soft からは緩やかになる。
func _grow(stat: int, per: float, per_soft: float) -> float:
	return per * (mini(stat, stat_soft) - stat_start) + per_soft * maxi(stat - stat_soft, 0)
