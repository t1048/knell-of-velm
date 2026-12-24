class_name PropTrack
extends RefCounted
## 体の動きに合わせて物が動く量の表 1 本（扉・綱・丸太・梃子）。手と同じ式から Blender が書き出した
## assets/characters/<ID>/<ID>_clips.json の clips.<クリップ>.props.<名前>。別の曲線を作ると、手と物が離れる。

const PATH := "res://assets/characters/%s/%s_clips.json"

static var _files: Dictionary[StringName, Dictionary] = {}

var _keys := PackedVector2Array()  ## x = 秒、y = 値


## 無ければ push_error を出し、いつも 0 を返す表になる。
static func find(clip: StringName, prop: StringName, character: StringName = &"player") -> PropTrack:
	var track := PropTrack.new()
	var rows: Variant = _read(character).get(clip, {}).get("props", {}).get(prop)
	if not rows is Array:
		push_error("PropTrack: 表が無い: %s/%s/%s" % [character, clip, prop])
		return track
	for row: Array in rows:
		track._keys.append(Vector2(row[0], row[1]))
	return track


## time 秒の値。表の外は端の値のまま。
func sample(time: float) -> float:
	if _keys.is_empty():
		return 0.0
	for index: int in range(1, _keys.size()):
		if time <= _keys[index].x:
			var from := _keys[index - 1]
			return remap(maxf(time, from.x), from.x, _keys[index].x, from.y, _keys[index].y)
	return _keys[-1].y


static func _read(character: StringName) -> Dictionary:
	if not _files.has(character):
		var path := PATH % [character, character]
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
		_files[character] = data.get("clips", {}) if data is Dictionary else {}
	return _files[character]
