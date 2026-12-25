class_name EnemyLook
extends Node
## 敵の見た目: 色と部品の選び方、足の運び、個体ごとの速さの癖。EnemyBase の子。再生そのものは AnimDriver。
## 色は、モデルの中の隠しメッシュ Colors の面の並び（characters.md 7.1）。

const SWATCH := "Colors"
const RATE_MIN := 0.5  ## 足が止まって見えないようにする、再生の速さの下限
const RATE_MAX := 1.35
const MOVING := 0.15  ## これより速ければ歩いている m/s
const TURNING := 35.0  ## 立ったまま、これより速く向きを変えていれば足踏みする 度/秒
const TURN_RATE := 0.6  ## 足踏みの速さ
const RUN_MARGIN := 0.25  ## 歩きと走りの切り替えの幅 m/s
const SIDE_ANGLE := 50.0  ## 進む向きと体の向きの差がこれ以上なら横歩き 度
const BACK_ANGLE := 130.0
## 離れた敵の描き方。カメラからの距離 m の [x より近いと戻す, y より遠いと変える]。間を空けて、境目で切り替わり続けない。
const SHADOW_RANGE := Vector2(16.0, 18.0)  ## 影を落とす範囲
const DETAIL_RANGE := Vector2(9.0, 10.5)  ## 細かい形で描く範囲
const COARSE_SHADOW := preload("res://src/fx/coarse_shadow.gd")
const FAR_DETAIL := 0.35  ## 離れたとき、粗い形へ早く替える割合（lod_bias）

## 着せ方の候補。1 つが 1 通りで、付ける部品のメッシュ名を「,」で並べる。どの候補にも無いメッシュは体とみなし、いつも見せる。
## 色も組で決めるときは、色の番号を前に付ける（"0:Salt"）。付けなければ、色は抽選。
@export var outfits: PackedStringArray = []
@export var mixed: bool = true  ## 着せ方を抽選するか。false なら、置く側が選ばない限り、いつも始めの候補

var _enemy: EnemyBase
var _anim: AnimDriver
var _clips: Dictionary = {}
var _pace: float = 1.0
var _phase: float = 0.0
var _running: bool = false
var _meshes: Array[MeshInstance3D] = []  ## 影を落とす体と部品。初めて距離を聞いたときに集める
var _shades: Array[MeshInstance3D] = []  ## その影だけを落とす、粗い写し
var _casts: bool = true
var _fine: bool = true


func setup(enemy: EnemyBase) -> void:
	_enemy = enemy
	_anim = enemy.get_anim()
	_anim.setup(enemy.actor_id)
	_clips = DataDB.get_clips(enemy.actor_id)
	var random := RandomNumberGenerator.new()
	random.seed = enemy.look_seed
	var spread := DataDB.get_enemy_tuning().pace_spread
	_pace = random.randf_range(1.0 - spread, 1.0 + spread)
	_phase = random.randf()
	_dress(random)


## 最初の状態へ戻した後。群れの動きの始まりをずらす。
func reset() -> void:
	_running = false
	if _enemy.get_current_state().uses_gait():
		_anim.play_loop(&"idle", _pace, 0.0)
	_anim.set_loop_phase(_phase)


## 個体ごとの速さの倍率。移動の速さと、立っている動きの速さに掛ける。
func get_pace() -> float:
	return _pace


func get_length(clip: StringName) -> float:
	return _clips.get(clip, {}).get("length", 0.0)


func has_clip(clip: StringName) -> bool:
	return _clips.has(clip)


## 体の速さと向きから、立ち・歩き・走り・横歩き・後ろ歩きを選ぶ。
func show_gait() -> void:
	var data := _enemy.get_enemy_data()
	var velocity := Vector3(_enemy.velocity.x, 0.0, _enemy.velocity.z)
	var speed := velocity.length()
	if speed < MOVING:
		_running = false
		if absf(_enemy.get_motor().get_turn_rate()) > TURNING:
			_anim.play_loop(&"walk_f", TURN_RATE, 0.25)
		else:
			_anim.play_loop(&"idle", _pace, 0.3)
		return
	var middle := (data.walk_speed + data.run_speed) * 0.5
	_running = speed > middle - RUN_MARGIN if _running else speed > middle + RUN_MARGIN
	var clip := &"run_f" if _running else &"walk_f"
	var side := rad_to_deg(_enemy.get_facing().signed_angle_to(velocity, Vector3.UP))
	if absf(side) >= BACK_ANGLE and has_clip(&"walk_b"):
		clip = &"walk_b"
	elif absf(side) >= SIDE_ANGLE and absf(side) < BACK_ANGLE and has_clip(&"strafe_l"):
		clip = &"strafe_l" if side > 0.0 else &"strafe_r"
	var natural: float = _clips.get(clip, {}).get("speed", 0.0)
	_anim.play_loop(clip, clampf(speed / natural, RATE_MIN, RATE_MAX) if natural > 0.0 else 1.0, 0.2)


## カメラからの距離で、影と形の細かさを切り替える。EnemyDirector が順番に呼ぶ。ボスには使わない。
func set_distance(distance: float) -> void:
	var casts := distance < (SHADOW_RANGE.y if _casts else SHADOW_RANGE.x)
	var fine := distance < (DETAIL_RANGE.y if _fine else DETAIL_RANGE.x)
	if _meshes.is_empty():  # 灯や目地の部品が、材質と層を決め終えている
		for node: Node in _anim.find_children("*", "MeshInstance3D", true, false):
			if (node as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
				_meshes.append(node as MeshInstance3D)
		_shades = COARSE_SHADOW.split(_anim)
	if casts == _casts and fine == _fine:
		return
	_casts = casts
	_fine = fine
	for mesh: MeshInstance3D in _meshes:
		if is_instance_valid(mesh):
			if mesh.skin == null:
				mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts \
						else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mesh.lod_bias = 1.0 if fine else FAR_DETAIL
	for shade: MeshInstance3D in _shades:
		if is_instance_valid(shade):
			COARSE_SHADOW.set_cast(shade, casts)


## 使わない部品は、隠すより消すほうが軽い。
func _dress(random: RandomNumberGenerator) -> void:
	if outfits.is_empty():
		return
	var optional: Dictionary[String, bool] = {}
	for outfit: String in outfits:
		for part: String in _parts_of(outfit):
			optional[part] = true
	var pick := random.randi() % outfits.size() if mixed else 0
	if _enemy.outfit >= 0:
		pick = mini(_enemy.outfit, outfits.size() - 1)
	var wear := _parts_of(outfits[pick])
	var swatch := _anim.find_child(SWATCH, true, false) as MeshInstance3D
	var material: Material = null
	if swatch != null:
		var color := random.randi()
		if outfits[pick].contains(":"):
			color = outfits[pick].get_slice(":", 0).to_int()
		material = swatch.mesh.surface_get_material(color % swatch.mesh.get_surface_count())
	for node: Node in _anim.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh == swatch or optional.has(String(mesh.name)) and not wear.has(String(mesh.name)):
			mesh.get_parent().remove_child(mesh)  # 灯や目地の部品が、この後すぐメッシュを集める。消える物を渡さない
			mesh.queue_free()
		elif material != null:
			mesh.set_surface_override_material(0, material)


func _parts_of(outfit: String) -> PackedStringArray:
	return outfit.get_slice(":", outfit.get_slice_count(":") - 1).split(",", false)
