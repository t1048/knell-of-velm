class_name GreatBell
extends Node3D
## 大鐘オルム（tools/blender/world/README.md 11 章）。原点は口の高さの真ん中で、床の ABOVE_FLOOR m 上に置く。使い方は同じフォルダの README.md。
## 楔が抜けて落ちる・揺れる・鳴る・舌が光る・元に戻る、だけを受け持つ。いつ動かすかと、鳴る音・当たる輪は、沈王と結末の側。
## 揺れは「振れ幅 × cos（位相）」。鳴るまでの秒を渡すと、その時ちょうど端に着くように位相の進みを変えるので、鳴る瞬間とずれない。

const GROUP := &"great_bell"
const PART := "res://assets/world/d_tower/great_bell.glb"
const PREFIX := "great_bell_"
const ABOVE_FLOOR := 9.0
const PALE := Color("#A9E4F0")  ## 鳴った鐘の色（art.md 1 章）

const PERIOD := 4.8  ## ひと揺れの秒。沈王の曲の 2 小節
const IDLE_SWING := 2.2  ## ふだんの振れ幅 度
const TOLL_SWING := 6.0  ## 鳴る時の振れ幅 度。梁に触れない上限は 9 度（README の計算）
const TONGUE_IDLE := 4.0  ## 舌の、鐘から見た角度 度。18 度で胴まで 0.15 m
const TONGUE_TOLL := 14.0
const FADE := 3.0  ## 大きな揺れが、ふだんの揺れへ戻る秒（約 1/3 になるまで）
const STILL := 0.03
const LEAST_WAY := 0.5  ## 次の端までこれより近ければ、その次の端で鳴らす（ラジアン）

const BEAT := 2.4  ## 舌の光が息をする秒
const GLOW_ENERGY := 1.5
const MARK_GLOW := 0.8
const LAMP_ENERGY := 1.2
const LAMP_RANGE := 10.0
const FLARE := 0.45  ## 鳴った時に足す明るさ。上げすぎると舌が白くつぶれる
const SETTLE := 0.8  ## 鳴った時の明るさが落ち着く秒

## 楔。並びは落ちる順で、始めは抜けかけている南西。値は assets/world/parts.json の great_bell の写し。部品を作り直したら直す。
const WEDGES: Array[String] = ["wedge_3", "wedge_0", "wedge_1", "wedge_2"]
const WEDGE_AT: Array[Vector3] = [
	Vector3(-2.2788, 0.2708, 2.2945), Vector3(1.8935, 0.266, 1.9415), Vector3(1.9323, 0.3514, -1.9903), Vector3(-1.874, 0.2279, -1.9079),
]
const LIE_AXIS: Array[Vector3] = [Vector3(1, 0, 1), Vector3(1, 0, -1), Vector3(-1, 0, -1), Vector3(-1, 0, 1)]
const LIE_DEGREES: Array[float] = [13.0, 3.0, -5.0, 6.0]
const LIE_YAW: Array[float] = [-20.0, 25.0, -35.0, 30.0]  ## 床で横へ向く度
const REST_Y := -8.8
const REST_OUT := 3.6  ## 寝る所の、中心からの距離 m
const GRAVITY := 9.8
const BOUNCES: Array[Vector2] = [Vector2(0.44, 0.24), Vector2(0.24, 0.07)]  ## 跳ねる秒と高さ m
const TUMBLE := 16.0  ## 落ちながら傾く度
const LANDED := &"slam_ground"

const SALT_COUNT := 640
const SALT_ROOM := 13.5  ## 塩が降る広さ。中心から m
const SALT_HIGH := Vector2(6.0, 15.0)  ## 塩が落ち始める、床からの高さ m
const ROPE_UP := 6.8  ## 下りる前の綱は、この高さだけ上（胴の中）にある m
const ROPE_WAIT := 4.5  ## 倒してから綱が下りるまで 秒（story.md 9.2）
const ROPE_TIME := 1.8

@export var kit: Material  ## 区域の材質
@export var defeat_flag: StringName = &"d.boss.oldren"  ## 立っていれば、鳴り終えた後の姿（楔が落ち、止まり、綱が下りている）で始まる

