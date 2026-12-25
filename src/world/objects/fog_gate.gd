class_name FogGate
extends Interactable
## 霧の壁（world.md 11 章）。触れると、1 秒ほどかけて歩いて通り抜ける。体のまわりだけ霧が晴れる。
## いつでも体と敵を止める。戦いの間（seal）は濃くなり、出入りできない。+Z が外、−Z が闘技場の中。
## 使い方（BossArena）: entered で戦いを始めて seal、主人公が倒れたら unseal、倒したら印を立てて dissolve。
## 通り抜ける途中で殴られたら止まる。霧の中に残っても、離れるまでは体を止めない。

signal entered(player: Player)  ## 外から中へ抜けた
signal left(player: Player)  ## 中から外へ抜けた

const SPEED := 1.8  ## 歩く速さ m/s。クリップ walk_f と同じ
const CLEAR := 0.62  ## 壁の真ん中からこれだけ離れたら、また止める m。体の太さ + 壁の半分
const PART_IN := 0.25  ## 体のまわりが晴れるまで 秒
const SEAL_TIME := 0.8
const DISSOLVE_TIME := 3.0
const DENSITY := 0.62
const EMPTY := -0.6  ## 霧が全く見えない濃さ
const PEEK := 0.6  ## 戦いの間、カメラが壁の中側のこの近さから外に居れば、霧を透かす m
const PEEK_TIME := 0.2
const CUT := 1.5  ## カメラが 1 コマでこれより動いたら、絵が切り替わったとみなし、待たずに透かす m
const CHEST := 1.0
const WIDE_HALF := 3.55  ## 幅 8 m の霧で、端から体 1 つぶん内側までを立つ所にする m
const WALL_HALF := 0.15  ## 壁の半分の厚み m

@export var part: PackedScene  ## fog_gate の .glb
@export var wide: bool = false  ## 幅 8 m の口（D-i）。false なら 4 m（arch_4）
@export var passable: bool = true  ## false なら、触れても入れない（出口の側）
@export var flag_id: StringName  ## この印が立っていれば、霧は無い。&"a.boss.garum" など
@export var color: Color = Color(0.47, 0.56, 0.59)  ## 区域の霧の色に合わせる
@export var shade: Color = Color(0.16, 0.24, 0.28)

var _looks: Array[ShaderMaterial] = []
var _sheets: Array[Node3D] = []
var _wall: StaticBody3D
var _sealed: bool = false
var _gone: bool = false
var _seal: float = 0.0
var _part: float = 0.0
var _density: float = DENSITY
var _peek: float = 0.0  ## 1 で、霧が見えない
var _eye: Vector3  ## 前のコマのカメラの場所
var _passing: Player  ## 今、通り抜けている人。離れるまで、壁はこの人を止めない
var _walking: bool = false
var _way: float = -1.0  ## 進む向き。−1 なら中（−Z）へ
var _from_outside: bool = true


func _ready() -> void:
	action = &"fog"
	prompt_key = &"prompt_fog"
	process_priority = 1  # カメラが動いた後に、透かすかを決める
	if GameState.has_flag(flag_id):
		_gone = true
		collision_layer = 0
		set_process(false)
		set_physics_process(false)
		return
	var width := 8.0 if wide else 4.0
	for x: float in ([-2.0, 2.0] if wide else [0.0]):
		var look := WorldPart.place(self, part, ["fog_gate_b" if wide else "fog_gate_a"])
		look.position.x = x
		_sheets.append(look)
		var material := WorldPart.own_material(WorldPart.find(look, "fog_gate_b" if wide else "fog_gate_a"))
		material.set_shader_parameter(&"color", color)
		material.set_shader_parameter(&"shade", shade)
		material.set_shader_parameter(&"shift", x)
		_looks.append(material)
	_wall = WorldPart.add_body(self, 1 << 8, &"stone")
	WorldPart.add_box(_wall, Vector3(width, 4.5, 0.3), Vector3(0, 2.25, 0))
	if wide:
		var data := get_action()
		WorldPart.add_box(self, Vector3(width, ZONE_HEIGHT, (data.stand.y + data.reach) * 2.0), Vector3(0.0, ZONE_MIDDLE, 0.0))
	Events.player_spawned.connect(func(_player: Player) -> void: _let_go())
	set_process(false)
	set_physics_process(false)


# --- 闘技場が呼ぶ ---

## 戦いの始まり。濃くなり、触れても入れない。
func seal() -> void:
	_sealed = true
	set_process(not _gone)


func unseal() -> void:
	_sealed = false
	set_process(not _gone)


func is_sealed() -> bool:
	return _sealed


## 倒した。すぐ通れるようになり、霧はゆっくり消える。印は闘技場が立てる。
func dissolve() -> void:
	if _gone:
		return
	_gone = true
	collision_layer = 0
	_wall.collision_layer = 0
	set_process(true)


