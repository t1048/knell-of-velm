extends ActorBase
## 検証用の部屋に置く、仮の相手。ロックオンと、盾・受け流し・被弾の確認に使う。
## attacks が true なら、近くの主人公へ、弱 → 強 → 受け流し不可 の順に決まった間隔で杖を振る。
## 振りかぶりの間、杖が光る: 白 = 弱、青 = 強、赤橙 = 盾も受け流しも効かない（combat.md 11 章）。
# STUB: ENM-5 … 防げない技を持つ鐘割りが来たら、lock_dummy.gd・lock_dummy.tscn と test_room.tscn の LockDummies を消す。
# 消すものなので、技の値は data/ でなくここに書く。

const HEALTH := 200.0
const POISE := 60.0
const POISE_WAIT := 6.0  ## 当てられてから、体幹が戻り始めるまでの秒（combat.md 3 章）
const POISE_REGEN := 20.0
const REVIVE_SECONDS := 4.0
const GRAVITY := 22.0
const MAX_FALL := 30.0

const REACH := 4.0  ## 主人公がこれより近ければ振る m
const REST := 1.5  ## 振り終わってから次までの秒
const RETURN := 0.45  ## 振り抜いた後、杖を戻す秒
const TURN_SPEED := 180.0  ## 振りかぶりの間の向き直り 度/秒
const TURN_STOP := 0.12  ## 判定のこれだけ前に向き直りが止まる秒
const STAGGER := 2.6  ## 受け流された・体幹が崩れた後に止まる秒
const REST_POSE := Vector3(-60.0, -25.0, 0.0)  ## 杖の向き。度
## windup = 予備動作の秒、active = 判定の秒、from → to = 杖の向き（度）
const MOVES: Array[Dictionary] = [
	{
		"id": &"dummy_light", "windup": 0.6, "active": 0.14, "damage": 60.0, "poise": 20.0, "guard": 20.0,
		"weight": Defs.HitWeight.LIGHT, "safe": true, "stop": 0.05,
		"color": Color(0.8, 0.95, 1.0), "from": Vector3(0.0, 100.0, 0.0), "to": Vector3(0.0, -60.0, 0.0),
	},
	{
		"id": &"dummy_heavy", "windup": 0.9, "active": 0.16, "damage": 110.0, "poise": 45.0, "guard": 60.0,
		"weight": Defs.HitWeight.HEAVY, "safe": true, "stop": 0.1,
		"color": Color(0.0, 0.2, 1.0), "from": Vector3(115.0, 0.0, 0.0), "to": Vector3(-35.0, 0.0, 0.0),
	},
	{
		"id": &"dummy_danger", "windup": 1.2, "active": 0.2, "damage": 140.0, "poise": 70.0, "guard": 0.0,
		"weight": Defs.HitWeight.KNOCKDOWN, "safe": false, "stop": 0.1,
		"color": Color(1.0, 0.16, 0.0), "from": Vector3(-5.0, -140.0, 0.0), "to": Vector3(-5.0, 80.0, 0.0),
	},
]

@export var stroll: float = 0.0  ## 左右へ歩く幅 m。0 なら動かない
@export var stroll_speed: float = 1.2
@export var attacks: bool = false

var _home: Vector3
var _side: float = 1.0
var _next: int = 0
var _move: Dictionary = {}  ## 今の技。振っていなければ空
var _time: float = 0.0  ## 技の先頭からの秒。振っていなければ、振り終わってからの秒
var _struck: bool = false  ## この技の判定を出したか
var _stagger: float = 0.0
var _glow := StandardMaterial3D.new()

@onready var _arm := $Hitboxes as Node3D
@onready var _staff := $Hitboxes/staff as Hitbox
@onready var _body := $Body as Node3D


func _ready() -> void:
	super()
	_home = global_position
	_health.setup(HEALTH)
	died.connect(_on_died)
	_poise.setup(POISE, POISE_WAIT, POISE_REGEN)
	_poise.broken.connect(_on_poise_broken)
	_arm.visible = attacks
	_arm.rotation_degrees = REST_POSE
	_glow.albedo_color = Color(0.1, 0.12, 0.13)
	_glow.emission_enabled = true
	_glow.emission_energy_multiplier = 0.0
	($Hitboxes/staff/Mesh as MeshInstance3D).material_override = _glow