var _look: Node3D
var _bell: MeshInstance3D
var _clapper: MeshInstance3D
var _rope: MeshInstance3D
var _rope_at: Vector3
var _wedges: Array[MeshInstance3D] = []
var _fallen: Array[float] = []  ## 楔ごとの、抜けてからの秒。負なら刺さっている、INF なら寝ている
var _glow_look: ShaderMaterial
var _mark_look: ShaderMaterial
var _lamp: OmniLight3D
var _salt: SaltChips

var _phase: float = PI * 0.5
var _swing: float = 0.0
var _tongue: float = 0.0
var _idle: float = 0.0  ## 落ち着く先の振れ幅の割合。0 なら止まる
var _due: float = -1.0  ## 次に鳴るまでの秒。負なら予定なし
var _due_phase: float = 0.0
var _due_swing: float = 0.0
var _lit: float = 0.0
var _lit_goal: float = 0.0
var _lit_time: float = 1.0
var _flare: float = 0.0
var _breath: float = 0.0
var _rope_time: float = -1.0  ## 倒してからの秒。負なら下りない


func _init() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


func _ready() -> void:
	add_to_group(GROUP)
	_look = WorldPart.place(self, load(PART) as PackedScene, [], kit)
	_bell = get_mesh("bell")
	_clapper = get_mesh("clapper")
	_rope = get_mesh("rope")
	_rope_at = _rope.position
	for wedge: String in WEDGES:
		_wedges.append(get_mesh(wedge))
	_fallen.resize(WEDGES.size())
	# 光る面は、強さ 0 で始めから描いておく。光った瞬間に、描き方の用意で止まらないように。
	_glow_look = WorldPart.own_material(get_mesh("clapper_glow"))
	_mark_look = WorldPart.own_material(get_mesh("bell_marks"))
	_lamp = OmniLight3D.new()
	_lamp.position.y = 0.2
	_lamp.light_color = PALE
	_lamp.omni_range = LAMP_RANGE
	add_child(_lamp)
	if GameState.has_flag(defeat_flag):
		put_quiet()
	else:
		reset()


## 部品の中のメッシュ。名前は parts.json の great_bell から、頭の great_bell_ を取った物。
func get_mesh(mesh_name: String) -> MeshInstance3D:
	return WorldPart.find(_look, PREFIX + mesh_name)


## 真下の床。衝撃波の輪はここから出る。
func get_floor_point() -> Vector3:
	return global_position + Vector3.DOWN * ABOVE_FLOOR


## 今の鐘の角度 度（確認用）。
func get_angle() -> float:
	return _swing * cos(_phase)


func get_light() -> float:
	return _lit


func is_still() -> bool:
	return _swing == 0.0


## 綱が下り切って、手が届く。結末を選べるのはここから。
func is_rope_down() -> bool:
	return _rope.visible and _rope_time < 0.0


func count_fallen() -> int:
	return _fallen.filter(func(time: float) -> bool: return time >= 0.0).size()


# --- 姿を決める ---

## 始めの姿: 楔が 4 本刺さり、止まっていて、暗い。綱は無い。
func reset() -> void:
	_fallen.fill(-1.0)
	_stop_swing()
	_put_light(0.0)
	show_rope(false)
	_refresh()


## 鳴り終えた後の姿: 楔は床に寝て、止まっていて、暗い。綱が下りている。
func put_quiet() -> void:
	_fallen.fill(INF)
	_stop_swing()
	_put_light(0.0)
	show_rope(true)
	_refresh()


## 変わり目を飛ばした時など。楔は床に寝て、揺れて、光っている。
func put_awake() -> void:
	_fallen.fill(INF)
	_idle = 1.0
	_swing = maxf(_swing, IDLE_SWING)
	_tongue = maxf(_tongue, TONGUE_IDLE)
	_put_light(1.0)
	_refresh()


## 結末で使う綱。床から 0.93 m まで下りている。上下は get_mesh("rope") の position.y で動かす。
func show_rope(shown: bool) -> void:
	_rope_time = -1.0
	_rope.position = _rope_at
	_rope.visible = shown


# --- 動かす ---

## number 番目（1〜4）の楔が抜けて落ちる。人には当たらない。
func drop_wedge(number: int) -> void:
	var index := number - 1
	if index < 0 or index >= _fallen.size():
		push_error("GreatBell: 楔は 1〜%d: %d" % [_fallen.size(), number])
	elif _fallen[index] < 0.0:
		_fallen[index] = 0.0
		set_process(true)


