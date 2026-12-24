class_name PlayerInput
extends Node
## 入力 → 意図（architecture.md 5.1・7 章、combat.md 6 章）。ゲーム中の入力を読むのはここだけ。
## アクションの名前で読むので、コントローラーでもキーボードでも同じ行動になる。

enum Intent { NONE, LIGHT, HEAVY, DODGE, PARRY, HEAL, ART, WEAPON_NEXT, WEAPON_PREV, INTERACT }

## 押した瞬間に決まる行動。並びの順に調べ、同時なら最初の 1 つだけを取る。
## Shift + 左クリックは attack_light も反応するので、attack_heavy を先に置く。
const PRESSES: Dictionary[StringName, Intent] = {
	&"attack_heavy": Intent.HEAVY,
	&"attack_light": Intent.LIGHT,
	&"parry": Intent.PARRY,
	&"heal": Intent.HEAL,
	&"bell_art": Intent.ART,
	&"weapon_next": Intent.WEAPON_NEXT,
	&"weapon_prev": Intent.WEAPON_PREV,
	&"interact": Intent.INTERACT,
}
const DODGE := &"dodge"
const ART_NEXT := &"art_next"

var _move: Vector2
var _intent := Intent.NONE  ## 先行入力。最後の 1 つだけ
var _intent_age: float = 0.0
var _art_next: bool = false  ## 鐘技の切替を押した。動きが無いので、先行入力とは別に覚える
var _denied: bool = false  ## 覚えている行動が出せないことを知らせ終えた
var _dodge_down: bool = false
var _dodge_held: float = 0.0
var _ignored: Dictionary[StringName, bool] = {}  ## 画面を閉じたときに押されていたボタン。離すまで無視する

@onready var _tuning := DataDB.get_player()


func _ready() -> void:
	Game.mode_changed.connect(_on_mode_changed)


## 物理の刻みごとに 1 回。命中の停止の間も呼ぶ（押した瞬間を取りこぼさない）。
## その間は keep_buffer を true にして、先行入力の時間を進めない。
func sample(delta: float, keep_buffer: bool = false) -> void:
	if Game.get_mode() != Game.Mode.PLAYING:
		_move = Vector2.ZERO
		_dodge_down = false
		_art_next = false
		clear_buffer()
		return
	if _intent != Intent.NONE and not keep_buffer:
		_intent_age += delta
		if _intent_age > _tuning.buffer_time:
			clear_buffer()
	_move = Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back",
			float(Settings.get_value(&"input/stick_deadzone")))
	var pressed := Intent.NONE
	for action: StringName in PRESSES:
		if _is_new_press(action) and pressed == Intent.NONE:
			pressed = PRESSES[action]
	if pressed != Intent.NONE:
		_remember(pressed)
	_art_next = _art_next or _is_new_press(ART_NEXT)
	_sample_dodge(delta)


## 左スティックか WASD。x は右、y は手前。傾きの大きさを保つ（長さ 0〜1）。
func get_move() -> Vector2:
	return _move


func peek_intent() -> Intent:
	return _intent


## 先行入力を取り出す。
func consume_intent() -> Intent:
	var intent := _intent
	clear_buffer()
	return intent


## 鐘技の切替が押されていたら、1 回だけ true。
func take_art_next() -> bool:
	var pressed := _art_next
	_art_next = false
	return pressed


func clear_buffer() -> void:
	_intent = Intent.NONE
	_intent_age = 0.0


## 今押したボタンを、離すまで遊びに渡さない。遊びを止めない板（ReadBoard）を閉じたときに UiRoot が呼ぶ。
func ignore_until_released(actions: Array[StringName]) -> void:
	for action: StringName in actions:
		_ignored[action] = true


## 覚えている行動が出せない。この押しで初めてなら true。
func mark_denied() -> bool:
	var first := not _denied
	_denied = true
	return first


func is_guard_held() -> bool:
	return _is_playing() and Input.is_action_pressed(&"guard")


## 回避のボタンを、短押しの時間より長く押しているか。
func is_sprint_held() -> bool:
	return _dodge_down and _dodge_held >= _tuning.dodge_tap_time


func is_heavy_held() -> bool:
	return _is_playing() and Input.is_action_pressed(&"attack_heavy")


## 短押しは離した瞬間に回避、長押しはダッシュ。同じ押し方が両方になることはない。
func _sample_dodge(delta: float) -> void:
	if _is_new_press(DODGE):
		_dodge_down = true
		_dodge_held = 0.0
	if not _dodge_down:
		return
	if Input.is_action_pressed(DODGE):
		_dodge_held += delta
		return
	_dodge_down = false
	if _dodge_held < _tuning.dodge_tap_time:
		_remember(Intent.DODGE)


func _remember(intent: Intent) -> void:
	_intent = intent
	_intent_age = 0.0
	_denied = false


func _is_new_press(action: StringName) -> bool:
	var just := Input.is_action_just_pressed(action)
	if _ignored.has(action):
		if not just and not Input.is_action_pressed(action):
			_ignored.erase(action)
		return false
	return just


func _is_playing() -> bool:
	return Game.get_mode() == Game.Mode.PLAYING


## 画面を閉じた A・B が、そのまま調べる・回避にならないようにする。移動とガードは押したまま続けられる。
func _on_mode_changed(_mode: Game.Mode) -> void:
	clear_buffer()
	_dodge_down = false
	if _is_playing():
		for action: StringName in PRESSES:
			_ignored[action] = true
		_ignored[DODGE] = true
		_ignored[ART_NEXT] = true
