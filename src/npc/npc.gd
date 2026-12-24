class_name Npc
extends Interactable
## 話せる人（architecture.md 5.10）。置き方と、人を 1 人足す手順は src/npc/README.md。
## 原点は床、+Z がその人の正面（話しかける人の側）。人ごとの値は data/npcs.json、会話は data/text/dialogue.json。
## 話す流れ: 板が出る → 聞き終えたら印 → 開く画面（エダは能力）か、選んだ画面（トルクは店と打ち直し）→ 操作が戻る。
## 傷つかず、怒って話さなくなることも無い。斬られると、手を止めて顔を上げ、また仕事へ戻る。

const FACE_ANGLE := 100.0  ## 正面からこの角度までの所で話しかけられる 度
const BLEND := 0.3  ## 仕事と話す動きのつなぎ 秒
const CAMERA_IN := 0.7
const CAMERA_OUT := 0.6
const CAMERA_CUT := 0.2  ## 攻撃を受けて終わるときは、すぐ背後へ戻す
const GLANCE := 1.8  ## 近づいた人を見ている秒
const FORGET := 2.0  ## 気づく距離からさらにこれだけ離れたら、次はまた顔を上げる m
const TALKING := Vector2(1.0, 0.35)  ## 話す間の、首の向きと上げ下げの割合。上げ下げはクリップのうなずきを残す
const GLANCING := Vector2(0.85, 0.7)
const NEARBY := Vector2(0.3, 0.0)  ## 近くにいる間。目は手もとのまま、気配だけを追う
const LEAVE := &"leave"

@export var npc_id: StringName  ## data/npcs.json の ID
@export var place: StringName  ## いる部屋。dialogue.json の places と合わせる。&"a_e" など
@export var hidden_parts: PackedStringArray  ## 消しておく持ち物（.glb のメッシュの名前）。巡礼の荷など

var _data: NpcData
var _picker: DialoguePicker
var _view: TalkView
var _talking: bool = false
var _met: bool = false  ## 近づいた人に、もう顔を上げた
var _glance: float = 0.0  ## 見ている残り 秒
var _still: float = 0.0  ## 手を止めている残り 秒

@onready var _anim := $Body/Visual as AnimDriver
@onready var _gaze := $Gaze as NpcGaze


func _init() -> void:
	super()
	action = &"talk"
	prompt_key = &"prompt_talk"
	needs_calm = true


func _ready() -> void:
	_data = DataDB.get_npc(npc_id)
	_picker = DialoguePicker.new(npc_id, place)
	_anim.setup(npc_id)
	_anim.play_loop(_data.loop, 1.0, 0.0)
	_anim.action_event.connect(_on_action_event)
	_gaze.setup(_anim.get_skeleton(), _data.head_turn)
	for part: String in hidden_parts:
		(_anim.find_child(part, true, false) as Node3D).hide()
	_view = TalkView.new()
	add_child(_view)
	_add_body()
	Events.hit_landed.connect(_on_hit_landed)


# --- 話しかける ---

## 次に出る会話。話すことが無ければ空。
func get_dialogue_id() -> StringName:
	return _picker.pick()


func can_interact(player: Player) -> bool:
	var to := player.global_position - global_position
	to.y = 0.0
	return not _talking and global_basis.z.angle_to(to) <= deg_to_rad(FACE_ANGLE) and get_dialogue_id() != &""


func interact(player: Player) -> void:
	super(player)
	if can_interact(player) and Game.get_mode() == Game.Mode.PLAYING:
		_talk(player)


func is_talking() -> bool:
	return _talking


func _talk(player: Player) -> void:
	var id := get_dialogue_id()
	var ui := Game.get_ui()
	var camera := Game.get_camera()
	_talking = true
	_still = 0.0
	Game.set_scripted(true)
	_view.aim(get_eye(), player.global_position, camera.get_camera().global_position)
	camera.set_override(_view, CAMERA_IN)
	_anim.play_loop(_data.talk, 1.0, BLEND)
	var choices := []
	for screen: StringName in _data.menu:
		choices.append([screen, _data.menu[screen]])
	var result: StringName = await (ui.open_screen(&"dialogue", {
		"name": DataDB.get_text(_data.name), "lines": _picker.get_lines(id), "choices": choices,
	}) as DialogueScreen).finished
	_anim.play_loop(_data.loop, 1.0, BLEND)
	if result != DialogueScreen.INTERRUPTED:
		_picker.finish(id)  # 戻るボタンで飛ばしても、聞いたことにする（ui.md 6.10）
		var next := _data.opens if result == DialogueScreen.DONE else result if _data.menu.has(result) else &""
		if next != &"" and next != LEAVE:
			await ui.open_screen(next).tree_exited
			if not is_inside_tree():
				return  # 画面を開いたまま、ゲームが終わった
	_talking = false
	_met = true
	_glance = GLANCE  # 立ち去る人を、少しだけ見送る
	camera.set_override(null, CAMERA_CUT if result == DialogueScreen.INTERRUPTED else CAMERA_OUT)
	Game.set_scripted(false)


## 会話の後の画面を開いている間に攻撃を受けたら、画面を閉じて操作を返す。会話の板は、自分で終わる。
func _on_hit_landed(_hit: HitData, result: HitResult) -> void:
	if _talking and result.target is Player and result.outcome not in [Defs.Outcome.NONE, Defs.Outcome.EVADED]:
		Game.get_ui().close_all()


# --- 仕事と、気づき ---

func get_eye() -> Vector3:
	return global_position + Vector3.UP * _data.eye


## 斬られた（Hurtbox から）。刃は素通りし、音も火花も出ない。手を止めて、相手を見る。
func receive_hit(_hit: HitData) -> HitResult:
	if not _talking:
		_still = _data.startle
		_glance = _data.startle + GLANCE
	return HitResult.new()


func _physics_process(delta: float) -> void:
	_glance = maxf(_glance - delta, 0.0)
	_still = maxf(_still - delta, 0.0)
	if not _talking:
		_anim.play_loop(_data.loop, 0.0 if _still > 0.0 else 1.0)
	var player := Game.get_player()
	if player == null or not player.is_alive():
		_gaze.rest()
		return
	var distance := player.global_position.distance_to(global_position)
	if distance < _data.notice and not _met:
		_met = true
		_glance = GLANCE
	elif distance > _data.notice + FORGET:
		_met = false
	var watch := TALKING if _talking else GLANCING if _glance > 0.0 else NEARBY
	if _talking or distance < _data.notice or _glance > 0.0:
		_gaze.watch(player.get_lock_point() + Vector3.UP * (TalkView.PLAYER_EYE - player.lock_height), watch.x, watch.y)
	else:
		_gaze.rest()


func _on_action_event(event_name: StringName, value: String) -> void:
	if event_name == &"sfx":
		AudioManager.play_sfx_at(StringName(value), get_eye())


# --- 中身 ---

## 通り抜けられない体と、刃を受ける範囲。体は世界の低い物の層なので、カメラは通す。
func _add_body() -> void:
	var tube := CylinderShape3D.new()
	tube.radius = _data.body.x
	tube.height = _data.body.y
	var hurt := Hurtbox.new()
	hurt.collision_layer = Hitbox.ENEMY_HURT_MASK
	hurt.receiver = self
	for body: CollisionObject3D in [WorldPart.add_body(self, 2, &"stone"), hurt]:
		var shape := CollisionShape3D.new()
		shape.shape = tube
		shape.position.y = _data.body.y * 0.5
		body.add_child(shape)
	add_child(hurt)
