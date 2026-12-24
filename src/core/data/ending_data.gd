class_name EndingData
extends DataRow
## 結末 1 つの秒の表（story.md 9.3〜9.6）。data/endings.json の 1 行。時刻は、曲の頭（一つ目の音）を 0.0 とした秒。
## 書き方は src/ui/ending/README.md。流すのは EndingScreen（時計・言葉）と EndingStage（場面・カメラ・合図）。


## 画 1 つ。次の画の始まりまで続く。点は、場面（EndingSet）の中の m。
class Shot:
	var at: float = 0.0
	var set_id: StringName  ## sets の名前
	var cast: PackedStringArray = []  ## 見せる人と物の組（場面の Cast の子の名前）
	var air: String = ""  ## 光と空（場面の Airs の子の名前）
	var eye: Vector3
	var eye_to: Vector3
	var look: Vector3
	var look_to: Vector3
	var fov: float = 40.0
	var dip: Vector2  ## 暗がりから現れる。x = この画の前に暗くなる秒、y = 始まってから明ける秒。0 なら切り替える


## 言葉の並び。1 枚ずつ、同じ秒だけ出す。
class Words:
	var at: float = INF
	var each: float = 0.0
	var keys: Array[StringName] = []

	func get_end() -> float:
		return at + each * keys.size()


const SHOT_KEYS: Array[String] = ["at", "set", "cast", "air", "eye", "eye_to", "look", "look_to", "fov", "dip"]
const CUE_KINDS: Array[String] = ["sfx", "fx", "feel", "call"]

var starts: float = 0.0  ## 明け始める時刻。負
var ends: float = 0.0  ## 制作の表示が終わる時刻
var music: StringName = &"ending"
var layer: int = 0  ## 曲の層（audio.md 2.4）
var sets: Dictionary[StringName, String] = {}  ## 名前 → 場面のパス
var shots: Array[Shot] = []  ## 時刻の順
var cues: Array[Dictionary] = []  ## {"at", "kind", "value", "args"}。時刻の順
var texts := Words.new()
var credits := Words.new()


static func from_dict(row_id: StringName, source: Dictionary) -> EndingData:
	var data := EndingData.new()
	data.read(row_id, source, ["starts", "ends", "sets", "shots", "texts", "credits"])
	data._check()
	return data


## その時刻の画の番号。始まる前は 0。
func find_shot(time: float) -> int:
	var index := 0
	while index + 1 < shots.size() and shots[index + 1].at <= time:
		index += 1
	return index


func get_shot_end(index: int) -> float:
	return shots[index + 1].at if index + 1 < shots.size() else ends


func _read_field(key: String, value: Variant) -> void:
	match key:
		"shots":
			for item: Variant in value if value is Array else []:
				if item is Dictionary:
					shots.append(_read_shot(item as Dictionary))
				else:
					_bad(key, item)
		"cues":
			for item: Variant in value if value is Array else []:
				_read_cue(item)
			cues.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["at"] < b["at"])
		"texts":
			texts = _read_words(key, value)
		"credits":
			credits = _read_words(key, value)
		_:
			super(key, value)


func _read_shot(source: Dictionary) -> Shot:
	var shot := Shot.new()
	for key: Variant in source:
		if not SHOT_KEYS.has(str(key)):
			push_error("%s: shots の知らないキー %s" % [_where(), key])
	shot.at = float(source.get("at", 0.0))
	shot.set_id = StringName(str(source.get("set", "")))
	shot.cast = PackedStringArray(source.get("cast", []))
	shot.air = str(source.get("air", ""))
	shot.fov = float(source.get("fov", shot.fov))
	shot.eye = _to_point("eye", source.get("eye"))
	shot.look = _to_point("look", source.get("look"))
	shot.eye_to = _to_point("eye_to", source.get("eye_to", source.get("eye")))
	shot.look_to = _to_point("look_to", source.get("look_to", source.get("look")))
	var dip: Variant = _convert(source.get("dip", [0, 0]), TYPE_VECTOR2)
	if dip == null:
		_bad("dip", source["dip"])
	else:
		shot.dip = dip
	return shot


## [秒, 種類, 名前, 値…]。種類は sfx（音の ID）・fx（効果の ID, x, y, z, 大きさ）・feel（振動）・call（場面/組/物, 関数, 値…）。
func _read_cue(row: Variant) -> void:
	if row is Array and (row as Array).size() >= 3 and row[0] is float and CUE_KINDS.has(str(row[1])):
		cues.append({"at": float(row[0]), "kind": StringName(str(row[1])), "value": str(row[2]), "args": (row as Array).slice(3)})
	else:
		_bad("cues", row)


func _read_words(key: String, value: Variant) -> Words:
	var words := Words.new()
	if not value is Dictionary or not (value as Dictionary).has_all(["at", "each", "keys"]):
		_bad(key, value)
		return words
	words.at = float(value["at"])
	words.each = float(value["each"])
	for each_key: Variant in value["keys"]:
		words.keys.append(StringName(str(each_key)))
	return words


func _to_point(key: String, value: Variant) -> Vector3:
	if value is Array and (value as Array).size() == 3:
		return Vector3(float(value[0]), float(value[1]), float(value[2]))
	_bad(key, value)
	return Vector3.ZERO


func _check() -> void:
	for index: int in shots.size():
		if not sets.has(shots[index].set_id):
			push_error("%s: shots[%d] の set が sets に無い: %s" % [_where(), index, shots[index].set_id])
		if index > 0 and shots[index].at <= shots[index - 1].at:
			push_error("%s: shots[%d] の at が時刻の順でない" % [_where(), index])
	if texts.get_end() > credits.at + 0.001 or credits.get_end() > ends + 0.001:
		push_error("%s: 言葉が重なるか、ends を過ぎる" % _where())
