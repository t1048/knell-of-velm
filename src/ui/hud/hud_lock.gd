class_name HudLock
extends Control
## ロックオンの印（docs/design/ui.md 5.2）。外の輪の残りが相手の体力、内の輪が相手の体幹。
## 相手が崩れると、輪が 4 つに割れて開く。右の軽攻撃の絵は、今押せば致命か背後攻撃が出るときだけ出る。

const RADIUS := 24.0  ## 直径 52 px の輪の、線の中央
const WIDTH := 4.0
const POISE_RADIUS := 17.0
const POISE_WIDTH := 3.0
const MOVE_TIME := 0.12
const MOVE_SCALE := 1.8  ## 移り始めの大きさ
const LOST_TIME := 0.3
const OPEN_TIME := 0.15
const OPEN_GAP := 9.0
const FADE := 0.1
const ICON_HEIGHT := 40.0

var _target: ActorBase
var _at: Vector2  ## 今の印の位置
var _from: Vector2  ## 移る前の位置
var _move: float = 0.0
var _ratio: float = 1.0  ## 体力
var _lost: float = 1.0
var _lost_wait: float = 0.0
var _poise: float = 1.0
var _open: float = 0.0
var _prompt: float = 0.0  ## 軽攻撃の絵の濃さ
var _icon := GlyphIcon.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	modulate.a = 0.0
	_icon.action = &"attack_light"
	_icon.glyph_height = ICON_HEIGHT
	_icon.align = 0.0
	add_child(_icon)


func advance(hidden_now: bool, delta: float) -> void:
	var camera := Game.get_camera()
	var lock := camera.get_lock_on() if camera != null else null
	var target := lock.get_target() if lock != null else null
	var at := lock.get_screen_position() if target != null else Vector2.INF
	var shown := target != null and at.is_finite() and not hidden_now
	if target != null and target != _target:
		_begin(target, at)
	elif target == null:
		_target = null
	if shown:
		_move = maxf(_move - delta, 0.0)
		_at = at.lerp(_from, _move / MOVE_TIME) if _move > 0.0 else at
		_read(delta)
	modulate.a = move_toward(modulate.a, 1.0 if shown else 0.0, delta / FADE)
	visible = modulate.a > 0.0
	_icon.visible = _prompt > 0.0
	_icon.modulate.a = _prompt
	_icon.position = _at + Vector2(RADIUS + OPEN_GAP + 14.0, -ICON_HEIGHT * 0.5)
	queue_redraw()


## 相手が画面の外にいるとき（at が INF）は移る動きを付けない。画面に入った所で、印がそのまま現れる。
func _begin(target: ActorBase, at: Vector2) -> void:
	_from = _at if modulate.a > 0.0 else at
	_move = MOVE_TIME if at.is_finite() else 0.0
	_target = target
	_ratio = _get_ratio(target.get_node_or_null(^"Health") as Health)
	_lost = _ratio
	_open = 0.0
	_prompt = 0.0


func _read(delta: float) -> void:
	var ratio := _get_ratio(_target.get_node_or_null(^"Health") as Health)
	if ratio < _ratio:
		_lost_wait = LOST_TIME
	_ratio = ratio
	_lost_wait = maxf(_lost_wait - delta, 0.0)
	if _lost_wait <= 0.0:
		_lost = _ratio
	var poise := _target.get_node_or_null(^"Poise") as Poise
	_poise = 1.0
	if poise != null and poise.get_maximum() > 0.0:
		_poise = poise.get_current() / poise.get_maximum()
	var broken := _poise <= 0.0
	if _target is EnemyBase:
		broken = (_target as EnemyBase).shows_break_ring()
	_open = move_toward(_open, 1.0 if broken else 0.0, delta / OPEN_TIME)
	var player := Game.get_player()
	var ready := player != null and player.can_critical(_target)
	_prompt = move_toward(_prompt, 1.0 if ready else 0.0, delta / FADE)


func _get_ratio(health: Health) -> float:
	return health.get_current() / health.get_maximum() if health != null and health.get_maximum() > 0.0 else 1.0


func _draw() -> void:
	if not visible:
		return
	var grow := lerpf(1.0, MOVE_SCALE, _move / MOVE_TIME)
	_draw_ring(RADIUS * grow, 0.0, 1.0, Color(UiStyle.PANEL, 0.55), WIDTH + 4.0)
	_draw_ring(RADIUS * grow, _ratio, _lost, UiStyle.LOST, WIDTH)
	_draw_ring(RADIUS * grow, 0.0, _ratio, UiStyle.HEALTH, WIDTH)
	if _poise < 1.0 and _open <= 0.0:
		_draw_ring(POISE_RADIUS * grow, 0.0, 1.0, Color(UiStyle.PANEL, 0.55), POISE_WIDTH + 3.0)
		_draw_ring(POISE_RADIUS * grow, 0.0, _poise, UiStyle.ROPE, POISE_WIDTH)


## 上から時計回りに、from から to まで（0〜1）。開いている間は、4 分の 1 ずつ外へずらす。
func _draw_ring(radius: float, from: float, to: float, color: Color, width: float) -> void:
	for quarter: int in 4:
		var start := maxf(from, quarter * 0.25)
		var end := minf(to, (quarter + 1) * 0.25)
		if end - start < 0.002:
			continue
		var away := Vector2.from_angle((quarter * 0.25 + 0.125) * TAU - PI * 0.5) * OPEN_GAP * _open
		draw_arc(_at + away, radius, start * TAU - PI * 0.5, end * TAU - PI * 0.5, 20, color, width, true)