## 揺れ始め、seconds 秒で舌が光る。止めるまで、ゆっくり揺れ続ける。
func awaken(seconds: float) -> void:
	_idle = 1.0
	_light_to(1.0, seconds)


## あと seconds 秒で鳴る。大きく振れて、その時ちょうど端に着く。鳴る側の時計が止まるなら、毎刻み呼び直す。
func expect_toll(seconds: float, swing: float = TOLL_SWING) -> void:
	if _due < 0.0:
		var rate := TAU / PERIOD
		var turn := roundf((_phase + rate * seconds) / PI)
		if turn * PI - _phase < LEAST_WAY:
			turn += 1.0
		_due_phase = turn * PI
		_due_swing = minf(swing, TOLL_SWING)
	_due = maxf(seconds, 0.0)
	set_process(true)


## 鳴らすのをやめた。今の揺れから、ふだんの揺れへ戻る。
func forget_toll() -> void:
	_due = -1.0


## 鳴った。音は呼ぶ側が鳴らす（sounds.json の oldren_toll など）。
func toll() -> void:
	_due = -1.0
	_flare = 1.0
	Fx.spawn_sized(&"salt_fall", global_position + Vector3.DOWN * 0.3, Vector3.DOWN, 3.0)
	set_process(true)


## 天井と鐘から、塩が一面に落ちる。人には当たらない。
func shed_salt() -> void:
	_clear_salt()
	_salt = SaltChips.new()
	for count: int in SALT_COUNT:
		var way := Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU)
		var at := way * sqrt(randf()) * SALT_ROOM + Vector3.UP * randf_range(SALT_HIGH.x, SALT_HIGH.y)
		_salt.add(at, way, randf() * randf() * 1.6, randf_range(3.0, 5.5), randf_range(0.04, 0.14))
	add_child(_salt)
	_salt.position = Vector3.DOWN * ABOVE_FLOOR
	_salt.play(Vector2(-1.0, 0.0), 0.0, 0.35)
	for quarter: int in 4:
		var side := Vector3.FORWARD.rotated(Vector3.UP, quarter * TAU / 4.0 + 0.6) * 5.5
		Fx.spawn_sized(&"salt_fall", get_floor_point() + side + Vector3.UP * 7.0, Vector3.DOWN, 4.0)


## 倒された。揺れと光が静まり、しばらくして綱が下りる。抜けていない楔があれば、床に寝かせる。
func settle() -> void:
	for index: int in _fallen.size():
		if _fallen[index] < 0.0:
			_fallen[index] = INF
	_due = -1.0
	_idle = 0.0
	_light_to(0.0, 3.0)
	_rope_time = 0.0
	_refresh()


# --- 中身 ---

func _process(delta: float) -> void:
	_advance_swing(delta)
	_lit = move_toward(_lit, _lit_goal, delta / _lit_time)
	_flare *= exp(-delta / SETTLE)
	_breath = fposmod(_breath + delta / BEAT, 1.0)
	for index: int in _fallen.size():
		if _fallen[index] >= 0.0 and _fallen[index] != INF:
			_advance_wedge(index, delta)
	if _rope_time >= 0.0:
		_lower_rope(delta)
	_show()
	if _is_done():
		set_process(false)


func _is_done() -> bool:
	return _swing == 0.0 and _idle == 0.0 and _due < 0.0 and _rope_time < 0.0 and _lit == 0.0 and _lit_goal == 0.0 \
			and not _fallen.any(func(time: float) -> bool: return time >= 0.0 and time != INF)


func _advance_swing(delta: float) -> void:
	if _due >= 0.0:
		var share := minf(delta / maxf(_due, 0.0001), 1.0)
		_phase += (_due_phase - _phase) * share
		_swing += (_due_swing - _swing) * share
		_tongue += (TONGUE_TOLL - _tongue) * share
		_due = maxf(_due - delta, 0.0)
		return
	var ease_out := 1.0 - exp(-delta / FADE)
	_phase += TAU / PERIOD * delta
	_swing += (IDLE_SWING * _idle - _swing) * ease_out
	_tongue += (TONGUE_IDLE * _idle - _tongue) * ease_out
	if _idle == 0.0 and _swing < STILL:
		_stop_swing()


