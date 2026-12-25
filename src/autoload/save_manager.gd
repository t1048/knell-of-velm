extends Node
## 3 枠のセーブ（architecture.md 5.8・10 章）。いつ・どの枠へ書くかを決める。ファイルの中は src/save/save_file.gd。
##
## 遊んでいる間の保存は request_autosave だけを呼ぶ。中身はここで写し取り、書くのは裏のスレッドなので画面は止まらない。
## 使っている枠（active）が 0 のとき（タイトル・検証用の部屋）は、何も書かない。

signal saved(slot: int)
signal save_failed(slot: int, reason: String)

const SLOTS := 3
const GAP_MSEC := 1000  ## 続けて頼まれたら、この間隔でまとめる
const RETRY_MSEC := 10000  ## 書けなかったとき、次に試すまで
const NO_TASK := -1

var _active: int = 0
var _wanted: bool = false
var _next_at: int = 0  ## これより前には書き始めない ms
var _task: int = NO_TASK
var _task_slot: int = 0
var _task_reason: String  ## 裏のスレッドが書き、終わってから読む


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _process(_delta: float) -> void:
	if _task != NO_TASK and WorkerThreadPool.is_task_completed(_task):
		_settle()
	if _wanted and _task == NO_TASK and Time.get_ticks_msec() >= _next_at:
		_begin()


## 終了。メニューからでも、窓の×でも通る。
func _exit_tree() -> void:
	_settle()
	if _active != 0:
		save_slot(_active)


## "state" は "empty"・"ok"・"broken"・"newer"（新しい版のゲームの記録。読まない）。ok のときだけ、ほかの値が入る。
## level・echoes・tolls（打ち直した鐘 0〜3）・region（ID）・place（続きから立つ所の名前。灯鐘も結末もまだなら区域の名前）・play_seconds・
## saved_at（"2026-12-24T09:00:00"、この PC の時刻）・recovered（壊れていて 1 つ前の記録へ戻った）。
func get_slot_info(slot: int) -> Dictionary:
	var info := {
		"state": "empty", "level": 0, "echoes": 0, "tolls": 0, "region": &"", "place": "",
		"play_seconds": 0.0, "saved_at": "", "recovered": false,
	}
	if not _is_slot(slot):
		return info
	_settle()
	var found := SaveFile.read(slot)
	info["state"] = found["state"]
	if found["state"] == "ok":
		var data := ProgressData.from_dict(found["body"])
		var region := DataDB.get_region(data.get_region())
		info["level"] = data.get_level()
		info["echoes"] = data.echoes
		info["tolls"] = data.count_tolls()
		info["region"] = data.get_region()
		info["place"] = region.bells.get(data.last_bell, region.name)
		if data.flags.has(Game.ENDING_FLAG):  # 結末の後。Game が、最後の灯鐘でなく大鐘の間の前から始める
			info["region"] = Game.ENDING_REGION
			info["place"] = DataDB.get_text(&"slot_ending")
		info["play_seconds"] = data.play_seconds
		info["saved_at"] = found["saved_at"]
		info["recovered"] = found["recovered"]
	return info


## いちばん新しい、遊べる枠（「続きから」）。無ければ 0。
func get_latest_slot() -> int:
	var latest := 0
	var newest := ""
	for slot: int in range(1, SLOTS + 1):
		var info := get_slot_info(slot)
		if info["state"] == "ok" and info["saved_at"] > newest:
			latest = slot
			newest = info["saved_at"]
	return latest


## 今の進行を、その場で書き終える（数 ms〜数十 ms 止まる）。遊んでいる間は request_autosave を使う。
func save_slot(slot: int) -> bool:
	if not _is_slot(slot):
		return false
	_settle()
	if slot == _active:
		_wanted = false
	return _finish(slot, SaveFile.write(slot, _get_body(), _get_now()))


## 成功すると GameState に入り、以後の保存はこの枠へ行く。失敗したら、進行も枠も変えない。
func load_slot(slot: int) -> bool:
	if not _is_slot(slot):
		return false
	flush()
	var found := SaveFile.read(slot)
	if found["state"] != "ok":
		return false
	GameState.from_dict(found["body"])
	_active = slot
	_wanted = false
	return true


## 新しい旅。枠にあった物（壊れた物も）を消し、進行を初めに戻して、最初の記録を書く。
func start_slot(slot: int) -> bool:
	if not _is_slot(slot):
		return false
	flush()
	delete_slot(slot)
	GameState.reset_new()
	_active = slot
	_wanted = false
	return save_slot(slot)


## 使っている枠を消したら、以後は何も書かない（消した旅が終了のときに生き返らない）。
func delete_slot(slot: int) -> void:
	if not _is_slot(slot):
		return
	_settle()
	if slot == _active:
		_active = 0
		_wanted = false
	if not SaveFile.erase(slot):
		save_failed.emit(slot, "消せない")


## 1〜3。無ければ 0。
func get_active_slot() -> int:
	return _active


## 頼まれている保存を、前の枠へ書き終えてから切り替える。タイトルへ戻るときは、保存してから 0 を渡す。
func set_active_slot(slot: int) -> void:
	if slot == 0 or _is_slot(slot):
		flush()
		_active = slot
		_wanted = false


## 1 秒以内の重複はまとめる。中身を写すのは次のフレームなので、同じフレームの変更は全部入る。
## at_once は間隔を待たない。死亡に使う（強制終了で死を取り消せる間を作らない）。
func request_autosave(at_once: bool = false) -> void:
	if _active == 0:
		return
	_wanted = true
	if at_once:
		_next_at = 0


## 頼まれている保存を、今すぐ書き終える。
func flush() -> void:
	_settle()
	if _wanted and _active != 0:
		save_slot(_active)


# --- 中 ---

func _begin() -> void:
	_wanted = false
	_next_at = Time.get_ticks_msec() + GAP_MSEC
	_task_slot = _active
	_task = WorkerThreadPool.add_task(_write_in_back.bind(_active, _get_body(), _get_now()), false, "セーブ")


## 裏のスレッドで動く。ノードに触らない。
func _write_in_back(slot: int, body: String, saved_at: String) -> void:
	_task_reason = SaveFile.write(slot, body, saved_at)


## 裏で書いている物があれば、終わるまで待って受け取る。
func _settle() -> void:
	if _task == NO_TASK:
		return
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = NO_TASK
	_finish(_task_slot, _task_reason)


func _finish(slot: int, reason: String) -> bool:
	if reason == "":
		saved.emit(slot)
		return true
	push_warning("SaveManager: 枠 %d に書けない: %s" % [slot, reason])
	if slot == _active:
		_wanted = true
		_next_at = Time.get_ticks_msec() + RETRY_MSEC
	save_failed.emit(slot, reason)
	return false


func _get_body() -> String:
	return JSON.stringify(GameState.to_dict())


func _get_now() -> String:
	return Time.get_datetime_string_from_system()


func _is_slot(slot: int) -> bool:
	if slot < 1 or slot > SLOTS:
		push_error("SaveManager: 枠は 1〜%d: %d" % [SLOTS, slot])
		return false
	return true
