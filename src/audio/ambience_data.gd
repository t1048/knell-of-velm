class_name AmbienceData
extends DataRow
## 環境音 1 つ。data/music.json の ambience の行（audio.md 5・7 章）。

const REQUIRED: Array[String] = ["wind", "water"]

var wind: StringName  ## assets/audio/ambience の名前
var water: StringName
var far_bell: bool = false  ## 打ち直した鐘が、遠くで時々鳴るか
var last_bell: Vector2 = Vector2.ZERO  ## 直前に打った鐘の余韻が、この秒おきに届く [最短, 最長]。0 なら無し（境の通路）
var low_bell: Vector2 = Vector2.ZERO  ## 三つ目の鐘を打った後、その 1 オクターブ下の響きが、壁越しにこの秒おきに届く。0 なら無し（塩の墓所）
var climb: Vector2 = Vector2.ZERO  ## 風の強さが変わる、主人公の足もとの高さ [下, 上] m。同じ値なら変わらない（大鐘楼だけ）
var climb_db: Vector2 = Vector2.ZERO  ## その下の高さと上の高さで、風に足す dB
var shots: Array[Dictionary] = []  ## 時々鳴る音 {"id", "wait": Vector2}。JSON では [ID, 最短の秒, 最長の秒]


static func from_dict(row_id: StringName, source: Dictionary) -> AmbienceData:
	var data := AmbienceData.new()
	data.read(row_id, source, REQUIRED)
	return data


func _read_field(key: String, value: Variant) -> void:
	if key != "shots":
		super(key, value)
		return
	if not value is Array:
		_bad(key, value)
		return
	for row: Variant in value as Array:
		var parts: Array = row if row is Array else []
		if parts.size() == 3 and parts[0] is String and parts[1] is float and parts[2] is float:
			shots.append({"id": StringName(parts[0] as String), "wait": Vector2(parts[1], parts[2])})
		else:
			_bad(key, row)
