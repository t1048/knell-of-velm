class_name BreakAwayData
extends DataRow
## 軽い攻撃の連打から抜けて返す動き（combat.md 12 章）。data/enemies.json の、敵 1 種の break_away。
## distance が 0 の敵は跳ばずに盾を上げ、受けてから返す。

const REQUIRED: Array[String] = ["after", "at", "distance", "time", "moves", "near"]

var after: int = 2  ## 軽い攻撃で続けてこの回数ひるむと、抜ける
var at: float = 0.2  ## その回のひるみの、この時刻から抜ける 秒
var distance: float = 0.0  ## 跳びのく距離 m。0 なら盾を上げる
var time: float = 0.6  ## 抜け始めてから返しを始めるまでの秒。盾を上げる敵は、受けるのを待つ長さ
var moves: Array[StringName] = []  ## 抜けた後の返しの技。間合いに合う物から選ぶ
var near: Array[StringName] = []  ## moves が合わないときと、跳ぶ場所が無いときの、近い間合いの技
var approach: float = 0.0  ## 返しの技が届かないとき、これだけまでなら寄ってから返す m


static func from_dict(id: StringName, source: Dictionary) -> BreakAwayData:
	var data := BreakAwayData.new()
	data.read(id, source, REQUIRED)
	return data


## 行の中だけで分かる誤り。known は、その敵が使う技。
func check(known: Array[StringName], shielded: bool) -> void:
	if after < 1:
		_bad("after", after)
	if moves.is_empty():
		_bad("moves", moves)
	for move_id: StringName in moves + near:
		if not known.has(move_id):
			push_error("%s: 使う技（moves）にない技: %s" % [_where(), move_id])
	if distance <= 0.0 and not shielded:
		push_error("%s: distance が 0 なのに、盾（guard_chance）がない" % _where())
