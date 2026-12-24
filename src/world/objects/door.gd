class_name Door
extends Interactable
## 扉（architecture.md 5.9、world.md 7 章）。1 つの部品で 4 通りに使う。置き方は README.md。
##   押す扉         … 何も選ばない。表からも裏からも開く
##   片側の扉       … open_side_only。+Z の側からだけ開き、裏では文が出る
##   閂の扉（近道） … open_side_only と bolted。閂を外して開ける
##   鐘の門         … needs。印が全部立つまで開かず、調べると文が出る
## 一度開いたら flag_id の印が立ち、閉じない。境の通路の端の扉は RegionGate が動かすので、gate_door にそれを選ぶ
## （ここは案内と印だけを受け持ち、印が立てば RegionGate が開ける）。
## 手が触れている間は props の表のとおりに回し、手が離れた後は自分の勢いで開き切る（animation.md 8 章）。

const HINGE := 1.08  ## 押す拳から、小扉の軸まで m
const HINGE_BEHIND := 0.78  ## 軸が体の右になる側から押すとき
const HINGE_FIST := 1.71  ## 大扉。拳の押す葉（体の右）
const HINGE_SHIELD := 1.645  ## 大扉。盾の押す葉（体の左）
const RELEASE := 0.86  ## 手の動きがいちばん速い時刻。ここから扉が自分で動く
const OPEN := 95.0
const SPRING := 4.0  ## 開き切るまでの速さ。大きいほど速い
const BACK_SPEED := 60.0  ## 途中でやめたとき、閉じる速さ 度/秒
const BOLT_TIME := Vector2(0.04, 0.32)  ## 閂を引く時刻（始め、終わり）。手が触れるのは 0.34
const BOLT_SLIDE := 0.45
const SALT_HEIGHT := 2.2  ## 初めて動いた時に、塩がこぼれる高さ m
const NOTE_OUT := 0.25  ## 文の出る所を、板の面から手前へ出す m。板の中だと、板に遮られて選べない

@export var flag_id: StringName  ## 開いた印。&"a.shortcut.pier_gate" など。空なら覚えない
@export var part: PackedScene  ## door_2 か door_4 の .glb。gate_door を選んだら要らない
@export var open_side_only: bool = false  ## +Z の側からだけ開く
@export var bolted: bool = false  ## 閂が掛かっている。案内と知らせも替わる
@export var needs: Array[StringName] = []  ## この印が全部立つと開く。手では開かない
@export var locked_text: StringName = &"locked_side"  ## 開かない側で調べたときの文
@export var counts_needs: bool = false  ## 文を、立った印の数で替える（locked_great_0〜2）
@export var gate_door: NodePath  ## 境の通路の端の扉（RegionGateDoor）
@export var sound: StringName = &"door_wood"
@export var kit: Material  ## 区域の材質。空なら部品のまま

var _leaves: Array[MeshInstance3D] = []  ## 小扉は 1 枚、大扉は左・右
var _angles: Array[float] = []
var _speeds: Array[float] = []
var _solids: Array[CollisionShape3D] = []
var _bar: MeshInstance3D
var _passage: NavigationRegion3D  ## 敵の道。開いている間だけある
var _note: LockedNote
var _gate: RegionGateDoor
var _way: float = 1.0  ## 開く側。1 なら −Z へ
var _held: bool = false  ## 手が触れている
var _open: bool = false
var _slid: float = 0.0  ## 閂を引いた割合

@onready var _fist := PropTrack.find(&"push", &"fist_forward")
@onready var _shield := PropTrack.find(&"push", &"shield_forward")


func _ready() -> void:
	if flag_id != &"" and not ProgressData.is_flag(flag_id):
		push_error("Door %s: 印の形が違う: %s" % [name, flag_id])
	if not gate_door.is_empty():
		_gate = get_node(gate_door) as RegionGateDoor
	else:
		_build()
	action = &"door_2" if (_gate.get_leaf_count() if _gate != null else _leaves.size()) == 1 else &"door_4"
	prompt_key = &"prompt_bolt" if bolted else &"prompt_door"
	_add_note()
	set_physics_process(false)
	set_open(_is_done(), true)
	Events.flag_changed.connect(_on_flag_changed)


func is_open() -> bool:
	return _open


## 開け閉めする。instant なら、動きも音も無しですぐその形にする。印は変えない。
func set_open(opened: bool, instant: bool) -> void:
	_open = opened
	_held = false
	if is_instance_valid(_note):
		_note.collision_layer = 0 if opened else INTERACTABLE_LAYER
	if _gate != null:
		return
	_passage.enabled = opened
	for solid: CollisionShape3D in _solids:
		solid.set_deferred(&"disabled", opened)
	if instant:
		_angles.fill(OPEN if opened else 0.0)
		_speeds.fill(0.0)
		_slid = 1.0 if opened else 0.0
		_pose()
	set_physics_process(not instant)


# --- 使われる ---

func can_interact(player: Player) -> bool:
	if not needs.is_empty() or _open or _is_far_gate() or open_side_only and is_behind(player):
		return false
	return _held or _gate != null or _angles.all(func(angle: float) -> bool: return angle == 0.0)


func begin_use(player: Player) -> void:
	_held = true
	_way = -1.0 if is_behind(player) else 1.0
	if bolted:
		AudioManager.play_sfx_at(&"lever", global_position + Vector3.UP)


