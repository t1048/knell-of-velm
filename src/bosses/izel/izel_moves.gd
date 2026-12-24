class_name IzelMoves
extends BossBase
## 塩の聖女イゼル（combat.md 14 章）。固有なのは、両手の刃の出し入れ（子の Blades）、塩の技 3 つ（子の Salt）、
## 突進で塩の柱（SaltPillar）を折ってよろけること、登場の細い光（子の Lamp）と、撃破で体が白く固まること。
## 技の時刻は data/moves/izel.json、選び方・段階・演出は data/bosses.json。突進の進み方は states/boss_attack.gd。

const CHEST_BELL := &"chest_bell"
const CHANGE_VOICE := &"izel_dash_voice"  ## 段階の変わり目。ここから加わる三連突進と同じ、上がる声
const CHANGE_CRACK := &"salt_shard"
const CHANGE_SHARE := Vector2(0.25, 0.2)  ## 変わり目で、刃が砕けて縮む割合と秒。伸び直すのはクリップの blade
const BLADE_DUST := &"salt_fall"
const STEP_DUST := 0.55
const FEET: Dictionary[String, StringName] = {"L": &"LeftFoot", "R": &"RightFoot"}
const HARD := Color(0.80, 0.85, 0.84)  ## 固まった塩の白（art.md 1 章）
const HARD_COVER := 0.9  ## 固まり切ったとき、元の色を隠す割合
const RUSHES: Array[StringName] = [&"salt_dash", &"dash_chain"]
const BLOCKED: Array[StringName] = [IzelSalt.SPIKES, IzelSalt.SHARDS]  ## 柱に防がれる技
const RAM := 0.15  ## 突進で柱をかすめても、ぶつかったとみなす余裕 m
const RAM_STOP := 0.12  ## ぶつかった瞬間に止まる秒
const LAMP_FADE := 0.8
const LAMP_HEIGHT := 8.6  ## 体の足元から m。聖堂の天井は 9 m

var _lamp_energy: float = 0.0
var _lamp_goal: float = 0.0
var _hard: StandardMaterial3D
var _hard_goal: float = 0.0
var _hard_rate: float = 0.0

@onready var _blades := $Blades as IzelBlades
@onready var _salt := $Salt as IzelSalt
@onready var _lamp := $Lamp as SpotLight3D


func _ready() -> void:
	_lamp_energy = _lamp.light_energy
	_lamp.light_energy = 0.0
	super()
	_salt.setup(self, _blades)
	vanish_time = 0.12  # 像は同じ形・同じ所に置かれる。長く薄れさせると、衣の中の脚が透ける
	vanish_sink = 0.0


func setup(data: EnemyData, region: RegionData) -> void:
	_blades.setup(get_anim())
	super(data, region)


func _physics_process(delta: float) -> void:
	super(delta)
	if not is_frozen():
		_ram_pillar()
		_salt.follow(get_anim().get_time())
		_harden(delta)


func _process(delta: float) -> void:
	_lamp.light_energy = move_toward(_lamp.light_energy, _lamp_goal * _lamp_energy, _lamp_energy * delta / LAMP_FADE)
	_lamp.visible = _lamp.light_energy > 0.0


# --- 柱へ突っ込む ---

## 突進の体が柱に届いたら、柱が折れ、技が止まってよろける。体幹も減るので、柱へ誘い続ければ崩せる。
func _ram_pillar() -> void:
	if get_state() != ATTACK or not get_current_state().call(&"is_rushing"):
		return
	var way := get_facing()
	for node: Node in get_tree().get_nodes_in_group(SaltPillar.GROUP):
		var pillar := node as SaltPillar
		if pillar.is_rammed(global_position, way, _get_body_radius() + RAM):
			pillar.shatter(way)
			_reel(-way)
			return


## 相手が柱の陰にいれば、防がれる塩の技をやめ、突進の届く所まで寄って、柱ごと打ち抜こうとする。だから、柱へ誘える。
func weigh_move(id: StringName, weight: float) -> float:
	var special := get_boss_data().special
	if RUSHES.has(id) and _is_target_hidden():
		return weight * special[&"hidden_rush"]
	if BLOCKED.has(id) and _is_target_hidden():
		return weight * special[&"hidden_salt"]
	return weight


func _is_target_hidden() -> bool:
	var target := get_target()
	if target == null:
		return false
	var seen := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(get_lock_point(), target.get_lock_point(), Hitbox.WALL_MASK))
	return not seen.is_empty() and (seen["collider"] as Node).get_parent() is SaltPillar