func _think(delta: float) -> void:
	var across := global_position.x - _home.x
	if absf(across) > stroll * 0.5:
		_side = -signf(across)
	velocity.x = _side * stroll_speed if stroll > 0.0 and is_alive() and _stagger <= 0.0 else 0.0
	velocity.z = 0.0
	apply_gravity(GRAVITY, MAX_FALL, delta)
	if is_alive() and not _update_stagger(delta) and attacks:
		_fight(delta)


## 受け流された。技をやめて、のけぞったまま止まる。
func on_parried(by: ActorBase) -> void:
	super(by)
	_stop_move()
	_stagger = STAGGER


## のけぞっている間は true。
func _update_stagger(delta: float) -> bool:
	var was_down := _stagger > 0.0
	_stagger = maxf(_stagger - delta, 0.0)
	_body.rotation_degrees.x = move_toward(_body.rotation_degrees.x, 22.0 if _stagger > 0.0 else 0.0, 240.0 * delta)
	if _stagger > 0.0:
		_time = 0.0
		_arm.rotation_degrees = _arm.rotation_degrees.lerp(REST_POSE, minf(delta * 8.0, 1.0))
	elif was_down and _poise.get_current() <= 0.0:
		_poise.restore_full()
	return _stagger > 0.0


func _fight(delta: float) -> void:
	_time += delta
	var player := Game.get_player()
	var gap := player.global_position - global_position if player != null and player.is_alive() else Vector3.INF
	if _move.is_empty():
		if gap.length() > REACH:
			return
		turn_toward(gap, TURN_SPEED, delta)
		if _time >= REST:
			_start_move()
		return
	_swing(gap, delta)


func _start_move() -> void:
	_move = MOVES[_next]
	_next = (_next + 1) % MOVES.size()
	_time = 0.0
	_struck = false
	_glow.emission = _move["color"]
	if not _move["safe"]:
		Fx.warn_flash(self, _move["windup"])


func _swing(gap: Vector3, delta: float) -> void:
	var windup: float = _move["windup"]
	var hit_end: float = windup + float(_move["active"])
	var from: Vector3 = _move["from"]
	var to: Vector3 = _move["to"]
	if _time < windup:
		if _time < windup - TURN_STOP and gap.is_finite():
			turn_toward(gap, TURN_SPEED, delta)
		_glow.emission_energy_multiplier = lerpf(0.3, 1.3, _time / windup)
		_arm.rotation_degrees = REST_POSE.lerp(from, smoothstep(0.0, 0.7, _time / windup))
	elif _time < hit_end:
		if not _struck:
			_struck = true
			_arm.rotation_degrees = from
			_staff.begin(_make_hit())
		_arm.rotation_degrees = from.lerp(to, (_time - windup) / float(_move["active"]))
	else:
		_staff.end()
		_glow.emission_energy_multiplier = 0.0
		_arm.rotation_degrees = to.lerp(REST_POSE, smoothstep(0.0, 1.0, (_time - hit_end) / RETURN))
		if _time >= hit_end + RETURN:
			_stop_move()


func _stop_move() -> void:
	_staff.end()
	_move = {}
	_time = 0.0
	_glow.emission_energy_multiplier = 0.0


func _make_hit() -> HitData:
	var hit := HitData.new()
	hit.attacker = self
	hit.move_id = _move["id"]
	hit.damage = _move["damage"]
	hit.poise_damage = _move["poise"]
	hit.guard_stamina = _move["guard"]
	hit.weight = _move["weight"]
	hit.guardable = _move["safe"]
	hit.parryable = _move["safe"]
	hit.hit_stop = _move["stop"]
	return hit


## 体幹が 0 になった。のけぞりが終わると全快する。
func _on_poise_broken() -> void:
	end_hitboxes()
	_stop_move()
	_stagger = STAGGER


## 倒れたら消え、しばらくして元の場所へ戻る。
func _on_died(_actor: ActorBase) -> void:
	hide()
	_stop_move()
	_stagger = 0.0
	($Collision as CollisionShape3D).set_deferred(&"disabled", true)
	await get_tree().create_timer(REVIVE_SECONDS, false, true).timeout
	if not is_inside_tree():
		return
	global_position = _home
	velocity = Vector3.ZERO
	reset_physics_interpolation()
	_health.setup(HEALTH)
	_poise.restore_full()
	($Collision as CollisionShape3D).disabled = false
	show()
