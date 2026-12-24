class_name LevelLoad
extends RefCounted
## 区域 1 つを裏で用意する仕事（LevelLoader が使う）。
## 場面のファイルを読む → 別のスレッドで組む → 出てくる敵の場面を読む。木に足すのは LevelLoader。

enum Step { SCENE, BUILD, ACTORS, READY, FAILED }

var region_id: StringName
var wanted: bool = true  ## false なら、できあがった所で捨てる

var _path: String
var _step := Step.SCENE
var _packed: PackedScene
var _level: LevelRoot
var _task: int = -1
var _actors: PackedStringArray = []


func _init(id: StringName, path: String) -> void:
	region_id = id
	_path = path
	if ResourceLoader.load_threaded_request(path, "PackedScene") != OK:
		_fail()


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
				_start_build(ResourceLoader.load_threaded_get(_path) as PackedScene)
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


## 残りを、その場で待って終わらせる。
func finish() -> void:
	if _step == Step.SCENE:
		_start_build(ResourceLoader.load_threaded_get(_path) as PackedScene)
	if _step == Step.BUILD:
		_finish_build()
	if _step == Step.ACTORS:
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


func _start_build(packed: PackedScene) -> void:
	_packed = packed
	if packed == null:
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
	if _level == null:
		_fail()
		return
	_step = Step.ACTORS
	_actors = _level.get_actor_scenes()
	for path: String in _actors:
		ResourceLoader.load_threaded_request(path, "PackedScene")


func _finish_actors() -> void:
	for path: String in _actors:
		_level.hold(ResourceLoader.load_threaded_get(path))
	_step = Step.READY


func _fail() -> void:
	_step = Step.FAILED
	push_error("LevelLoad: 区域 %s を読めない: %s" % [region_id, _path])
