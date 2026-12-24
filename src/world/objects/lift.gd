class_name Lift
extends Node3D
## 昇降機（world.md 7 章）。6 m 四方の床が、下の階（自分の原点の高さ）と rise m 上の階を往復する。鎖の塔と王の昇降機。
## 床の上の梃子で乗って動き、階の梃子で呼び戻す。動く前に必ず柵の門が閉じ、床の無い階の乗り口も門が塞ぐ。
## 門の所に人がいる間は閉じずに待つ。下りる途中で、床の下に人がいれば、止まって上へ戻る。
## 休息・復帰では、誰も乗っていなければ home_top の階に戻る。敵は使わない（ナビをつながない）。

signal arrived(at_top: bool)

enum Step { RESTING, CLOSING, MOVING, OPENING }

const LINE := 2.93  ## 柵の線。床の中心から m
const LANDING_LINE := 3.2  ## 階の側の門の線
const HALF := 3.0
const GATE_WIDTH := 2.0
const GATE_DROP := 1.14  ## 門が沈む深さ m
const FENCE_HEIGHT := 1.1
const GATE_SECONDS := 0.45
const WAIT := 0.35  ## 梃子を押し切ってから門が動くまで
const SPEED := 3.0
const ACCEL := 2.4
const BRAKE := 6.0  ## 下に人がいて止まるとき
const LEVER_AT := 2.1  ## 床の上の梃子の、中心からの距離
const CALL_SIDE := 1.75  ## 階の梃子の、乗り口の中心からの横の距離
const CALL_BACK := 0.7  ## 階の梃子の、門からの距離
const CHAIN := 4.0
const CHAIN_SCALE := 2.0
const CHAIN_FROM := 1.47
const CHAIN_OVER := 5.0  ## 上の階の床から、鎖の上の端まで
const RIDER := Vector3(5.8, 2.4, 5.8)

@export var part: PackedScene  ## lift_6 の .glb
@export var chain: PackedScene  ## chain_4 の .glb
@export var rise: float = 12.0  ## 上の階までの高さ m
@export var home_top: bool = false  ## 休息・復帰で待つ階。灯鐘に近い側
@export var entry_bottom: float = 0.0  ## 下の乗り口の向き 度。0 = +Z、90 = +X
@export var shift_bottom: float = 0.0  ## 乗り口の、縁に沿ったずれ m（−1・0・1）。乗り口から外を見て左が +
@export var entry_top: float = 0.0
@export var shift_top: float = 0.0
@export var call_side: float = 1.0  ## 階の梃子を置く側。1 か −1
@export var flag_id: StringName  ## 近道 6。床の梃子を上で引くまで、上で待ち、下からは呼べない
@export var locked_text: StringName = &"locked_king_lift"

var _step := Step.RESTING
var _height: float = 0.0
var _speed: float = 0.0
var _goal_top: bool = false
var _wait: float = 0.0
var _turned_back: bool = false
var _deck: AnimatableBody3D  ## 床。人を運ぶ
var _fence: AnimatableBody3D  ## 床の柵。カメラは通す
var _deck_look: Node3D  ## 床と梃子の見た目。乗った体と同じだけ、当たりより 1 刻み遅らせる
var _fence_look: Node3D
var _gates: Array[Gate] = []
var _lever: Lever
var _calls: Array[Lever] = []  ## 下・上
var _note: LockedNote


## 乗り口の門 1 つ。沈んで開く。
class Gate:
	var look: MeshInstance3D
	var solid: CollisionShape3D
	var tops: Array[bool] = []  ## 開く階
	var amount: float = 0.0  ## 1 = 開いている


