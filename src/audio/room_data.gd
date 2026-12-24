class_name RoomData
extends DataRow
## 部屋の響き 1 つ。data/audio_mix.json の rooms の行（audio.md 6.4）。

const REQUIRED: Array[String] = ["size", "damping", "predelay", "amount"]

var size: float = 0.2  ## 0〜1
var damping: float = 0.6  ## 0〜1。大きいほど高い音が早く消える
var predelay: float = 20.0  ## ミリ秒
var amount: float = 0.0  ## 響きの量 0〜1。原音は常に 1


static func from_dict(row_id: StringName, source: Dictionary) -> RoomData:
	var data := RoomData.new()
	data.read(row_id, source, REQUIRED)
	return data
