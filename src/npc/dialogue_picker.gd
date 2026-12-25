class_name DialoguePicker
extends RefCounted
## 1 人が次に話す会話を、印から選ぶ（story.md 4.1）。上から順に見て、最初に当てはまった物:
##   初対面（first）→ 条件を満たすいちばん後ろの段階（stage）→ 小話（aside）→ 今の段階の繰り返し
## 段階は、前の番号を聞き逃していてもさかのぼらない。並びは data/text/dialogue.json の順。
## 前置き（lead）は、条件を満たす間、選んだ会話の前に続けて出る。

## 1 行目の前に鳴らす合図（sfx・times・wait）。
const CUES: Dictionary[StringName, Dictionary] = {
	&"pilgrim_name": { "sfx": &"chest_bell", "times": [0.12, 0.44, 0.76], "wait": 1.1 },
}

var _rows: Dictionary[StringName, Dictionary] = {}  ## この人がこの場所で話せる物。繰り返しは除く
var _turns: Dictionary[StringName, int] = {}  ## 繰り返しを出した回数。会話ごとに _r1 から始める


func _init(who: StringName, place: StringName) -> void:
	for id: StringName in DataDB.get_ids(&"dialogue"):
		var row := DataDB.get_dialogue(id)
		if row["who"] == String(who) and row["kind"] != "repeat" and (not row.has("places") or row["places"].has(String(place))):
			_rows[id] = row


## 今の会話。話すことが無ければ空。
func pick() -> StringName:
	var now: StringName = &""  # 今の段階。段階が無ければ初対面
	for id: StringName in _rows:
		match _rows[id]["kind"]:
			"first":
				if not _is_heard(id):
					return id
				if now == &"":
					now = id
			"stage":
				if _is_met(id):
					now = id
	if now != &"" and not _is_heard(now):
		return now
	for id: StringName in _rows:
		if _rows[id]["kind"] == "aside" and _is_met(id) and not _is_heard(id):
			return id
	var repeats: Array = _rows[now].get("repeats", []) if now != &"" else []
	return StringName(repeats[_turns.get(now, 0) % repeats.size()] as String) if not repeats.is_empty() else &""


## 会話の文。前置きがあれば、その後に続ける。
func get_lines(id: StringName) -> Array[String]:
	var lines: Array[String] = []
	for lead: StringName in _rows:
		if _rows[lead]["kind"] == "lead" and _is_met(lead):
			lines.append_array(_rows[lead]["lines"])
	lines.append_array(DataDB.get_dialogue(id).get("lines", []))
	return lines


## 1 行目の前に鳴らす合図（sfx・times・wait）。無ければ空。
func get_cue(id: StringName) -> Dictionary:
	return CUES.get(id, {})


## 聞き終えた。印を立てる。繰り返しは、次の文へ進めるだけ。
func finish(id: StringName) -> void:
	var row := DataDB.get_dialogue(id)
	if row.has("flag"):
		GameState.set_flag(StringName(row["flag"] as String))
	for base: StringName in _rows:
		if _rows[base].get("repeats", []).has(String(id)):
			_turns[base] = _turns.get(base, 0) + 1


func _is_heard(id: StringName) -> bool:
	return _rows[id].has("flag") and _has(_rows[id]["flag"])


func _is_met(id: StringName) -> bool:
	return _rows[id].get("needs", []).all(_has) and not _rows[id].get("unless", []).any(_has)


func _has(flag: String) -> bool:
	return GameState.has_flag(StringName(flag))
