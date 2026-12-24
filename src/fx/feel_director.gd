class_name FeelDirector
extends Node
## 手応え: 起きた事 1 つにつき data/feel.json の行を 1 つ選び、効果・揺れ・振動を 1 回だけ出す（combat.md 11 章）。
## 停止だけは ActorBase が同じ表から読んで行う。音は AudioManager。Fx の子。
## 揺れと振動は、主人公が関わったときだけ。強さの設定は CameraRig と InputDevice が掛ける。

const SHIELD_BONE := &"WeaponL"
const SHIELD_FACE := 0.14  ## 盾の握りから面の外まで m
const RING := &"parry_ring"
const MARK := &"shield_mark"
const SPRINT_MARGIN := 0.5  ## 走りとダッシュの速さの、この割合より速ければ足もとに砂を出す
const FOOT_LIFT := 0.06  ## 足もとの効果を床から浮かせる m
const WORLD_MASK := 0b11  ## 床を調べる層: world と world_low

var _player: Player
var _was: StringName  ## 主人公の、1 つ前の状態
var _veil := HurtVeil.new()


func _ready() -> void:
	add_child(_veil)
	Events.player_spawned.connect(_on_player_spawned)
	Events.player_died.connect(_on_player_died)
	Events.hit_landed.connect(_on_hit_landed)
	Events.critical_landed.connect(_on_critical.bind(&"critical", 1.0))
	Events.critical_pulled.connect(_on_critical.bind(&"critical_pull", -1.0))


func _on_player_spawned(player: Player) -> void:
	_was = player.get_state()
	if player == _player:
		return
	_player = player
	player.state_changed.connect(_on_player_state)
	player.art_rung.connect(_play_at_feet)  # 行の名前は鐘技の ID
	player.get_anim().action_event.connect(_on_player_anim_event)
	Fx.add_trails(player)


func _on_hit_landed(hit: HitData, result: HitResult) -> void:
	if not is_instance_valid(result.target):
		return
	var attacker: ActorBase = hit.attacker if is_instance_valid(hit.attacker) else null
	var felt := attacker is Player or result.target is Player
	var at := hit.position
	var way := hit.direction
	match result.outcome:
		Defs.Outcome.PARRIED:
			if attacker != null:
				Fx.detach(attacker)
			_play(&"parried", _shield_point(hit, result.target), _bounce(way), felt)
		Defs.Outcome.BLOCKED:
			_play(&"blocked", _shield_point(hit, result.target), _bounce(way), felt)
		Defs.Outcome.GUARD_BROKEN:
			_play(&"guard_broken", _shield_point(hit, result.target), _bounce(way), felt)
		Defs.Outcome.KILLED when result.target is Player:
			# 揺れと振動は、この後すぐの player_died が 1 回だけ出す。
			_play(&"hurt_heavy", at, _spray(hit, attacker), false)
		Defs.Outcome.HIT when result.target is Player and hit.damage_type == Defs.DamageType.FIRE \
				and hit.poise_damage <= 0.0:
			_play(&"burn", at, Vector3.UP, felt)
		Defs.Outcome.HIT when result.target is Player:
			_play(&"hurt_heavy" if result.poise_broken else &"hurt_light", at, _spray(hit, attacker), felt)
		Defs.Outcome.KILLED:
			_play(&"kill", at, _spray(hit, attacker), felt)
		Defs.Outcome.HIT:
			if result.just_broken:
				Fx.detach(result.target)
				_play(&"poise_broken", at, _spray(hit, attacker), felt)
			else:
				_play(&"hit_light" if hit.weight == Defs.HitWeight.LIGHT else &"hit_heavy", at,
						_spray(hit, attacker), felt)


## 刺さった・抜けた。way は散る向き: 1 = 刃の進む向き、-1 = 引く向き。
func _on_critical(attacker: ActorBase, target: ActorBase, _critical: Defs.CriticalKind, kind: StringName,
		way: float) -> void:
	_play(kind, target.get_lock_point(), attacker.get_facing() * way + Vector3.UP * 0.5,
			attacker is Player or target is Player)