func _reel(way: Vector3) -> void:
	var special := get_boss_data().special
	_poise.set_armor(0.0)
	if _poise.damage(_poise.get_maximum() * special[&"pillar_poise"]):
		_machine.force(STAGGER)
	else:
		_machine.force(REEL, {"way": way, "seconds": special[&"pillar_reel"]})
	freeze(RAM_STOP)


# --- 始まりと終わり ---

func reset_to_spawn() -> void:
	super()
	_soften()
	_show_waiting()


func set_known(known: bool) -> void:
	super(known)
	if not is_fighting():
		_show_waiting()


func start_fight(player: Player) -> void:
	super(player)
	_blades.move_to(1.0, 0.0)  # 登場を飛ばしても、刃は出ている
	_lamp_goal = 0.0


func lie_dead() -> void:
	super()
	_blades.put(0.0)
	_lamp_goal = 0.0


## 登場を見せる前は、刃の無い手でひざまずき、上から細い光が落ちている。2 回目からは、刃を出して構えて待つ。
func _show_waiting() -> void:
	_blades.put(1.0 if is_known() else 0.0)
	_lamp_goal = 0.0 if is_known() else 1.0
	_lamp.light_energy = _lamp_goal * _lamp_energy  # 遠ければすぐ処理が止まるので、待たずに決める
	_lamp.visible = not is_known()
	_lamp.global_position = get_home().origin + Vector3.UP * LAMP_HEIGHT


## 段階の変わり目: 刃が砕けて縮み、腕を広げて、もっと鋭く伸び直す。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if from == ATTACK:
		_salt.stop()
	if to == ACT and is_fighting():
		AudioManager.play_sfx_at(CHANGE_VOICE, get_lock_point())
		AudioManager.play_sfx_at(CHANGE_CRACK, get_lock_point())
		_blades.move_to(CHANGE_SHARE.x, CHANGE_SHARE.y)
		_drop_blade_dust()


# --- クリップの合図（data/README.md） ---

func _on_action_event(event_name: StringName, value: String) -> void:
	super(event_name, value)
	match event_name:
		&"blade":
			var parts := value.split_floats(",")
			_blades.move_to(parts[0], parts[1])
			if get_state() == DEATH:
				_drop_blade_dust()
		&"listen":
			_ring_chest_bell()
		&"floor_glow":
			_salt.glow_floor(value == "on")
		&"plant" when get_state() == ATTACK:
			_salt.crack_floor()
		&"float" when get_state() == ATTACK:
			_salt.float_shards()
		&"harden":
			var parts := value.split_floats(",")
			_hard_goal = parts[0]
			_hard_rate = 1.0 / maxf(parts[1], 0.01)
		&"foot" when get_state() == ATTACK:
			Fx.spawn_sized(&"dust", _get_foot_point(value), Vector3.UP, STEP_DUST)


## 主人公の胸の割れた小鐘が 1 回鳴る。歌が止まるのは、これを聞いたから。
func _ring_chest_bell() -> void:
	var player := Game.get_player()
	if player != null:
		AudioManager.play_sfx_at(CHEST_BELL, player.get_lock_point())


func _drop_blade_dust() -> void:
	for side: int in 2:
		Fx.spawn(BLADE_DUST, _blades.get_point(side, IzelBlades.HALF))


func _get_foot_point(foot: String) -> Vector3:
	var skeleton := get_anim().get_skeleton()
	var at := skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(FEET.get(foot, FEET["R"]))).origin
	return Vector3(at.x, global_position.y + 0.06, at.z)


# --- 撃破: 白く固まる ---

func _harden(delta: float) -> void:
	if _hard_goal <= 0.0:
		return
	if _hard == null:
		_hard = StandardMaterial3D.new()
		_hard.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_hard.albedo_color = Color(HARD, 0.0)
		_hard.roughness = 0.6
		for mesh: Node in get_anim().find_children("*", "MeshInstance3D", true, false):
			(mesh as MeshInstance3D).material_overlay = _hard
	_hard.albedo_color.a = move_toward(_hard.albedo_color.a, _hard_goal * HARD_COVER, _hard_rate * HARD_COVER * delta)


func _soften() -> void:
	_hard_goal = 0.0
	if _hard != null:
		_hard = null
		for mesh: Node in get_anim().find_children("*", "MeshInstance3D", true, false):
			(mesh as MeshInstance3D).material_overlay = null


## 体が像に入れ替わる所に、塩がひと降りする（BossArena が像を置く）。
func begin_vanish(_seconds: float) -> void:
	Fx.spawn_sized(BLADE_DUST, global_position + Vector3.UP * 1.9, Vector3.UP, 1.4)
	Fx.spawn_sized(&"salt_burst", global_position + Vector3.UP * 1.2, Vector3.UP, 2.2)
