class_name NpcData
extends DataRow
## 話せる人 1 人。data/npcs.json（ID は architecture.md 6.3）。会話そのものは data/text/dialogue.json。

const REQUIRED: Array[String] = ["name", "loop", "talk", "body", "eye"]

var name: StringName  ## 会話の板に出す名前。ui.json のキー
var loop: StringName  ## いつもの仕事のクリップ
var talk: StringName  ## 話している間のクリップ
var opens: StringName  ## 会話を最後まで聞いた後に開く画面。空なら何も開かない
var menu: Dictionary[StringName, StringName] = {}  ## 会話の終わりに選ぶ物。画面の ID → 文言のキー。並びが画面の順で、最後は「離れる」（leave）
var body: Vector2  ## 当たりの筒。半径と高さ m
var eye: float  ## 顔の高さ m。視線とカメラの目当て
var head_turn: float = 50.0  ## 首を向けられる角度 度。正面からの片側
var notice: float = 4.5  ## これより近づくと、一度だけ顔を上げて見る m
var startle: float = 1.2  ## 斬られたとき、手を止めている秒


static func from_dict(id: StringName, source: Dictionary) -> NpcData:
	var data := NpcData.new()
	data.read(id, source, REQUIRED)
	return data
