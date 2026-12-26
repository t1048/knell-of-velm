class_name EnemyData
extends DataRow
## 敵 1 種。data/enemies.json（combat.md 12・13 章）。技の攻撃力・距離・重みは data/moves/<ID>.json。
## 既定値は combat.md 12 章の共通の値。

const REQUIRED: Array[String] = [
	"name", "health", "poise", "walk_speed", "run_speed", "height", "echoes", "moves",
]

var name: String
var health: float = 1.0  ## 区域の倍率の前
var poise: float = 1.0
var poise_regen_delay: float = 6.0  ## 最後に当たってから体幹が戻り始めるまでの秒
var poise_regen: float = 20.0  ## 体幹の戻り。毎秒
var stagger_time: float = 2.6  ## 体幹が崩れて致命を受ける秒
var break_time: float = -1.0  ## 体幹が 0 になった時の大よろけの秒。0 以上なら崩れで正面の致命を受けない。負なら stagger_time で受ける
var cut_physical: float = 0.0  ## 軽減。0.1 = 10% 減らす。負なら弱点
var cut_resonance: float = 0.0
var cut_fire: float = 0.0
var walk_speed: float = 0.0  ## m/s
var run_speed: float = 0.0  ## m/s
var turn_speed: float = 180.0  ## 向きを変える速さ。度/秒
var attack_turn_speed: float = -1.0  ## 予備動作の間の、向きを変える速さ。負なら turn_speed と同じ。度/秒
var height: float = 1.8  ## 身長 m
var echoes: int = 0  ## 倒すと得る残響。区域の倍率の前
var moves: Array[StringName] = []  ## 使う技 ID
var keep_distance: Vector2 = Vector2(0.0, 3.0)  ## 保とうとする間合い m。x = 最小、y = 最大
var wait: Vector2 = Vector2(0.6, 1.6)  ## 技の硬直の後に待つ秒。x = 最短、y = 最長
var sight_range: float = 14.0
var sight_angle: float = 55.0  ## 視界。正面からの片側の度（110 度 = 55）
var hear_run: float = 6.0  ## 走りが聴こえる距離 m
var hear_walk: float = 2.0  ## 歩きが聴こえる距離 m
var wake_range: float = 4.0  ## 伏せた敵が起きる距離 m
var leash_range: float = 28.0  ## 出現位置からこれより離れたら戻る m
var lose_time: float = 5.0  ## 見えないまま追う秒
var call_range: float = 5.0  ## 気づいたとき、この距離の仲間へ知らせる m
var run_beyond: float = 5.0  ## 相手がこれより遠ければ走って追う m
var weave: float = 0.0  ## 歩いて寄るときの、左右へのよろめき。片側の度
var voice: StringName  ## 声の音 ID の頭。folk なら folk_alert と folk_idle を鳴らす。空なら鳴らさない
var guard_chance: float = 0.0  ## 正面の軽攻撃を防ぐ確率。盾を持つ敵だけ
var guard_angle: float = 60.0  ## 盾で防げる角度。正面からの片側の度
var counter_chance: float = 0.0  ## 盾で防いだ直後に打ち返す確率
var seize_chance: float = 0.0  ## 間合いを取って待つ間、相手の隙（振り終わり・飲む・盾を崩された）に踏み込む確率
var spread_share: float = 1.0  ## 仲間と詰まったとき、ずれる割合。小さいほど正面に残り、仲間が横へ回る
var flinches: bool = true  ## 軽い攻撃でひるむか
var break_away: BreakAwayData  ## 軽い攻撃の連打から抜けて返す動き。無ければ null（抜けない）
var critical_range: float = 1.9  ## 正面の致命が届く距離 m
var critical_gap: Vector2 = Vector2(1.1, 0.9)  ## 致命の間の、2 体の体の中心の間 m。x = 正面、y = 背後
var can_backstab: bool = true  ## 背後攻撃を受けるか
var back_mult: float = 1.0  ## 背後からの通常攻撃の倍率
var hit_fx: StringName = &"splash"  ## 当たったときの効果。塩の敵は salt_burst
var special: Dictionary[StringName, float] = {}  ## その敵のコードだけが読む数値（火の玉の速さなど）


static func from_dict(id: StringName, source: Dictionary) -> EnemyData:
	var data := EnemyData.new()
	data.read(id, source, REQUIRED)
	if data.break_away != null:
		data.break_away.check(data.moves, data.guard_chance > 0.0)
	return data


func _read_field(key: String, value: Variant) -> void:
	if key != "break_away":
		super(key, value)
	elif value is Dictionary:
		break_away = BreakAwayData.from_dict(StringName("%s.%s" % [id, key]), value as Dictionary)
	else:
		_bad(key, value)
