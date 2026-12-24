class_name MusicData
extends DataRow
## 曲 1 つ。data/music.json の music の行（audio.md 2.4・7 章）。

const REQUIRED: Array[String] = ["stems", "layers"]

var stems: Array[StringName] = []  ## assets/audio/music の名前。全部同じ長さ。0 番が土台（探索の層）
var layers: Array[PackedFloat32Array] = []  ## set_music_layer の番号 → stems ごとの dB
var rest: Array[float] = []  ## 1 回りするごとの休み: 消す秒、休む秒、戻す秒。空なら休まない。探索の曲の印でもある
var by_boss: Dictionary[StringName, int] = {}  ## ボスの ID → 始めの層
var loop_from: float = 0.0  ## 繰り返しで戻る秒


static func from_dict(row_id: StringName, source: Dictionary) -> MusicData:
	var data := MusicData.new()
	data.read(row_id, source, REQUIRED)
	if data.layers.is_empty():
		var all := PackedFloat32Array()
		all.resize(data.stems.size())
		data.layers.append(all)
	return data


## 戦いの間だけ層を足す、探索の曲か。
func is_explore() -> bool:
	return rest.size() == 3


func _read_field(key: String, value: Variant) -> void:
	if key != "layers":
		super(key, value)
		return
	if not value is Array:
		_bad(key, value)
		return
	for row: Variant in value as Array:
		if row is Array and (row as Array).size() == stems.size():
			layers.append(PackedFloat32Array(row as Array))
		else:
			_bad(key + "（stems と同じ数の dB。stems を先に書く）", row)
