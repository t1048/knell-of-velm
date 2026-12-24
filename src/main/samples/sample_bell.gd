extends SamplePart
## 鐘の見本。action が rest_bell なら灯鐘、toll_bell なら打ち直す三つの鐘。
## 打つまでの綱・丸太は props の表のとおりに動かし、鳴った後の鐘は自分で揺れて止まる。
## 灯鐘の本物は、interact の中で Game.rest_at を呼ぶ。ここでは、飲む数と体力を満たすだけ。
## 画面が開かないので、主人公はひざまずいたまま待ち、操作すると立つ（本物は Game.finish_rest が Player.stand_up を呼ぶ）。

const SWING_TIME := 2.2  ## 揺れの周期 秒
const SWING_FADE := 0.5  ## 1 秒あたりの弱まり
const SWING: Dictionary[StringName, float] = {&"rest_bell": 9.0, &"toll_bell": 3.0}  ## 度
const LAST := 1.8  ## strike_bell の長さ

var _track: PropTrack
var _striker: Node3D  ## 綱か丸太
var _bell: Node3D
var _time: float = INF  ## 打つ動きの秒
var _rung: float = INF  ## 鳴ってからの秒


func _ready() -> void:
	var rest := action == &"rest_bell"
	var look := _place(String(action))
	_bell = _find_moving(look, "%s_bell" % action)
	if rest:
		_striker = _find_moving(look, "rest_bell_rope")
		_track = PropTrack.find(&"strike_bell", &"rest_bell_rope_degrees")
		_find(look, "rest_bell_crust").visible = false
		_add_solid(self, Vector3(2.0, 0.38, 2.0), Vector3(0, 0.19, 0))
		_add_solid(self, Vector3(0.32, 2.0, 0.46), Vector3(-0.9, 1.3, 0))
		_add_solid(self, Vector3(0.32, 2.0, 0.46), Vector3(0.9, 1.3, 0))
		_add_light(Vector3(0, 1.1, 0), Color("#FFB765"), 2.4, 14.0)
	else:
		_striker = _find_moving(look, "toll_bell_striker")
		_track = PropTrack.find(&"strike_bell", &"toll_bell_striker_degrees")
		_find(look, "toll_bell_mark_b").visible = false
		_find(look, "toll_bell_mark_c").visible = false
		_add_solid(self, Vector3(2.1, 3.0, 2.1), Vector3(0, 1.5, 0))
		_add_light(Vector3(0, 2.0, 1.2), Color("#A9E4F0"), 1.2, 10.0)


func begin_use(_player: Player) -> void:
	_time = 0.0


func advance_use(time: float) -> void:
	_time = time


func interact(player: Player) -> void:
	super(player)
	_rung = 0.0
	if action == &"rest_bell":
		GameState.refill()
		player.restore()
		prompt_key = &"prompt_rest"


## 打つ前にやめたら、綱と丸太は静かに戻る。
func end_use(used: bool) -> void:
	if not used:
		_time = INF


func _physics_process(delta: float) -> void:
	_rung += delta
	var swing := 0.0
	if _rung < 20.0:
		swing = SWING[action] * exp(-SWING_FADE * _rung) * sin(TAU * _rung / SWING_TIME)
	_bell.rotation_degrees.x = swing
	var wanted := 0.0
	if _time <= LAST:
		wanted = _track.sample(_time)
	elif _rung < 20.0 and action == &"toll_bell":
		wanted = _track.sample(LAST) * exp(-(_rung - 0.8)) * cos(TAU * (_rung - 0.8) / SWING_TIME)
	# 灯鐘の綱は鐘の子。鐘が傾いた分を戻して、真下へ垂らす。
	var angle := wanted - (swing if action == &"rest_bell" else 0.0)
	var limit := 720.0 if _time <= LAST or _rung < 20.0 else 30.0
	_striker.rotation_degrees.x = move_toward(_striker.rotation_degrees.x, angle, limit * delta)


func _add_light(at: Vector3, color: Color, energy: float, reach: float) -> void:
	var lamp := OmniLight3D.new()
	lamp.position = at
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.omni_range = reach
	add_child(lamp)