func _stop_swing() -> void:
	_phase = PI * 0.5
	_swing = 0.0
	_tongue = 0.0
	_idle = 0.0
	_due = -1.0


func _light_to(goal: float, seconds: float) -> void:
	_lit_goal = goal
	_lit_time = maxf(seconds, 0.01)
	set_process(true)


func _put_light(level: float) -> void:
	_lit = level
	_lit_goal = level
	_flare = 0.0


## 今の値を、すぐ見た目へ移す。
func _refresh() -> void:
	if _fallen.has(-1.0):
		_clear_salt()
	for index: int in _wedges.size():
		_place_wedge(index)
	_show()
	set_process(true)


func _show() -> void:
	_bell.rotation_degrees.x = _swing * cos(_phase)
	_clapper.rotation_degrees.x = _tongue * cos(_phase)
	var level := _lit * (0.70 + 0.12 * cos(_breath * TAU) + FLARE * _flare)
	_glow_look.set_shader_parameter(&"energy", GLOW_ENERGY * level)
	_mark_look.set_shader_parameter(&"glow", MARK_GLOW * level)
	_lamp.light_energy = LAMP_ENERGY * level
	_lamp.visible = level > 0.0


# --- 楔 ---

func _advance_wedge(index: int, delta: float) -> void:
	var before := _fallen[index]
	var fall := _get_fall_time(index)
	_fallen[index] += delta
	if before < fall and _fallen[index] >= fall:
		_strike_floor(index)
	if _fallen[index] >= fall + BOUNCES[0].x + BOUNCES[1].x:
		_fallen[index] = INF
	_place_wedge(index)


func _get_fall_time(index: int) -> float:
	return sqrt(2.0 * (WEDGE_AT[index].y - REST_Y) / GRAVITY)


func _place_wedge(index: int) -> void:
	var time := _fallen[index]
	var wedge := _wedges[index]
	var from := WEDGE_AT[index]
	if time < 0.0:
		wedge.transform = Transform3D(Basis.IDENTITY, from)
		return
	var fall := _get_fall_time(index)
	var out := Vector3(from.x, 0.0, from.z).normalized() * REST_OUT
	var flat := Vector3(from.x, 0.0, from.z)
	var done := clampf(time / fall, 0.0, 1.0)
	var tip := 0.0
	var high := REST_Y
	if time < fall:
		# 裾の割れ目は下が開いている。抜け切るまではまっすぐ落ち、そこから外へ流れる。
		flat = flat.lerp(out, smoothstep(0.35, 1.0, done))
		high = from.y - 0.5 * GRAVITY * time * time
		tip = TUMBLE * smoothstep(0.35, 1.0, done)
	else:
		flat = out
		var since := time - fall
		for bounce: Vector2 in BOUNCES:
			if since < bounce.x:
				var share := since / bounce.x
				high += 4.0 * bounce.y * share * (1.0 - share)
				tip = TUMBLE * bounce.y / BOUNCES[0].y * (1.0 - share) * (1.0 - share)
				break
			since -= bounce.x
	var axis := LIE_AXIS[index].normalized()
	var turn := Basis(axis, deg_to_rad(LIE_DEGREES[index] * done + tip))
	wedge.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(LIE_YAW[index]) * done) * turn, flat + Vector3.UP * high)


func _strike_floor(index: int) -> void:
	var at := to_global(Vector3(WEDGE_AT[index].x, 0.0, WEDGE_AT[index].z).normalized() * REST_OUT + Vector3.DOWN * (ABOVE_FLOOR - 0.06))
	var feel := DataDB.get_feel(&"bell_wedge")
	for effect: StringName in feel.effects:
		Fx.spawn_sized(effect, at, Vector3.UP, feel.size)
	AudioManager.play_sfx_at(LANDED, at)
	if Game.get_camera() != null:
		WorldPart.shake(&"bell_wedge")


func _clear_salt() -> void:
	if is_instance_valid(_salt):
		_salt.queue_free()
	_salt = null


func _lower_rope(delta: float) -> void:
	_rope_time += delta
	var done := clampf((_rope_time - ROPE_WAIT) / ROPE_TIME, 0.0, 1.0)
	_rope.visible = done > 0.0
	_rope.position = _rope_at + Vector3.UP * ROPE_UP * (1.0 - done) * (1.0 - done)
	if done >= 1.0:
		_rope_time = -1.0