func _ready() -> void:
	add_to_group(&"resettable")
	_deck = _add_mover(1)
	_fence = _add_mover(2)
	WorldPart.add_box(_deck, Vector3(5.94, 0.3, 5.94), Vector3(0, -0.15, 0))
	_deck_look = _add_holder(_deck)
	_fence_look = _add_holder(_fence)
	WorldPart.place(_deck_look, part, ["lift_6_deck"])
	_build_fence()
	_add_landing(false)
	_add_landing(true)
	_build_levers()
	_build_chains()
	if flag_id != &"":
		_note = LockedNote.new()
		_note.text_key = locked_text
		_note.until_flags = [flag_id]
		_note.transform = _calls[0].transform
		add_child(_note)
	_snap(_get_home())


func is_at_top() -> bool:
	return _height >= rise


func is_moving() -> bool:
	return _step != Step.RESTING


## 上か下へ動かす。もうそこにいるか、動いている間は何も起きない。
func send(to_top: bool) -> void:
	if _step != Step.RESTING or to_top == is_at_top():
		return
	_goal_top = to_top
	_turned_back = false
	_wait = WAIT
	_step = Step.CLOSING
	_match_levers()
	set_physics_process(true)


## 休息・復帰（グループ resettable）。誰かが乗っていれば、そのまま。
func reset() -> void:
	if _step == Step.RESTING and not _has_rider():
		_snap(_get_home())


# --- 動き ---

func _physics_process(delta: float) -> void:
	match _step:
		Step.CLOSING:
			_wait -= delta
			if _wait <= 0.0 and _move_gates(false, delta):
				_step = Step.MOVING
				AudioManager.start_loop(&"lift_move", _deck)
		Step.MOVING:
			_travel(delta)
		Step.OPENING:
			_place(_height)
			if _move_gates(true, delta):
				_rest()


func _travel(delta: float) -> void:
	var goal := rise if _goal_top else 0.0
	if not _goal_top and _is_someone_below():
		_goal_top = true
		_turned_back = true
		goal = rise
	var left := goal - _height
	var way := signf(left)
	if _speed * way < 0.0:  # 引き返す: まず止まる
		_speed = move_toward(_speed, 0.0, BRAKE * delta)
	else:
		var limit := minf(SPEED, sqrt(2.0 * ACCEL * absf(left)))
		_speed = way * minf(absf(_speed) + ACCEL * delta, limit)
	var before := _height
	_height += _speed * delta
	if (goal - _height) * way <= 0.002:
		_height = goal
		_speed = 0.0
		_step = Step.OPENING
		AudioManager.stop_loop(&"lift_move", _deck)
		AudioManager.play_sfx_at(&"lift_stop", _deck.global_position)
		if _has_rider():
			WorldPart.shake(&"lift_stop")
	_place(before)


## 乗った体は、床の 1 刻み前の動きで運ばれる。見た目をそれに合わせないと、足が 5 cm 沈むか浮く。
func _place(shown: float) -> void:
	_deck.position.y = _height
	_fence.position.y = _height
	_deck_look.position.y = shown - _height
	_fence_look.position.y = shown - _height


func _rest() -> void:
	_step = Step.RESTING
	set_physics_process(false)
	_match_levers()
	arrived.emit(is_at_top())


func _snap(to_top: bool) -> void:
	AudioManager.stop_loop(&"lift_move", _deck)
	_height = rise if to_top else 0.0
	_speed = 0.0
	_place(_height)
	_deck.reset_physics_interpolation()
	_fence.reset_physics_interpolation()
	for gate: Gate in _gates:
		_set_gate(gate, 1.0 if gate.tops.has(to_top) else 0.0)
	_rest()


func _get_home() -> bool:
	return home_top if _is_unlocked() else true


func _is_unlocked() -> bool:
	return flag_id == &"" or GameState.has_flag(flag_id)


func _has_rider() -> bool:
	return WorldPart.has_actor(self, RIDER, global_transform * Transform3D(Basis.IDENTITY, Vector3(0, _height + RIDER.y * 0.5, 0)))


