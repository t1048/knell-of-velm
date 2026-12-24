class_name SaveFile
extends RefCounted
## セーブ 1 枠のファイルの読み書き（architecture.md 10 章）。
## GameState などのノードに触らないので、裏のスレッドから呼べる。
##
## 1 枠は 3 つ: json（今の記録）、bak（1 つ前）、tmp（書いている途中）。
## どの段階で止まっても、無事な記録が 1 つ以上残る。読むときは、検査値の合う物のうち通し番号のいちばん大きい物を使う。

const VERSION := 1
const DIR := "user://saves"
const NAMES: Array[String] = ["json", "tmp", "bak"]
const SIZE_LIMIT := 1 << 18  ## ふつうは 3 KB ほど
## 書いてからこの秒を過ぎた記録だけを bak にする。電源が落ちると、直前の数秒に書いた物は、
## 名前の付け替えが済んでいても中身が空になりうる。続けて保存しても、bak は確かにディスクへ入った物を保つ。
const SETTLED_SECONDS := 15.0
const TRIES := 6  ## ウイルス対策などが掴んでいる間は、名前を変えられない
const TRY_WAIT_MSEC := 25


static func get_slot_path(slot: int, extension: String) -> String:
	return "%s/slot_%d.%s" % [DIR, slot, extension]


## 書けたら ""。書けなければ理由。前の記録は残る。
static func write(slot: int, body_text: String, saved_at: String) -> String:
	var json := get_slot_path(slot, "json")
	var tmp := get_slot_path(slot, "tmp")
	var bak := get_slot_path(slot, "bak")
	if DirAccess.make_dir_recursive_absolute(DIR) != OK:
		return "保存先のフォルダを作れない"
	var rows := _load_all(slot)
	if rows["json"]["state"] == "locked" or rows["json"]["state"] == "newer":
		return "今の記録を上書きできない（%s）" % rows["json"]["state"]
	# 前の回が入れ替えの途中で止まっていたら、先に済ませる。
	if rows["tmp"]["state"] == "ok" and rows["tmp"]["serial"] > rows["json"]["serial"]:
		if not _move(tmp, json):
			return "前の記録を入れ替えられない"
		rows["json"] = rows["tmp"]

	var serial := 1
	for name: String in NAMES:
		serial = maxi(serial, rows[name]["serial"] + 1)
	var text := JSON.stringify({
		"version": VERSION, "serial": serial, "saved_at": saved_at,
		"checksum": _get_checksum(VERSION, serial, saved_at, body_text), "body_text": body_text,
	})
	var file := FileAccess.open(tmp, FileAccess.WRITE)
	if file == null:
		return "書き込めない（%s）" % error_string(FileAccess.get_open_error())
	file.store_string(text)
	file.flush()
	var error := file.get_error()
	file.close()
	if error != OK or _load(tmp)["serial"] != serial:
		return "書いた内容を確かめられない（%s）" % error_string(error)

	if rows["json"]["state"] == "ok" and (rows["bak"]["state"] != "ok" or _is_settled(json)) and not _move(json, bak):
		return "予備を作れない"
	return "" if _move(tmp, json) else "記録を入れ替えられない"


## {"state", "body", "saved_at", "recovered"}。state は "empty"・"ok"・"broken"・"newer"（新しい版のゲームの記録）。
## recovered は、今の記録が駄目で 1 つ前へ戻ったとき true。
static func read(slot: int) -> Dictionary:
	var rows := _load_all(slot)
	var result := {"state": "empty", "body": {}, "saved_at": "", "recovered": false}
	var best := ""
	for name: String in NAMES:
		var row: Dictionary = rows[name]
		if row["state"] == "newer":
			result["state"] = "newer"
			return result
		if row["state"] == "ok" and (best == "" or row["serial"] > rows[best]["serial"]):
			best = name
	# 掴まれていて開けないだけなら、古い予備へは戻さない（後の保存で新しいほうが消えるため）。
	if rows["json"]["state"] == "locked":
		best = ""
	if best != "":
		result["state"] = "ok"
		result["body"] = SaveMigrations.migrate(rows[best]["body"], rows[best]["version"])
		result["saved_at"] = rows[best]["saved_at"]
		result["recovered"] = best == "bak"
	elif rows["json"]["state"] != "none" or rows["bak"]["state"] != "none":
		result["state"] = "broken"  # 書きかけの tmp だけなら、まだ 1 度も保存していない
	return result