func is_gone() -> bool:
	return _gone


# --- 使われる ---

func can_interact(player: Player) -> bool:
	return passable and not _sealed and not _gone and (_passing == null or _passing == player)


func get_aim_point(player: Player) -> Vector3:
	if not wide:
		return global_position
	var local := to_local(player.global_position)
	var x := clampf(local.x, -WIDE_HALF, WIDE_HALF)
	var z := WALL_HALF if local.z >= 0.0 else -WALL_HALF
	return to_global(Vector3(x, 0.0, z))


func get_stands(player: Player) -> Array[Transform3D]:
	if not wide:
		return super(player)
	var data := get_action()
	var frame := global_transform.orthonormalized()
	var x := clampf(to_local(player.global_position).x, -WIDE_HALF, WIDE_HALF)
	var way := frame.basis.rotated(Vector3.UP, PI) if data.both_sides and is_behind(player) else frame.basis
	return [Transform3D(way, frame.origin + frame.basis * Vector3(x, 0.0, 0.0) + way * Vector3(data.stand.x, 0.0, data.stand.y))]


func begin_use(player: Player) -> void:
	_let_go()
	_passing = player
	_walking = true
	_from_outside = not is_behind(player)
	_way = -1.0 if _from_outside else 1.0
	player.add_collision_exception_with(_wall)
	AudioManager.play_sfx(&"fog_pass")
	set_process(true)
	set_physics_process(true)


## 歩くクリップに合わせて、体を進める。
func advance_use(_time: float) -> void:
	if _walking and _passing != null:
		_passing.get_motor().push(global_basis.z.normalized() * _way * SPEED, get_physics_process_delta_time())


## 歩き切ったか、途中で止められた。壁から離れたかは _physics_process が見る。
func end_use(_used: bool) -> void:
	_walking = false


## 壁から離れたら、どちらへ抜けたかを知らせて、また止めるようにする。
func _physics_process(_delta: float) -> void:
	if not is_instance_valid(_passing):
		_passing = null
		set_physics_process(false)
		return
	var depth := to_local(_passing.global_position).z
	if _walking or absf(depth) < CLEAR:
		return
	var player := _passing
	_let_go()
	if (depth > 0.0) != _from_outside:
		(entered if _from_outside else left).emit(player)


func _let_go() -> void:
	if is_instance_valid(_passing):
		_passing.remove_collision_exception_with(_wall)
	_passing = null
	_walking = false
	set_physics_process(false)


func _exit_tree() -> void:
	if is_instance_valid(_passing):
		_passing.remove_collision_exception_with(_wall)


# --- 見た目 ---

func _process(delta: float) -> void:
	_seal = move_toward(_seal, 1.0 if _sealed and not _gone else 0.0, delta / SEAL_TIME)
	_part = move_toward(_part, 1.0 if _passing != null else 0.0, delta / PART_IN)
	if _gone:
		_density = move_toward(_density, EMPTY, delta * (DENSITY - EMPTY) / DISSOLVE_TIME)
	_peek = move_toward(_peek, 1.0 if _is_seen_from_outside() else 0.0, 1.0 if _is_cut() else delta / PEEK_TIME)
	for look: ShaderMaterial in _looks:
		look.set_shader_parameter(&"sealed", _seal * (1.0 - _peek))
		look.set_shader_parameter(&"part", _part)
		look.set_shader_parameter(&"density", lerpf(_density, EMPTY, _peek))
		if _passing != null:
			look.set_shader_parameter(&"part_at", _passing.get_global_transform_interpolated().origin + Vector3.UP * CHEST)
	for sheet: Node3D in _sheets:
		sheet.visible = _peek < 1.0
	if _gone and _density <= EMPTY:
		for child: Node in get_children():
			if child is Node3D and not child is CollisionShape3D:
				(child as Node3D).hide()
		set_process(false)
	elif not _gone and not _sealed and _passing == null and _part == 0.0 and _seal == 0.0 and _peek == 0.0:
		set_process(false)


## 演出の絵が切り替わったコマか。操作が戻る時、カメラは霧の外に来るので、一瞬でも残すと画面が霧で埋まる。
func _is_cut() -> bool:
	var rig := Game.get_camera()
	if rig == null:
		return false
	var before := _eye
	_eye = rig.get_camera().global_position
	return _eye.distance_to(before) > CUT


## 戦いの間、主人公が霧のそばに居ると、カメラは霧の外へ出る。そのままでは、濃い霧で何も見えない。
func _is_seen_from_outside() -> bool:
	var rig := Game.get_camera()
	return _sealed and rig != null and to_local(rig.get_camera().global_position).z > -PEEK
