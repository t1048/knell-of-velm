class_name InteractData
extends DataRow
## 物の使い方 1 種類: 立つ位置、体の動き、物へ知らせる時刻。data/player.json の interactions（characters.md 5.2i）。
## 物（Interactable）は action にこの ID を書くだけでよい。

var clip: StringName  ## 体の動き。空なら、その場で物を向くだけ（読む・話す・開かない扉）
var use: StringName  ## 物へ知らせる時刻。clip の events にある ["use", この値]。clip が空なら、向き終えた時
var stand: Vector2  ## 立つ位置 m。物の原点から、x = 体の右、y = 手前（物の +Z）。体は物の −Z を向く。clip が空なら y だけを使い、今いる向きのまま、この間を取って向き合う（話す相手）
var raise: float = 0.0  ## 見た目だけを上げる高さ m（当たりの無い台）
var reach: float = 0.9  ## 立つ位置（clip が空か any_side なら物の原点）から、この半径 m に入ると選べる
var both_sides: bool = false  ## 裏からも同じように使える（扉）
var any_side: bool = false  ## どの向きからでも使える（拾い物）
var free_at: float = INF  ## この秒から、移動・回避・攻撃へ移れる。書かなければ終わりまで
var hold: StringName  ## clip の後、Player.stand_up か操作があるまで続けるループ（ひざまずく）
var after: StringName  ## 最後に再生する動き（立ち上がる）
var safe: bool = false  ## 知らせた後は、終わるまで攻撃を受けない
var weapons: bool = true  ## false なら、使う間は剣と盾を見せない


static func from_dict(id: StringName, source: Dictionary) -> InteractData:
	var data := InteractData.new()
	var required: Array[String] = ["reach"]
	if source.has("clip"):
		required.append_array(["use", "stand"])
	data.read(id, source, required)
	return data
