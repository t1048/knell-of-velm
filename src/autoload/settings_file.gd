class_name SettingsFile
extends RefCounted
## 設定のファイルの読み書き（architecture.md 5.6）。書く順と予備は SaveFile と同じ考え方。中身を調べるのは Settings。
##
## 3 つ: settings.cfg（今の設定）、.tmp（書いている途中）、.bak（1 つ前）。中は JSON。
## どの段階で止まっても、無事な物が 1 つ以上残る。読むときは、通し番号のいちばん大きい物を使う。

const VERSION := 1
const PATH := "user://settings.cfg"
const TMP := PATH + ".tmp"
const BAK := PATH + ".bak"
const SIZE_LIMIT := 1 << 16  ## ふつうは 1 KB ほど


## {"state", "values"}。state は "none"・"ok"・"recovered"（1 つ前へ戻った）・"broken"・"locked"（掴まれていて開けない）。
static func read() -> Dictionary:
	var rows := _load_all()
	if rows[PATH]["state"] == "locked":
		return {"state": "locked", "values": {}}
	var best := _find_best(rows)
	if best != "":
		return {"state": "recovered" if best == BAK else "ok", "values": rows[best]["values"]}
	var is_new: bool = rows[PATH]["state"] == "none" and rows[BAK]["state"] == "none"
	return {"state": "none" if is_new else "broken", "values": {}}


## 書けたら ""。書けなければ理由。前の設定は残る。
static func write(values: Dictionary) -> String:
	var rows := _load_all()
	if rows[PATH]["state"] == "locked":
		return "今の設定を上書きできない"
	# 前の回が入れ替えの途中で止まっていたら、先に済ませる。
	if rows[TMP]["state"] == "ok" and rows[TMP]["serial"] > rows[PATH]["serial"]:
		if not SaveFile._move(TMP, PATH):
			return "前の設定を入れ替えられない"
		rows[PATH] = rows[TMP]
	var serial := 1
	for path: String in rows:
		serial = maxi(serial, int(rows[path]["serial"]) + 1)
	var file := FileAccess.open(TMP, FileAccess.WRITE)
	if file == null:
		return "書き込めない（%s）" % error_string(FileAccess.get_open_error())
	file.store_string(JSON.stringify({"version": VERSION, "serial": serial, "values": values}, "\t"))
	file.flush()
	var error := file.get_error()
	file.close()
	if error != OK or _load(TMP)["serial"] != serial:
		return "書いた内容を確かめられない（%s）" % error_string(error)
	if rows[PATH]["state"] == "ok" and SaveFile._is_settled(PATH) and not SaveFile._move(PATH, BAK):
		return "予備を作れない"
	return "" if SaveFile._move(TMP, PATH) else "設定を入れ替えられない"


static func _load_all() -> Dictionary:
	return {PATH: _load(PATH), TMP: _load(TMP), BAK: _load(BAK)}


static func _find_best(rows: Dictionary) -> String:
	var best := ""
	for path: String in rows:
		if rows[path]["state"] == "ok" and (best == "" or rows[path]["serial"] > rows[best]["serial"]):
			best = path
	return best


## state は "none"・"ok"・"broken"・"locked"。ok のほかは serial 0。
static func _load(path: String) -> Dictionary:
	var result := {"state": "none", "serial": 0, "values": {}}
	if not FileAccess.file_exists(path):
		return result
	var files: Array[FileAccess] = []  # ラムダは外の変数を書き換えられないので、入れ物で受ける
	SaveFile._retry(func() -> bool:
		files.assign([FileAccess.open(path, FileAccess.READ)])
		return files[0] != null)
	result["state"] = "locked"
	if files[0] == null:
		return result
	result["state"] = "broken"
	var length := files[0].get_length()
	var bytes := files[0].get_buffer(mini(length, SIZE_LIMIT))
	files[0].close()
	if length > SIZE_LIMIT:
		return result
	for byte: int in bytes:
		if byte < 9 or byte > 126:
			return result  # 書くのは英数字と記号だけ。文字に直す前に見れば、エラーも出ない
	var data: Variant = SaveFile._parse(bytes.get_string_from_ascii())
	if data is Dictionary and SaveFile._is_count(data.get("serial")) and data.get("values") is Dictionary:
		result = {"state": "ok", "serial": int(data["serial"]), "values": data["values"]}
	return result
