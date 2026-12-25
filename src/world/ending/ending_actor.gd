class_name EndingActor
extends Node3D
## 結末に映る人 1 人。考えず、当たりも無い、姿と動きだけの体。原点は床、−Z が前（ゲームの体と同じ）。
## 1 回の動きは、画の時刻に合わせ続ける（コマが落ちても、曲とずれない）。

const DRIFT := 0.07  ## 動きが時刻からこれだけずれたら、合わせ直す 秒
const TICK := 1.0 / 60.0
const SETTLE := 0.5  ## 1 回の動きから then のループへつなぐ秒

@export var character: StringName
@export var model: PackedScene  ## .glb。場面と一緒に裏で読むために書く
@export var clip: StringName = &"idle"
@export var from: float = 0.0  ## 始める秒。群れの動きの始まりをずらすのにも使う
@export var wait: float = 0.0  ## 1 回の動きを始めるまで、始めの姿勢で待つ秒
@export var then: StringName  ## 1 回の動きが終わった後に続けるループ。空なら、終わりの姿勢で止まる
@export var rate: float = 1.0
@export var still: bool = false  ## from の姿勢で止める
@export var hidden_parts: PackedStringArray = []  ## 消すメッシュ
@export var color: int = -1  ## 色違いの番号（モデルの中の Colors）。−1 なら元の色
@export var lantern: bool = false  ## 灯持ちの提灯を灯す

var _anim := AnimDriver.new()
var _gaze: NpcGaze
var _lamp: BearerLamp
var _loops: bool = false
var _waiting: bool = false
var _over: bool = false  ## 1 回の動きが終わって、then に移った
var _length: float = 0.0
var _rate: float = 1.0
var _rate_goal: float = 1.0
var _rate_step: float = 0.0
var _look_from: Vector3  ## 見ている所を、ゆっくり移す間の始めと終わり
var _look_to: Vector3
var _look_time: float = 0.0
var _look_seconds: float = 0.0


func _ready() -> void:
	_anim.name = "Visual"
	_anim.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	if model != null:
		_anim.add_child(model.instantiate())
	add_child(_anim)
	_anim.setup(character)
	var row: Dictionary = DataDB.get_clips(character).get(clip, {})
	_loops = row.get("loop", false)
	_length = row.get("length", 0.0)
	_dress()
	if lantern:
		_lamp = BearerLamp.new()
		add_child(_lamp)
		_lamp.setup(_anim)


func get_anim() -> AnimDriver:
	return _anim


## 映り始めた。late は、もう過ぎた秒。
func begin(late: float) -> void:
	_rate = rate
	_rate_goal = rate
	_waiting = false
	_over = false
	if _lamp != null:
		_lamp.reset()
	if still:
		_anim.hold_pose(clip, from)
	elif _loops:
		_anim.hold_pose(clip, 0.0)  # 同じループの続きにしない
		_anim.play_loop(clip, rate, 0.0)
		_anim.set_loop_phase((from + late * rate) / _length)
	elif late < wait:
		_waiting = true
		_anim.hold_pose(clip, from)
	else:
		_anim.play_clip(clip, 0.0, from + late - wait)
	_anim._physics_process(TICK)  # 次の刻みを待つと、映った最初のコマに前の姿勢が残る


func follow(elapsed: float) -> void:
	if still or _loops or _over or _waiting and elapsed < wait:
		return
	_waiting = false
	var wanted := minf(from + elapsed - wait, _length)
	if wanted >= _length and then != &"":
		_over = true
		_anim.play_loop(then, rate, SETTLE)
		return
	if absf(_anim.get_time() - wanted) > DRIFT:
		_anim.play_clip(clip, 0.0, wanted)


func _physics_process(delta: float) -> void:
	if _look_time < _look_seconds:
		_look_time += delta
		_gaze.watch(_look_from.lerp(_look_to, smoothstep(0.0, _look_seconds, _look_time)), 1.0, 0.8)
	if _rate != _rate_goal:
		_rate = move_toward(_rate, _rate_goal, _rate_step * delta)
		_anim.play_loop(clip, _rate)


# --- 合図（data/endings.json の call） ---

## ループの速さを変える。0 で止まる。
func ease_rate(goal: float, seconds: float) -> void:
	_rate_goal = goal
	_rate_step = absf(goal - _rate) / maxf(seconds, 0.01)


## 首をその点（場面の m）へ向ける。seconds を書くと、前に見ていた所から、その秒を掛けて移す。
func gaze(x: float, y: float, z: float, seconds: float = 0.0) -> void:
	if _gaze == null:
		_gaze = NpcGaze.new()
		add_child(_gaze)
		_gaze.setup(_anim.get_skeleton(), 70.0)
	_look_from = _look_to
	_look_to = Vector3(x, y, z)
	_look_time = 0.0
	_look_seconds = seconds
	if seconds <= 0.0:
		_gaze.watch(_look_to, 1.0, 0.8)


## 提灯の強さを変える。
func dim(level: float, seconds: float) -> void:
	_lamp.fade_to(level, seconds)


# --- 中身 ---

func _dress() -> void:
	var swatch := _anim.find_child(EnemyLook.SWATCH, true, false) as MeshInstance3D
	var material: Material = null
	if swatch != null and color >= 0:
		material = swatch.mesh.surface_get_material(color % swatch.mesh.get_surface_count())
	for node: Node in _anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh == swatch or hidden_parts.has(String(mesh.name)):
			mesh.get_parent().remove_child(mesh)
			mesh.queue_free()
		elif material != null:
			mesh.set_surface_override_material(0, material)
