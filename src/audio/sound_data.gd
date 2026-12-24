class_name SoundData
extends DataRow
## 効果音 1 つ。data/sounds.json の行（audio.md 7 章）。

const REQUIRED: Array[String] = ["files", "reach"]
const FLAT := &"flat"
const WIDE := &"wide"

var files: Array[StringName] = []  ## assets/audio/sfx の名前。鳴らすたびに違う物を選ぶ
var reach: StringName  ## near・mid・far・wide・flat
@warning_ignore("shadowed_global_identifier")
var max: int = 2  ## 同じ ID が重なってよい数。超えたら古い方を止める
var priority: int = 3  ## 5 が最も強い
var volume: float = 0.0  ## dB
var pitch: float = 0.0  ## 高さの揺らぎの片側。0.04 = ±4%
var gap: float = 0.05  ## この秒の中で 2 回目は鳴らさない
var loop: bool = false
var duck: Array[float] = []  ## 曲と環境音を下げる: dB、続く秒、戻す秒、（省ける）環境音の dB


static func from_dict(row_id: StringName, source: Dictionary) -> SoundData:
	var data := SoundData.new()
	data.read(row_id, source, REQUIRED)
	if data.files.is_empty():
		push_error("%s: files が空" % row_id)
	if not data.duck.is_empty() and data.duck.size() < 3:
		push_error("%s: duck は [dB, 続く秒, 戻す秒]" % row_id)
		data.duck.clear()
	return data