## 止まり切れる距離の中に、頭があるか。
func _is_someone_below() -> bool:
	var reach := _speed * _speed / (2.0 * BRAKE) + 0.3
	var size := Vector3(5.7, reach, 5.7)
	return WorldPart.has_actor(self, size, global_transform * Transform3D(Basis.IDENTITY, Vector3(0, _height - 0.32 - reach * 0.5, 0)))


# --- 門 ---

## 今いる階で開く門だけを開け、ほかは閉じる。閉じる所に人がいれば待つ。終わったら true。
func _move_gates(opening: bool, delta: float) -> bool:
	var done := true
	for gate: Gate in _gates:
		var wanted := 1.0 if opening and gate.tops.has(is_at_top()) else 0.0
		if gate.amount == wanted:
			continue
		if wanted == 0.0 and gate.amount == 1.0 and WorldPart.has_actor(self, Vector3(GATE_WIDTH, FENCE_HEIGHT, 0.7), gate.solid.global_transform):
			done = false
			continue
		_set_gate(gate, move_toward(gate.amount, wanted, delta / GATE_SECONDS))
		done = done and gate.amount == wanted
	return done


## 閉じ始めたらすぐ止める。開くときは、沈み切ってから通す。
func _set_gate(gate: Gate, amount: float) -> void:
	gate.amount = amount
	gate.look.position.y = -GATE_DROP * smoothstep(0.0, 1.0, amount)
	gate.solid.disabled = amount >= 1.0


# --- 組み立て ---

func _add_mover(layer: int) -> AnimatableBody3D:
	var body := AnimatableBody3D.new()
	body.collision_layer = layer
	body.collision_mask = 0
	body.sync_to_physics = false
	body.set_meta(&"surface", &"wood")
	add_child(body)
	return body


func _add_holder(body: Node3D) -> Node3D:
	var holder := Node3D.new()
	body.add_child(holder)
	return holder


## 四つの縁に柵を並べ、乗り口には門を置く。
func _build_fence() -> void:
	for side: int in 4:
		var yaw := side * 90.0
		var shifts: Array[float] = []
		for entry: Vector2 in [Vector2(entry_bottom, shift_bottom), Vector2(entry_top, shift_top)]:
			if is_equal_approx(wrapf(entry.x, 0.0, 360.0), yaw) and not shifts.has(entry.y):
				shifts.append(entry.y)
		shifts.sort()
		var frame := Node3D.new()
		frame.rotation.y = deg_to_rad(yaw)
		_fence_look.add_child(frame)
		var from := -HALF
		for shift: float in shifts:
			_fill(frame, from, shift - GATE_WIDTH * 0.5)
			from = shift + GATE_WIDTH * 0.5
			var tops: Array[bool] = []
			for top: bool in [false, true]:
				var entry := Vector2(entry_top, shift_top) if top else Vector2(entry_bottom, shift_bottom)
				if is_equal_approx(wrapf(entry.x, 0.0, 360.0), yaw) and entry.y == shift:
					tops.append(top)
			_add_gate(_fence, _fence_look, frame.transform * Transform3D(Basis.IDENTITY, Vector3(shift, 0, LINE)), tops)
		_fill(frame, from, HALF)


## 柵を 2 m と 1 m で並べる。
func _fill(frame: Node3D, from: float, to: float) -> void:
	while to - from > 0.5:
		var length := 2.0 if to - from > 1.5 else 1.0
		var at := Vector3(from + length * 0.5, 0, LINE)
		WorldPart.place(frame, part, ["lift_6_rail_%d" % length]).position = at
		WorldPart.add_box(_fence, Vector3(length, FENCE_HEIGHT, 0.16),
				frame.transform * (at + Vector3.UP * FENCE_HEIGHT * 0.5), frame.rotation.y)
		from += length


