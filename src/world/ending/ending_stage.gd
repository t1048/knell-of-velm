class_name EndingStage
extends Node3D
## 結末の場面の全部。場面（EndingSet）を裏で読み、暗い間に 1 度ずつ描いて用意し、時刻に合わせて画・人・合図を進める。
## 時刻は外（EndingScreen）が曲から決めて show_at で渡す。ここは時計を持たない。描くのは、映っている場面 1 つだけ。

const WARM_FRAMES := 2  ## 1 つの画を、暗い間に描いておくコマの数。初めて映る瞬間に、描き方の用意で止まらない
const LATE := 0.25  ## これより遅れた合図の音は鳴らさない（確認で途中へ跳んだとき）秒

var _data: EndingData
var _sets: Dictionary[StringName, EndingSet] = {}
var _asked: PackedStringArray = []  ## 裏で読み始めて、まだ受け取っていない場面
var _camera := Camera3D.new()
var _index: int = -1
var _next_cue: int = 0
var _released: bool = false


func _init() -> void:
	name = "Ending"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _ready() -> void:
	_camera.near = 0.05
	_camera.far = 4000.0  # 水平線まで続く海を、途中で切らない
	add_child(_camera)
	set_process(false)


## 手放された後だけ動く。読み終わった物から、1 コマに 1 つずつ受け取って捨てる。
func _process(_delta: float) -> void:
	for path: String in _asked:
		if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			ResourceLoader.load_threaded_get(path)
			_asked.erase(path)
			return
	if _asked.is_empty():
		queue_free()


## もう使わない。組んだ場面とカメラはその場で捨てる。読みかけの物があれば、画面を止めずに受け取ってから自分で消える。
func release() -> void:
	_released = true
	_sets.clear()
	for child: Node in get_children():
		child.free()
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(true)


## 裏で読んだ物は、必ず受け取る（受け取らずに終わると漏れる）。
func _exit_tree() -> void:
	for path: String in _asked:
		ResourceLoader.load_threaded_get(path)
	_asked.clear()


## 場面のファイルを裏で読み始める。画面は止まらない。何度呼んでもよい。
func request(data: EndingData) -> void:
	for path: String in data.sets.values():
		if not _asked.has(path) and ResourceLoader.load_threaded_request(path, "PackedScene") == OK:
			_asked.append(path)


## 暗い間に呼ぶ。await できる。戻ったら、途中で読む物は無い。途中で片付けられたら false。
func prepare(data: EndingData) -> bool:
	_data = data
	request(data)
	AudioManager.prepare_music(data.music)
	_camera.make_current()
	for id: StringName in data.sets:
		var path := data.sets[id]
		while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			await get_tree().process_frame
			if _is_over():
				return false
		_asked.erase(path)
		var packed := ResourceLoader.load_threaded_get(path) as PackedScene
		var stage_set := packed.instantiate() as EndingSet if packed != null else null
		if stage_set == null:
			push_error("EndingStage: 場面を読めない: " + path)
			return false
		stage_set.prepare()
		_sets[id] = stage_set
		add_child(stage_set)
		await get_tree().process_frame
		if _is_over():
			return false
	_call_all(&"warm_up")  # 途中で初めて出る物（降る塩など）も、1 度描いておく
	for index: int in data.shots.size():
		_enter(index, data.shots[index].at)
		_aim(index, data.shots[index].at)
		for wait: int in WARM_FRAMES:
			await get_tree().process_frame
			if _is_over():
				return false
	_call_all(&"cool_down")
	for id: StringName in _sets:
		_sets[id].leave()
	_index = -1
	_next_cue = 0
	return true


## 毎フレーム、今の時刻で呼ぶ。
func show_at(time: float) -> void:
	var index := _data.find_shot(time)
	if index != _index:
		_enter(index, time)
	while _next_cue < _data.cues.size() and _data.cues[_next_cue]["at"] <= time:
		_run(_data.cues[_next_cue], time)
		_next_cue += 1
	_aim(index, time)
	_sets[_data.shots[index].set_id].follow(time)


## 確認で途中へ跳ぶ前に呼ぶ。跳んだ先の画の合図は、始めから順に出し直す。
func rewind_to(time: float) -> void:
	for id: StringName in _sets:
		_sets[id].leave()
	_index = -1
	_next_cue = 0
	var from := _data.shots[_data.find_shot(time)].at
	while _next_cue < _data.cues.size() and _data.cues[_next_cue]["at"] < from:
		_next_cue += 1


## 画の変わり目の暗さ 0〜1。
func get_shade(time: float) -> float:
	var index := _data.find_shot(time)
	var shade := 0.0
	var into := _data.shots[index].dip.y
	if into > 0.0:
		shade = 1.0 - smoothstep(0.0, into, time - _data.shots[index].at)
	if index + 1 < _data.shots.size() and _data.shots[index + 1].dip.x > 0.0:
		shade = maxf(shade, 1.0 - smoothstep(0.0, _data.shots[index + 1].dip.x, _data.shots[index + 1].at - time))
	return shade


## 今の画の番号（確認用）。
func get_index_now() -> int:
	return _index


func get_set(id: StringName) -> EndingSet:
	return _sets.get(id)


# --- 中身 ---

## 用意の途中で手放されたか、木から外れた。
func _is_over() -> bool:
	return _released or not is_inside_tree()


## その関数を持つ物の全部で呼ぶ。
func _call_all(method: StringName) -> void:
	for node: Node in find_children("*", "", true, false):
		if node.has_method(method):
			node.call(method)


func _enter(index: int, time: float) -> void:
	var shot := _data.shots[index]
	for id: StringName in _sets:
		if id != shot.set_id:
			_sets[id].leave()
	_sets[shot.set_id].enter(shot, _camera, maxf(time, shot.at))
	_index = index


func _aim(index: int, time: float) -> void:
	var shot := _data.shots[index]
	var done := clampf(inverse_lerp(shot.at, _data.get_shot_end(index), time), 0.0, 1.0)
	_camera.fov = shot.fov
	_camera.look_at_from_position(shot.eye.lerp(shot.eye_to, done), shot.look.lerp(shot.look_to, done))


func _run(cue: Dictionary, time: float) -> void:
	var value: String = cue["value"]
	var args: Array = cue["args"]
	match cue["kind"]:
		&"sfx":
			if time - cue["at"] < LATE:
				AudioManager.play_sfx(StringName(value), args[0] if not args.is_empty() else 0.0)
		&"fx":
			Fx.spawn_sized(StringName(value), Vector3(args[0], args[1], args[2]), Vector3.DOWN, args[3])
		&"feel":
			var feel := DataDB.get_feel(StringName(value))
			InputDevice.vibrate(feel.rumble.x, feel.rumble.y, feel.rumble_time)
		&"call":
			var node := _sets[StringName(value.get_slice("/", 0))].get_node_or_null(value.trim_prefix(value.get_slice("/", 0) + "/"))
			if node == null or not node.has_method(args[0]):
				push_error("EndingStage: 合図の相手か関数が無い: %s %s" % [value, args])
			else:
				node.callv(args[0], args.slice(1))
