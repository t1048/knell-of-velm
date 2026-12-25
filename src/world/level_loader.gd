class_name LevelLoader
extends Node
## 区域の読み込みと入れ替え（architecture.md 5.9・11 章）。World の下に置く。
## 読み込みと組み立ては裏で進め（LevelLoad）、木への出し入れは少しずつ行う。区域は 1 つ。境の通路の中でだけ、数フレーム 2 つになる。
## 裏の仕事は、いつも 1 つずつ。次を始めるのは、前の 1 つが終わり、要らない分を捨てた後（BUG-009）。

signal region_ready(region_id: StringName)  ## 裏の用意が終わった
signal region_changed(level: LevelRoot)  ## 今の区域が替わった。敵はまだ置いている途中

## 本番の表（data/regions.json）に無い、検証用の区域。debug ビルドだけ。
const DEBUG_SCENES: Dictionary[StringName, String] = {
	&"test_room": "res://src/main/test_room.tscn",
}
const SKY_BLEND := 2.0  ## 通路の中で、空と霧が移る秒
const ATTACH_BUDGET := 2000  ## 新しい区域の地形と人を木に足すのに、1 フレームで使う時間 マイクロ秒
const FREE_WAIT := 1.0  ## 入れ替えてから、前の区域を片付け始めるまで 秒。新しい区域の描き方を裏で用意している間に捨てると、終わるまで待たされる
const FREE_BUDGET := 1500  ## 前の区域を片付けるのに、1 フレームで使う時間 マイクロ秒

var _current: LevelRoot
var _loads: Dictionary[StringName, LevelLoad] = {}
var _leaving: Array[LevelRoot] = []
var _beside: LevelRoot  ## 入れ替えの間だけ、今の区域と一緒に木にある、もう 1 つの区域（来る方か、去る方）
var _free_wait: float = 0.0
var _busy: bool = false  ## 敵を置いている途中か、直接の移動の途中
var _crossing: bool = false  ## 境の通路での入れ替えの途中
var _turn: int = 0  ## 入れ替えをやめさせた回数。await の後で違っていれば、続きをしない
var _fallen: Dictionary[StringName, bool] = {}  ## 休むまでの間に倒した敵の spawn_id
var _missing: Dictionary[StringName, bool] = {}  ## 開けないことを知らせ終えた区域
var _sky := LevelSky.new()


func _ready() -> void:
	add_child(_sky)


func _process(delta: float) -> void:
	_free_wait -= delta
	for id: StringName in _loads.keys():
		var load_job := _loads[id]
		if load_job.is_waiting() or load_job.is_over():
			continue
		load_job.poll()
		if load_job.is_ready() and load_job.wanted:
			region_ready.emit(id)
	if _is_building():  # 別のスレッドが組んでいる間は、同じ材質や動きを持つ物を捨てない
		return
	_drop_unwanted()
	_start_next()
	_free_some()


func _exit_tree() -> void:
	for load_job: LevelLoad in _loads.values():
		load_job.finish()
		load_job.discard()
	_loads.clear()


# --- 区域 ---

## 裏で読む。ほかの区域を読んでいる途中なら、その後に始まる。何度呼んでもよい。
func preload_region(region_id: StringName) -> void:
	if _current != null and _current.region_id == region_id:
		return
	if _beside != null and _beside.region_id == region_id:  # 入れ替えの途中で、もう木にある
		return
	if _loads.has(region_id):
		_loads[region_id].wanted = true
		return
	var path := get_scene_path(region_id)
	if path != "":
		_loads[region_id] = LevelLoad.new(region_id, path)


## 読んだ物、読んでいる物を捨てる。
func drop_preload(region_id: StringName) -> void:
	if _loads.has(region_id):
		_loads[region_id].wanted = false


func is_ready(region_id: StringName) -> bool:
	return _loads.has(region_id) and _loads[region_id].is_ready()


## 直接の移動（灯鐘どうし・復帰・続きから）。暗転の中で呼ぶ。前の区域を外してから足す。await できる。
## 戻ったときには、床の当たりが使え、敵がそろい、region_entered が出ている。今と同じ区域なら、敵を戻すだけ。
## 開けなければ、今の区域のまま戻る（get_current で確かめる）。
func enter_region(region_id: StringName) -> void:
	if get_scene_path(region_id) == "":
		return
	var turn := _turn
	while _busy:
		await get_tree().process_frame
		if turn != _turn:
			return
	_busy = true
	_fallen.clear()
	for other: StringName in _loads:
		_loads[other].wanted = other == region_id
	if _current != null and _current.region_id == region_id:
		_current.reset_actors()
	else:
		preload_region(region_id)
		_remove_now()
		while turn == _turn and _loads.has(region_id) and (not _loads[region_id].is_over() or _is_building()):
			await get_tree().process_frame
		if turn != _turn or not _loads.has(region_id):
			return
		if not _loads[region_id].is_ready():
			_loads.erase(region_id)
			_busy = false
			return
		_attach(region_id, 0.0)
		await _current.populate()
		if turn != _turn:
			return
	# 当たりが物理の空間に入るまで待つ。先に人を置くと、床を抜ける。
	await get_tree().physics_frame
	if turn != _turn:
		return
	await get_tree().physics_frame
	if turn != _turn:
		return
	_busy = false
	Events.region_entered.emit(region_id)