func _on_player_died(_position: Vector3) -> void:
	# 砂ぼこりは、体が床に倒れたとき（_on_player_anim_event）。
	_shake_and_rumble(DataDB.get_feel(&"death"))


## 着地と回避の踏み切り。
func _on_player_state(state: StringName) -> void:
	var from := _was
	_was = state
	if state == Player.LAND:
		_play_at_feet(&"land")
	elif state == Player.DODGE:
		_play_at_feet(&"dodge")
	elif from == Player.FALL and state != Player.DEATH and _player.is_on_floor():
		_play_at_feet(&"land_light")


func _on_player_anim_event(event_name: StringName, value: String) -> void:
	if event_name == &"foot":
		var tuning := DataDB.get_player()
		if _player.get_state() == Player.MOVE \
				and _player.get_move_speed() > lerpf(tuning.run_speed, tuning.sprint_speed, SPRINT_MARGIN):
			_play_at_feet(&"step")
	elif value == "fall_knee" or value == "fall_helm":
		_spawn_at_feet(DataDB.get_feel(&"death"))


func _play(kind: StringName, at: Vector3, way: Vector3, felt: bool) -> void:
	var feel := DataDB.get_feel(kind)
	for effect: StringName in feel.effects:
		# 波紋は大きさをそろえる。ほかは出来事の重さで変わる。
		var face := Vector3(way.x, 0.0, way.z) if effect == MARK else way  # 打痕は盾の面（立っている）に出す
		Fx.spawn_sized(effect, at, face, 1.0 if effect == RING else feel.size)
	if felt:
		_shake_and_rumble(feel)


func _play_at_feet(kind: StringName) -> void:
	var feel := DataDB.get_feel(kind)
	_spawn_at_feet(feel)
	_shake_and_rumble(feel)


## 床の材質が水なら、砂の代わりに飛沫。床が無ければ出さない。
func _spawn_at_feet(feel: FeelData) -> void:
	var from := _player.global_position + Vector3.UP * 0.5
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN, WORLD_MASK, [_player.get_rid()])
	var floor_hit := _player.get_world_3d().direct_space_state.intersect_ray(query)
	if floor_hit.is_empty():
		return
	var at: Vector3 = floor_hit["position"] + Vector3.UP * FOOT_LIFT
	var wet := str((floor_hit["collider"] as Object).get_meta(&"surface", "stone")) == "water"
	for effect: StringName in feel.effects:
		Fx.spawn_sized(&"splash" if wet and effect == &"dust" else effect, at, Vector3.UP, feel.size)


func _shake_and_rumble(feel: FeelData) -> void:
	var camera := Game.get_camera()
	if camera != null and feel.shake.x > 0.0:
		camera.shake(feel.shake.x, feel.shake.y)
	if feel.veil > 0.0:
		_veil.play(feel.veil)
	if feel.rumble_time > 0.0:
		InputDevice.vibrate(feel.rumble.x, feel.rumble.y, feel.rumble_time)


## 散る向き。刃の動いた向きに寄せ、少し上げる。刃が無ければ、攻撃の向き。
func _spray(hit: HitData, attacker: ActorBase) -> Vector3:
	var swing := WeaponTrail.get_swing(attacker) if attacker != null else Vector3.ZERO
	return hit.direction * (0.5 if swing != Vector3.ZERO else 1.0) + swing * 0.8 + Vector3.UP * 0.35


## 盾に弾かれて散る向き。上へ寄せて、カメラから主人公の肩ごしに見えるようにする。
func _bounce(way: Vector3) -> Vector3:
	return -way * 0.6 + Vector3.UP


## 盾で受けた点。盾の骨が無い体なら、当たった点。
func _shield_point(hit: HitData, target: ActorBase) -> Vector3:
	var anim := target.get_anim()
	var skeleton := anim.get_skeleton() if anim != null else null
	var bone := skeleton.find_bone(SHIELD_BONE) if skeleton != null else -1
	if bone < 0:
		return hit.position
	return skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin - hit.direction * SHIELD_FACE
