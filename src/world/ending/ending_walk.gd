extends Node
## 体の向きを変えて、歩いて行く。EndingActor（idle のループ）の子に置き、合図 start で始める。着くと立ち止まらず、画が替わるまで歩く。

const STRIDE := &"walk_f"
const PIVOT := 0.55  ## 向きを変える間の、足踏みの速さ
const EASE := 0.35  ## 歩き出しから、その速さになるまで 秒
const BLEND := 0.25

@export var to: Vector3  ## 行く先（場面の m）
@export var pace: float = 1.3  ## 歩く速さ m/s
@export var turn: float = 0.0  ## 向きを変えるのに掛ける秒。0 なら、始めから行く先を向いて歩いている

var _from: Transform3D
var _time: float = -1.0  ## 始めてからの秒。負なら、まだ
var _went: float = 0.0

@onready var _actor := get_parent() as EndingActor


func _ready() -> void:
	_from = _actor.transform
	set_physics_process(false)


func start() -> void:
	_time = 0.0
	_went = 0.0
	_actor.transform = _from
	_actor.get_anim().play_loop(STRIDE, _get_rate(PIVOT if turn > 0.0 else 1.0), BLEND if turn > 0.0 else 0.0)
	set_physics_process(true)
	_place()


## 暗い間の用意で動いた分を戻す（EndingStage が呼ぶ）。
func cool_down() -> void:
	set_physics_process(false)
	_actor.transform = _from


func _physics_process(delta: float) -> void:
	_time += delta
	var share := 1.0 if turn <= 0.0 else smoothstep(0.0, EASE, _time - turn * 0.6)
	_went += pace * share * delta
	_actor.get_anim().play_loop(STRIDE, _get_rate(maxf(share, PIVOT)))
	_place()


func _place() -> void:
	var way := to - _from.origin
	way.y = 0.0
	var ahead := Basis.looking_at(way)
	var done := 1.0 if turn <= 0.0 else smoothstep(0.0, turn, _time)
	_actor.transform = Transform3D(Basis(_from.basis.get_rotation_quaternion().slerp(ahead.get_rotation_quaternion(), done)),
			_from.origin + (to - _from.origin).normalized() * _went)


## 足の運びを、体の速さに合わせる。
func _get_rate(share: float) -> float:
	var natural: float = DataDB.get_clips(_actor.character)[STRIDE]["speed"]
	return pace * share / natural
