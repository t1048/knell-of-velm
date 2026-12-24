class_name GarumMoves
extends BossBase
## 渡し守ガルム（combat.md 14 章）。固有なのは、掬い波（水の弧 WaterArc）と、浅瀬の水しぶき（子の GarumWater）だけ。
## 技の時刻は data/moves/garum.json、選び方・段階・演出は data/bosses.json。

const WAVE_AHEAD := 1.6  ## 波が立つ所。体の中心から前へ m
const WAVE_SOUND := &"wave_fly"
const VOICE := &"garum_voice"
const PLOW_SPEED := 3.0  ## これより速く進む間は、体が水を割る m/s

const MIST := Vector2(0.5, 12.5)  ## 登場の始まりの霧。薄い所と、いちばん濃い所までの距離 m
const MIST_CLEAR := 1.6  ## 晴れるまで 秒

var _air: Environment  ## 霧を濃くしている間だけ
var _air_was: Vector2
var _air_tween: Tween

@onready var _water := $Water as GarumWater


func _ready() -> void:
	super()
	get_combat().fired.connect(_on_fired)


func set_bounds(center: Vector3, radius: float) -> void:
	super(center, radius)
	_water.setup(self, center)


func _physics_process(delta: float) -> void:
	super(delta)
	if is_alive() and not is_frozen():
		_water.follow(delta, get_state() == ATTACK and Vector2(velocity.x, velocity.z).length() > PLOW_SPEED)


func start_fight(player: Player) -> void:
	super(player)
	_clear_mist()


func reset_to_spawn() -> void:
	super()
	_clear_mist()


func _exit_tree() -> void:
	super()
	_clear_mist()


## 登場の合図 mist: 霧を濃くして、櫂を 1 本の線に見せる。値は、晴れ始めるまでの秒。
func play_cue(cue_name: StringName, value: String) -> void:
	if cue_name != &"mist":
		super(cue_name, value)
		return
	_clear_mist()
	_air = get_world_3d().environment
	if _air == null:
		return
	_air_was = Vector2(_air.fog_depth_begin, _air.fog_depth_end)
	_set_mist(1.0)
	_air_tween = create_tween()
	_air_tween.tween_method(_set_mist, 1.0, 0.0, MIST_CLEAR).set_delay(value.to_float()).set_trans(Tween.TRANS_SINE)
	_air_tween.tween_callback(_clear_mist)


func _set_mist(share: float) -> void:
	_air.fog_depth_begin = lerpf(_air_was.x, MIST.x, share)
	_air.fog_depth_end = lerpf(_air_was.y, MIST.y, share)


## 区域の霧へ必ず戻す（飛ばした・やり直した・区域を離れた）。
func _clear_mist() -> void:
	if _air == null:
		return
	if _air_tween != null:
		_air_tween.kill()
	_set_mist(0.0)
	_air = null


## 倒した後、体が水に崩れる（BossArena）。
func begin_vanish(seconds: float) -> void:
	_water.dissolve(global_position, seconds)


## 掬い波。判定の形は無く、振り上げた瞬間に水の弧を放つ。
func _on_fired(move: MoveData, _index: int, hit: HitData) -> void:
	var special := get_boss_data().special
	var arc := WaterArc.new()
	arc.add_to_group(SHOT_GROUP)
	get_parent().add_child(arc)
	var from := global_position + get_facing() * WAVE_AHEAD
	from.y = _water.get_surface()
	arc.start(hit, from, get_facing(), move.range.y - WAVE_AHEAD, special[&"wave_speed"], special[&"wave_width"])
	AudioManager.play_sfx_at(WAVE_SOUND, from)


func _on_action_event(event_name: StringName, value: String) -> void:
	super(event_name, value)
	match event_name:
		&"strike":
			_water.strike(value == "blade", get_state() == ACT)
		&"foot":
			_water.step(value)
		&"brace":
			_water.brace()
		&"sit":
			_water.sit()
		&"grip" when get_phase() > 1:
			# 体力が半分を切った合図: 舟賃をあきらめて櫂を握り直し、吠える。
			AudioManager.play_sfx_at(VOICE, get_lock_point())
			_water.brace()
