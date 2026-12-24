class_name BossRuleData
extends DataRow
## 相手の動きへの答え方 1 つ。data/bosses.json の rules の 1 項目（combat.md 14 章「技の選び方」）。
## 条件がそろうと、技の間の待ちを飛ばして、moves から 1 つを出す。

const FAR := &"far"  ## distance m より離れている
const CLOSE := &"close"  ## distance m より近くにいる
const BEHIND := &"behind"  ## distance m より近く、正面から angle 度より外にいる
const DRINK := &"drink"  ## 澄み水を飲み始めた
const CHAIN := &"chain"  ## after_move を振り終えた。続けて出す
const KINDS: Array[StringName] = [FAR, CLOSE, BEHIND, DRINK, CHAIN]
const REQUIRED: Array[String] = ["on"]

var on: StringName  ## 上の 5 つのどれか
var distance: float = 0.0
var angle: float = 110.0  ## behind だけ。片側の度
var hold: float = 0.0  ## 条件が続く秒。drink では、飲み始めてから出すまでの遅れ
var moves: Array[StringName] = []  ## 出す技。空なら、今届く技のどれか
var chance: float = 1.0  ## 条件がそろうたびに 1 回だけ引く確率
var below: float = 1.0  ## 今の段階の体力の割合が、これ以下のときだけ
var phase: int = 0  ## この段階だけ。0 なら全部
var rest: float = 0.0  ## 1 度使ってから、次に使うまでの秒
var after_move: StringName  ## chain だけ


static func from_dict(id: StringName, source: Dictionary) -> BossRuleData:
	var data := BossRuleData.new()
	data.read(id, source, REQUIRED)
	if not KINDS.has(data.on):
		data._bad("on", data.on)
	return data