func advance_use(time: float) -> void:
	if not _held:
		return
	if bolted:
		_slid = maxf(_slid, smoothstep(BOLT_TIME.x, BOLT_TIME.y, time))
	if _gate != null:
		_gate.push(rad_to_deg(atan(_fist.sample(time) / HINGE_FIST)), to_global(Vector3(0, 0, _way)))
		return
	var turned: Array[float] = []
	if _leaves.size() == 1:
		turned = [rad_to_deg(atan(_fist.sample(time) / (HINGE if _way > 0.0 else HINGE_BEHIND)))]
	else:  # 裏から押すと、拳と盾の葉が入れ替わる
		var by_shield := rad_to_deg(atan(_shield.sample(time) / HINGE_SHIELD))
		var by_fist := rad_to_deg(atan(_fist.sample(time) / HINGE_FIST))
		turned = [by_shield, by_fist]
		if _way < 0.0:
			turned.reverse()
	for index: int in _leaves.size():
		_speeds[index] = (turned[index] - _angles[index]) / get_physics_process_delta_time()
		_angles[index] = turned[index]
	_held = time < RELEASE
	_pose()


## 開いた。ここから先は、体が離れても開き切る。
func interact(player: Player) -> void:
	super(player)
	var held := _held
	_open = true
	if flag_id != &"":
		GameState.set_flag(flag_id)
		SaveManager.request_autosave()
	set_open(true, false)
	_held = held
	if _gate == null:
		AudioManager.play_sfx_at(sound, global_position + Vector3.UP)
		_shed_salt()
	if open_side_only:
		Game.get_ui().show_toast(DataDB.get_text(&"toast_bolt" if bolted else &"toast_door"))


## 初めて動く扉から、つぎ目の塩がこぼれる。
func _shed_salt() -> void:
	Fx.spawn_sized(&"salt_fall", global_position + Vector3.UP * SALT_HEIGHT, Vector3.UP, 1.6)
	Fx.spawn_sized(&"dust", global_position + Vector3.UP * 0.08, Vector3.UP, 1.2)


func end_use(_used: bool) -> void:
	_held = false
	set_physics_process(_gate == null)


# --- 中身 ---

func _build() -> void:
	var look := WorldPart.place(self, part, [], kit)
	for suffix: String in ["_door", "_door_l", "_door_r"]:
		for node: Node in look.find_children("*" + suffix, "MeshInstance3D", true, false):
			_leaves.append(WorldPart.find_moving(look, node.name))
	var body_size := Vector3(1.94, 2.55, 0.15) if _leaves.size() == 1 else Vector3(1.94, 4.4, 0.24)
	for index: int in _leaves.size():
		_angles.append(0.0)
		_speeds.append(0.0)
		var side := -1.0 if index == 1 else 1.0
		_solids.append(WorldPart.add_box(WorldPart.add_body(_leaves[index], 1, &"wood"), body_size,
				Vector3((0.93 if _leaves.size() == 1 else 0.9) * side, body_size.y * 0.5, 0.0)))
		SeeThrough.watch(_leaves[index])
	_bar = look.find_child("*_bar", true, false) as MeshInstance3D
	if _bar != null:
		_bar.visible = bolted
		_bar.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_passage = WorldPart.add_passage(self, 2.0 if _leaves.size() == 1 else 4.0)


## 開かない側に、文の出る所を置く。鐘の門は表に、片側の扉は裏に。
func _add_note() -> void:
	if needs.is_empty() and not open_side_only:
		return
	_note = LockedNote.new()
	_note.text_key = locked_text
	_note.counts_flags = counts_needs
	_note.until_flags = needs
	_note.rotation.y = PI if open_side_only else 0.0
	_note.position.z = -NOTE_OUT if open_side_only else NOTE_OUT
	add_child(_note)


func _is_done() -> bool:
	if not needs.is_empty():
		return needs.all(func(flag: StringName) -> bool: return GameState.has_flag(flag))
	return flag_id != &"" and GameState.has_flag(flag_id)


## 境の通路で、今の区域の側でない扉。区域が入れ替わるまで待つ。
func _is_far_gate() -> bool:
	if _gate == null:
		return false
	var gate := _gate.get_parent() as RegionGate
	return gate != null and gate.get_home_door() != _gate


func _on_flag_changed(flag: StringName, value: bool) -> void:
	if value and not _open and (needs.has(flag) or flag == flag_id) and _is_done():
		set_open(true, false)
		if _gate == null:
			AudioManager.play_sfx_at(sound, global_position + Vector3.UP)


func _physics_process(delta: float) -> void:
	if _held or _gate != null:
		return
	var still := true
	for index: int in _leaves.size():
		if _open:
			# 行き過ぎずに止まるばね
			_speeds[index] += (SPRING * SPRING * (OPEN - _angles[index]) - 2.0 * SPRING * _speeds[index]) * delta
			_angles[index] = minf(_angles[index] + _speeds[index] * delta, OPEN)
			if OPEN - _angles[index] < 0.05:
				_angles[index] = OPEN
			still = still and _angles[index] == OPEN
		else:
			_speeds[index] = 0.0
			_angles[index] = move_toward(_angles[index], 0.0, BACK_SPEED * delta)
			still = still and _angles[index] == 0.0
	if _open:
		_slid = 1.0
	elif still:
		_slid = move_toward(_slid, 0.0, 4.0 * delta)
		still = _slid == 0.0
	_pose()
	if still:
		set_physics_process(false)


func _pose() -> void:
	for index: int in _leaves.size():
		_leaves[index].rotation.y = deg_to_rad(_angles[index]) * _way * (-1.0 if index == 1 else 1.0)
	if _bar != null:
		_bar.position.x = BOLT_SLIDE * _slid
