class_name BellArtData
extends DataRow
## 鐘技 1 つ。data/bell_arts.json（combat.md 9 章）。時刻と体幹・属性は move の技に書く。

const REQUIRED: Array[String] = ["name", "cost", "move"]

var name: String  ## 画面に出す名前
var description: String
var cost: float = 0.0  ## 使う共鳴ゲージ
var move: StringName  ## data/moves/player.json の技 ID
var power: float = 0.0  ## 衝撃波の攻撃力（共鳴の倍率の前）。0 なら攻撃しない
var range: float = 0.0  ## 衝撃波の届く距離 m
var angle: float = 180.0  ## 衝撃波の広がり。正面からの片側の度（前方 70 度 = 35）
var speed: float = 0.0  ## 衝撃波の速さ m/秒
var height: float = 0.0  ## 衝撃波の高さ m。床から
var thickness: float = 0.0  ## 衝撃波の前後の幅 m
var duration: float = 0.0  ## 強化が続く秒。0 なら強化しない
var attack_mult: float = 1.0  ## 強化の間の攻撃力の倍率
var stamina_regen_mult: float = 1.0  ## 強化の間のスタミナの回復の倍率
var warn_time: float = 0.0  ## 強化が切れる前に合図を出す、残りの秒


static func from_dict(id: StringName, source: Dictionary) -> BellArtData:
	var data := BellArtData.new()
	data.read(id, source, REQUIRED)
	return data
