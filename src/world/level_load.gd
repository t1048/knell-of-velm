class_name LevelLoad
extends RefCounted
## 区域 1 つを裏で用意する仕事（LevelLoader が使う）。
## 場面のファイルを読む → 別のスレッドで組む → 出てくる人・敵のモデルと遠景を読む → 別のスレッドで動きを用意する。
## 木に足すのは LevelLoader。ここで読み残した物は、木に足した瞬間に本体のスレッドで読まれ、画面が止まる。
## 同時に進めてよいのは 1 つだけ（LevelLoader が順番に start する）。動きや形は区域どうしで共有なので、
## 2 つのスレッドで組むと、同じクリップへ同時にトラックを足して記憶が壊れ、ゲームごと落ちる（BUG-009）。

enum Step { WAITING, SCENE, BUILD, ACTORS, MODELS, READY, FAILED, DROPPED }

var region_id: StringName
var wanted: bool = true  ## false なら、今の段が終わった所でやめる。LevelLoader が捨てる

var _path: String
var _step := Step.WAITING
var _packed: PackedScene
var _level: LevelRoot
var _task: int = -1
var _actors: PackedStringArray = []
var _characters: Array[StringName] = []  ## 裏で動きを用意する体。今の区域が使っているモデルは、用意が済んでいて、裏から触れない


func _init(id: StringName, path: String) -> void:
	region_id = id
	_path = path


## 読み始める。前の 1 つが終わって、要らない分を捨てた後に呼ぶ。
func start() -> void:
	_step = Step.SCENE
	if ResourceLoader.load_threaded_request(_path, "PackedScene") != OK:
		_fail()


func is_waiting() -> bool:
	return _step == Step.WAITING


## 別のスレッドで、場面か動きを組んでいる途中。
func is_building() -> bool:
	return _step == Step.BUILD or _step == Step.MODELS


func is_ready() -> bool:
	return _step == Step.READY


func is_failed() -> bool:
	return _step == Step.FAILED


func is_over() -> bool:
	return _step >= Step.READY


## 描画のフレームごとに 1 回。待たずに、進められる所まで進める。
func poll() -> void:
	match _step:
		Step.SCENE:
			var status := ResourceLoader.load_threaded_get_status(_path)
			if status == ResourceLoader.THREAD_LOAD_LOADED:
				_finish_scene()
			elif status != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				_fail()
		Step.BUILD:
			if WorkerThreadPool.is_task_completed(_task):
				_finish_build()
		Step.ACTORS:
			for path: String in _actors:
				if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
					return
			_finish_actors()
		Step.MODELS:
			if WorkerThreadPool.is_task_completed(_task):
				_finish_models()


## 要らなくなった。別のスレッドで組んでいる途中なら、その場で待って終わらせる。戻った後は、もう何も組まない。
func stop_building() -> void:
	wanted = false
	if _step == Step.BUILD:
		_finish_build()
	elif _step == Step.MODELS:
		_finish_models()


## 要らなくなった。今の段を、その場で待って終わらせる（読みかけの物も受け取る）。
func finish() -> void:
	stop_building()
	if _step == Step.SCENE:
		_finish_scene()
	elif _step == Step.ACTORS:
		_finish_actors()


## できあがった区域を受け取る。1 回だけ。
func take() -> LevelRoot:
	var level := _level
	_level = null
	return level


func discard() -> void:
	if _level != null:
		_level.free()
		_level = null


func _finish_scene() -> void:
	_packed = ResourceLoader.load_threaded_get(_path) as PackedScene
	if _drop_unwanted():
		return
	if _packed == null:
		_fail()
		return
	_step = Step.BUILD
	_task = WorkerThreadPool.add_task(_build, false, "LevelLoad " + region_id)


## 別のスレッドで動く。木の外なので、場面を組んでよい。
func _build() -> void:
	var node := _packed.instantiate()
	_level = node as LevelRoot
	if _level != null:
		_level.prepare()
	elif node != null:
		node.free()


func _finish_build() -> void:
	WorkerThreadPool.wait_for_task_completion(_task)
	_packed = null
	if _drop_unwanted():
		return
	if _level == null:
		_fail()
		return
	_step = Step.ACTORS
	_actors = _level.get_later_files()
	for id: StringName in _level.get_characters():
		if not ResourceLoader.has_cached(AnimDriver.MODEL_PATH % [id, id]):
			_characters.append(id)
	for path: String in _actors:
		ResourceLoader.load_threaded_request(path)


func _finish_actors() -> void:
	for path: String in _actors:
		_level.hold(ResourceLoader.load_threaded_get(path))
	if _drop_unwanted():
		return
	_step = Step.MODELS
	_task = WorkerThreadPool.add_task(_fill_models, false, "LevelLoad models " + region_id)


## 別のスレッドで動く。モデルごとに 1 度だけ、木の外で組んでみる。足りない骨のトラックがクリップに足され（AnimDriver）、
## 区域がある間はそのまま残るので、本物を置く時は組むだけになる。
func _fill_models() -> void:
	for id: StringName in _characters:
		var driver := AnimDriver.new()
		driver.setup(id)
		driver.free()


func _finish_models() -> void:
	WorkerThreadPool.wait_for_task_completion(_task)
	_step = Step.READY


## 要らなくなっていれば、次の段へ進まない。
func _drop_unwanted() -> bool:
	if not wanted:
		_packed = null
		_step = Step.DROPPED
	return not wanted


func _fail() -> void:
	_step = Step.FAILED
	push_error("LevelLoad: 区域 %s を読めない: %s" % [region_id, _path])
