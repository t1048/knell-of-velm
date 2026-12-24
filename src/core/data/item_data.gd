class_name ItemData
extends DataRow
## 道具 1 つ。data/items.json（ID は architecture.md 6.3）。

const REQUIRED: Array[String] = ["name", "description", "kind"]
const KINDS: Array[StringName] = [
	&"material",  # 鐘片
	&"echo",  # 残響の欠片。使うと echoes を得る
	&"vessel",  # 澄み水の最大 +1
	&"key",
	&"note",  # 記録。本文は data/text/notes.json の同じ ID
	&"weapon",  # 武器の拾い物。ID は weapons.json と同じ
	&"art",  # 鐘技の拾い物。ID は bell_arts.json と同じ
]

var name: String
var description: String
var kind: StringName
var echoes: int = 0  ## 使うと得る残響
var sell_price: int = 0  ## 売値。0 なら売れない


static func from_dict(id: StringName, source: Dictionary) -> ItemData:
	var data := ItemData.new()
	data.read(id, source, REQUIRED)
	if source.has("kind") and not KINDS.has(data.kind):
		data._bad("kind", source["kind"])
	return data