## 境の通路での入れ替え。用意ができていて、両端の扉が閉じているときに RegionGate が呼ぶ。人もカメラも動かさない。
## 1 コマを止めないよう、数コマに分ける: 見えないまま、物 → 地形の部屋と人を少しずつ、の順で木へ足す → 同じフレームで見せる側を替える
## → 当たりは 2 刻み後まで残す（足元の床が途切れない）→ 敵を置く。密室の中なので、途中の姿は見えない。
func cross_region(region_id: StringName) -> void:
	if _busy or not is_ready(region_id):
		return
	_busy = true
	_crossing = true
	var turn := _turn
	var before := _current
	var next := _loads[region_id].take()
	_loads.erase(region_id)
	var air := _sky.collect(next)
	next.take_apart()
	next.hide()
	_beside = next
	get_node(^"../Levels").add_child(next)
	await get_tree().process_frame
	while turn == _turn and not next.attach_some(ATTACH_BUDGET):
		await get_tree().process_frame
	if turn != _turn:
		_sky.discard(air)
		return
	_release_lock(before)
	_current = next
	_beside = before
	_sky.use(air, SKY_BLEND)
	next.show()
	next.refresh_rooms()
	for gate: Node in next.find_children("*", "RegionGate", true, false):
		if before.region_id in [(gate as RegionGate).region_a, (gate as RegionGate).region_b]:
			(gate as RegionGate).arrive()
	before.hide()
	region_changed.emit(next)
	await get_tree().physics_frame
	await get_tree().physics_frame
	if turn != _turn:
		return
	before.process_mode = Node.PROCESS_MODE_DISABLED
	_beside = null
	_leaving.append(before)
	_free_wait = FREE_WAIT
	await get_tree().process_frame  # 前の区域を止めるコマと、1 体目を置くコマを分ける
	if turn != _turn:
		return
	await next.populate()
	if turn == _turn:
		_crossing = false
		_busy = false


## 無ければ null。
func get_current() -> LevelRoot:
	return _current


## 今の区域に敵がそろい、出歩いてよい。
func is_settled() -> bool:
	return not _busy


## タイトルへ戻るときと、結末の前。戻った後は、裏で何も組んでいない（結末は、同じ人のモデルを本体で組む）。
func unload() -> void:
	for load_job: LevelLoad in _loads.values():
		load_job.stop_building()
	_drop_unwanted()
	_fallen.clear()
	_turn += 1
	_crossing = false
	_busy = false
	_remove_now()


func get_sky() -> LevelSky:
	return _sky


## 開ける場面のパス。無ければ "" と、初めの 1 回だけ警告。
func get_scene_path(region_id: StringName) -> String:
	var path := ""
	if OS.is_debug_build() and DEBUG_SCENES.has(region_id):
		path = DEBUG_SCENES[region_id]
	elif DataDB.get_ids(&"region").has(region_id):
		path = DataDB.get_region(region_id).scene
	if path != "" and ResourceLoader.exists(path):
		return path
	if not _missing.has(region_id):
		_missing[region_id] = true
		push_warning("LevelLoader: 区域 %s が開けない: %s" % [region_id, path if path != "" else "表に無い"])
	return ""


# --- 倒した敵 ---

func is_fallen(spawn_id: StringName) -> bool:
	return _fallen.has(spawn_id)


func note_fallen(spawn_id: StringName) -> void:
	_fallen[spawn_id] = true


## 休息・死亡。ほかの区域の敵も戻る。
func forget_fallen() -> void:
	_fallen.clear()


# --- 中身 ---

func _is_building() -> bool:
	return _loads.values().any(func(load_job: LevelLoad) -> bool: return load_job.is_building())


## 要らなくなった分のうち、まだ始めていないか、終わった物を捨てる。読みかけの物は、読み終わりを待つ。
func _drop_unwanted() -> void:
	for id: StringName in _loads.keys():
		var load_job := _loads[id]
		if not load_job.wanted and (load_job.is_waiting() or load_job.is_over()):
			_loads.erase(id)
			load_job.discard()


## 読みかけが無ければ、待っている分を頼まれた順に 1 つ始める。
func _start_next() -> void:
	for load_job: LevelLoad in _loads.values():
		if not load_job.is_waiting() and not load_job.is_over():
			return
	for load_job: LevelLoad in _loads.values():
		if load_job.is_waiting():
			load_job.start()
			return


func _attach(region_id: StringName, blend: float) -> void:
	_current = _loads[region_id].take()
	_loads.erase(region_id)
	_sky.take_from(_current, blend)
	get_node(^"../Levels").add_child(_current)
	region_changed.emit(_current)


## 暗転の中。今の区域と、片付けの途中の区域を、一度に外す。
func _remove_now() -> void:
	if _current != null:
		_release_lock(_current)
		_leaving.append(_current)
		_current = null
	if _beside != null:
		_leaving.append(_beside)
		_beside = null
	for level: LevelRoot in _leaving:
		level.get_parent().remove_child(level)
		level.queue_free()
	_leaving.clear()


## 消える敵を、カメラが追い続けないように。
func _release_lock(level: LevelRoot) -> void:
	var lock := Game.get_camera().get_lock_on()
	var target := lock.get_target()
	if target != null and level.is_ancestor_of(target):
		lock.release()


## 前の区域を、末端のほうから少しずつ片付ける。
func _free_some() -> void:
	if _leaving.is_empty() or _free_wait > 0.0:
		return
	var limit := Time.get_ticks_usec() + FREE_BUDGET
	while not _leaving.is_empty() and Time.get_ticks_usec() < limit:
		var level := _leaving[0]
		var part: Node = level
		for child: Node in level.get_children():
			if child.get_child_count() > 0:
				part = child.get_child(0)
				break
		if part == level:
			_leaving.pop_front()
		part.free()
