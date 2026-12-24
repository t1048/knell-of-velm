class_name BossSceneData
extends DataRow
## ボスの演出 1 本: 登場・段階の変わり目・撃破（story.md 9.1・9.2）。data/bosses.json の intro・defeat・phases の scene。
## 流すのは BossScenePlayer。時刻は演出の始まりからの秒。


## カメラ 1 つ。点は [右, 上, 前] m で、of の足元と向きから測る。
class Shot:
	var at: float = 0.0
	var of: StringName = &"boss"  ## boss … ボスから。前 = ボスの正面。player … 主人公から。前 = 主人公の正面。view … ボスから。前 = 始まりのカメラの側。arena … 場の中心から。前 = ボスの側
	var eye: Vector3
	var eye_to: Vector3  ## 次の shot まで（最後は演出の終わりまで）に、ここへ動く。書かなければ動かない
	var look: Vector3
	var look_to: Vector3
	var fov: float = 45.0
	var blend: float = 0.0  ## 前の絵から移る秒。0 なら切り替える


const SHOT_KEYS: Array[String] = ["at", "of", "eye", "eye_to", "look", "look_to", "fov", "blend"]
const ORIGINS: Array[StringName] = [&"boss", &"player", &"view", &"arena"]

var clip: StringName  ## 演出の間のボスの動き。撃破では使わない（death が先に始まっている）
var seconds: float = 0.0  ## 演出の長さ
var camera_until: float = 0.0  ## この秒でカメラを返す。0 なら演出の終わり
var blend_out: float = 0.6  ## カメラを返すのに掛ける秒
var shots: Array[Shot] = []  ## 時刻の順
var cues: Array[Dictionary] = []  ## {"time", "name", "value"}。名前は BossScenePlayer と src/bosses/README.md


static func from_dict(id: StringName, source: Dictionary) -> BossSceneData:
	var data := BossSceneData.new()
	data.read(id, source, ["seconds"])
	return data


func _read_field(key: String, value: Variant) -> void:
	if key == "cues":
		cues = MoveData.parse_events("%s の cues" % _where(), value)
		cues.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["time"] < b["time"])
	elif key == "shots":
		for item: Variant in value if value is Array else []:
			if item is Dictionary:
				shots.append(_read_shot(item as Dictionary))
			else:
				_bad(key, item)
	else:
		super(key, value)


func _read_shot(source: Dictionary) -> Shot:
	var shot := Shot.new()
	for key: Variant in source:
		if not SHOT_KEYS.has(str(key)):
			push_error("%s: shots の知らないキー %s" % [_where(), key])
	shot.at = float(source.get("at", 0.0))
	shot.of = StringName(str(source.get("of", "boss")))
	shot.fov = float(source.get("fov", shot.fov))
	shot.blend = float(source.get("blend", 0.0))
	shot.eye = _to_point("eye", source.get("eye"))
	shot.look = _to_point("look", source.get("look"))
	shot.eye_to = _to_point("eye_to", source.get("eye_to", source.get("eye")))
	shot.look_to = _to_point("look_to", source.get("look_to", source.get("look")))
	if not ORIGINS.has(shot.of):
		_bad("of", shot.of)
	return shot


func _to_point(key: String, value: Variant) -> Vector3:
	if value is Array and (value as Array).size() == 3:
		return Vector3(float(value[0]), float(value[1]), float(value[2]))
	_bad(key, value)
	return Vector3.ZERO