## 階の側の門。床が来ている間だけ開く。両脇の柵 1 m ずつと合わせて、幅 4 m の口（arch_4）を塞ぐ。
func _add_landing(top: bool) -> void:
	var body := WorldPart.add_body(self, 2, &"wood")
	_add_gate(body, body, _get_entry(top, LANDING_LINE, 0.0), [top])
	for along: float in [-1.5, 1.5]:
		var at := _get_entry(top, LANDING_LINE, along)
		WorldPart.place(body, part, ["lift_6_rail_1"]).transform = at
		WorldPart.add_box(body, Vector3(1.0, FENCE_HEIGHT, 0.16), at * Vector3(0, FENCE_HEIGHT * 0.5, 0), at.basis.get_euler().y)


func _add_gate(body: CollisionObject3D, holder: Node3D, at: Transform3D, tops: Array[bool]) -> void:
	var gate := Gate.new()
	var frame := WorldPart.place(holder, part, ["lift_6_jamb", "lift_6_gate"])
	frame.transform = at
	gate.look = WorldPart.find(frame, "lift_6_gate")
	gate.solid = WorldPart.add_box(body, Vector3(GATE_WIDTH, FENCE_HEIGHT, 0.16), at * Vector3(0, FENCE_HEIGHT * 0.5, 0), at.basis.get_euler().y)
	gate.tops = tops
	_gates.append(gate)


## 乗り口の線の上の点。+Z が外。along は縁に沿ったずれ。
func _get_entry(top: bool, line: float, along: float) -> Transform3D:
	var turn := Basis(Vector3.UP, deg_to_rad(entry_top if top else entry_bottom))
	var shift := shift_top if top else shift_bottom
	return Transform3D(turn, turn * Vector3(shift + along, 0, line) + Vector3.UP * (rise if top else 0.0))


func _build_levers() -> void:
	_lever = _add_lever(_deck_look, _get_lever_place())
	_lever.pulled.connect(_on_deck_pulled)
	for top: bool in [false, true]:
		var call := _add_lever(self, _get_entry(top, LANDING_LINE + CALL_BACK, CALL_SIDE * call_side))
		call.pulled.connect(func(_player: Player) -> void: send(top))
		_calls.append(call)


## 床の梃子は、乗り口の無い縁の手前。+Z（使う人の側）が床の真ん中を向く。
func _get_lever_place() -> Transform3D:
	for yaw: float in [180.0, 90.0, 270.0, 0.0]:
		if not [wrapf(entry_bottom, 0.0, 360.0), wrapf(entry_top, 0.0, 360.0)].has(yaw):
			var out := Vector3.BACK.rotated(Vector3.UP, deg_to_rad(yaw))
			return Transform3D(Basis.looking_at(out), out * LEVER_AT)
	return Transform3D.IDENTITY


func _add_lever(parent: Node3D, at: Transform3D) -> Lever:
	var lever := Lever.new()
	lever.part = part
	lever.transform = at
	parent.add_child(lever)
	return lever


## 使えるのは、止まっている間だけ。階の梃子は、床がそこに無いときだけ。
func _match_levers() -> void:
	var resting := _step == Step.RESTING
	_lever.is_ready = resting
	_calls[0].is_ready = resting and is_at_top() and _is_unlocked()
	_calls[1].is_ready = resting and not is_at_top()
	if resting:
		_lever.release()
		for call: Lever in _calls:
			call.release()


func _on_deck_pulled(_player: Player) -> void:
	if not _is_unlocked():
		GameState.set_flag(flag_id)
		SaveManager.request_autosave()
		Game.get_ui().show_toast(DataDB.get_text(&"toast_lift"))
	send(not is_at_top())


func _build_chains() -> void:
	var length := CHAIN * CHAIN_SCALE
	for corner: Vector2 in [Vector2(-LINE, -LINE), Vector2(-LINE, LINE), Vector2(LINE, -LINE), Vector2(LINE, LINE)]:
		var y := CHAIN_FROM
		while y < rise + CHAIN_OVER:
			var link := WorldPart.place(self, chain)
			link.position = Vector3(corner.x, y, corner.y)
			link.scale = Vector3.ONE * CHAIN_SCALE
			y += length