## 今の記録を最後に消す。途中で止まっても、古い予備だけが残って生き返ることはない。
static func erase(slot: int) -> bool:
	for name: String in ["tmp", "bak", "json"]:
		var path := get_slot_path(slot, name)
		if not _retry(func() -> bool: return not FileAccess.file_exists(path) or DirAccess.remove_absolute(path) == OK):
			return false
	return true


static func _load_all(slot: int) -> Dictionary:
	var rows := {}
	for name: String in NAMES:
		rows[name] = _load(get_slot_path(slot, name))
	return rows


## state は "none"・"ok"・"broken"・"newer"・"locked"。ok のほかは serial 0。
static func _load(path: String) -> Dictionary:
	var result := {"state": "none", "serial": 0}
	if not FileAccess.file_exists(path):
		return result
	var files: Array[FileAccess] = []  # ラムダは外の変数を書き換えられないので、入れ物で受ける
	_retry(func() -> bool:
		files.assign([FileAccess.open(path, FileAccess.READ)])
		return files[0] != null)
	result["state"] = "locked"
	if files[0] == null:
		return result
	result["state"] = "broken"
	if files[0].get_length() > SIZE_LIMIT:
		files[0].close()
		return result
	var bytes := files[0].get_buffer(files[0].get_length())
	files[0].close()
	for byte: int in bytes:
		if byte < 9 or byte > 126:
			return result  # 書くのは英数字と記号だけ。文字に直す前に見れば、エラーも出ない
	var header: Variant = _parse(bytes.get_string_from_ascii())
	if not header is Dictionary or not _is_count(header.get("version")):
		return result
	if header["version"] > VERSION:
		result["state"] = "newer"
		return result
	if not (_is_count(header.get("serial")) and header.get("saved_at") is String and header.get("body_text") is String):
		return result
	var sum := _get_checksum(int(header["version"]), int(header["serial"]), header["saved_at"], header["body_text"])
	if not header.get("checksum") is String or header["checksum"] != sum:
		return result
	var body: Variant = _parse(header["body_text"])
	if body is Dictionary:
		result = {
			"state": "ok", "serial": int(header["serial"]), "version": int(header["version"]),
			"saved_at": header["saved_at"], "body": body,
		}
	return result


## 読めなければ null。JSON.parse_string と違い、エラーを出さない。
static func _parse(text: String) -> Variant:
	var json := JSON.new()
	return json.data if json.parse(text) == OK else null


static func _is_count(value: Variant) -> bool:
	return (value is float or value is int) and value >= 1 and value < 1 << 31 and value == floorf(value)


static func _get_checksum(version: int, serial: int, saved_at: String, body_text: String) -> String:
	return ("%d|%d|%s|" % [version, serial, saved_at] + body_text).sha256_text()


static func _is_settled(path: String) -> bool:
	var age := Time.get_unix_time_from_system() - FileAccess.get_modified_time(path)
	return age >= SETTLED_SECONDS or age < -1.0  # 時計が戻っていたら、時間は当てにしない


static func _move(from: String, to: String) -> bool:
	return _retry(func() -> bool: return DirAccess.rename_absolute(from, to) == OK)


static func _retry(action: Callable) -> bool:
	for index: int in TRIES:
		if index > 0:
			OS.delay_msec(TRY_WAIT_MSEC)
		if action.call():
			return true
	return false
