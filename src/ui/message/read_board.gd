class_name ReadBoard
extends Control
## 碑文と、調べたときの短い文を出す石の板（docs/design/ui.md 6.11 の read）。UiRoot.show_reading が開く。
## 画面の積み重ねには入れない。**操作を奪わず、出ている間も歩ける・戦える**ので、戦いの最中に出ても死なない。
## 閉じるとき: 調べる・決定・戻るを押す（UiRoot が close を呼ぶ）、読んだ物から離れる、別の使える物の前に来る、攻撃を受ける、遊び以外の流れが始まる。

const RECT := Rect2(480, 696, 960, 232)
const PAD := 48.0
const LINE := 54.0
const TEXT_MIDDLE := 98.0  ## 文の中央。板の上の端から
const HINT_BOTTOM := 58.0  ## 「閉じる」の上の端。板の下の端から
const HINT_GLYPH := 32.0
const LEAVE := 2.0  ## 読んだ物から、これだけ離れたら閉じる m（調べられるのは 1.3 m まで）
const STEP_AWAY := 0.8  ## 遠くから開いたときは、そこからさらにこれだけ m
const OPEN_SECONDS := 0.18
const CLOSE_SECONDS := 0.12
const RISE := 12.0

var _source: Node3D
var _far: float = 0.0  ## 閉じる距離
var _open: bool = false
var _shown: float = 0.0
var _stone := ColorRect.new()
var _label := GlyphLabel.new(UiStyle.SIZE_ITEM, LINE, true)
var _hint := GlyphIcon.new()
var _hint_text := Label.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	theme = UiStyle.get_theme()
	UiStyle.place(self, RECT, Vector2(0.5, 1.0))
	var material_now := ShaderMaterial.new()
	material_now.shader = load("res://src/ui/message/slab.gdshader") as Shader
	_stone.material = material_now
	_stone.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# 塩の詰まった彫り跡。下の縁だけが光を受ける
	_label.add_theme_color_override(&"font_shadow_color", Color(UiStyle.TEXT_WEAK, 0.35))
	_label.add_theme_constant_override(&"shadow_offset_x", 0)
	_label.add_theme_constant_override(&"shadow_offset_y", 3)
	_label.add_theme_constant_override(&"shadow_outline_size", 0)
	_label.autowrap_mode = TextServer.AUTOWRAP_OFF
	_hint.action = &"interact"
	_hint.glyph_height = HINT_GLYPH
	_hint.align = 0.0
	_hint_text.theme_type_variation = &"UiNote"
	_hint_text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_hint_text.text = DataDB.get_text(&"hint_close")
	for part: Control in [_stone, _label, _hint, _hint_text]:
		add_child(part)
	Events.hit_landed.connect(_on_hit_landed)
	Game.mode_changed.connect(_on_mode_changed)


## source は読んだ物。そこから離れると閉じる。出ている間に別の物を読んだら、文を替える。
func open(text: String, source: Node3D) -> void:
	_source = source
	_far = maxf(LEAVE, _get_distance() + STEP_AWAY)
	_open = true
	_label.set_glyph_text(text)
	_place()
	AudioManager.play_ui(&"ui_open")


func close() -> void:
	if _open:
		_open = false
		AudioManager.play_ui(&"ui_close")


func is_open() -> bool:
	return _open


func _process(delta: float) -> void:
	if _open and (not is_instance_valid(_source) or _get_distance() > _far or _is_at_other()):
		close()
	_shown = move_toward(_shown, 1.0 if _open else 0.0, delta / (OPEN_SECONDS if _open else CLOSE_SECONDS))
	modulate.a = _shown
	visible = _shown > 0.0 and Game.get_mode() == Game.Mode.PLAYING  # ポーズの間は隠すだけ
	if visible:
		_place()


## 別の使える物（戸や拾い物）の前に来たか。板を残すと、その案内が隠れ、ボタンを 2 回押すことになる。
func _is_at_other() -> bool:
	var player := Game.get_player()
	var target := player.get_nearest_interactable() if player != null else null
	return target != null and target != _source and _source is Interactable


## 主人公の足もとから、読んだ物まで。階の違いは 2 倍に数える。
func _get_distance() -> float:
	var player := Game.get_player()
	if player == null or not is_instance_valid(_source) or not _source.is_inside_tree():
		return INF
	var gap := player.global_position - _source.global_position
	return Vector2(gap.x, gap.z).length() + 2.0 * maxf(absf(gap.y) - 0.5, 0.0)


## 文の幅（機器と文字の大きさで変わる）に合わせて、中央のまま広げる。
func _place() -> void:
	var wide := maxf(RECT.size.x, _label.get_content_width() + PAD * 2.0)
	var rect := Rect2((RECT.size.x - wide) * 0.5, roundf(RISE * (1.0 - _shown)), wide, RECT.size.y)
	if _stone.size != rect.size:
		(_stone.material as ShaderMaterial).set_shader_parameter(&"size", rect.size)
	_stone.position = rect.position
	_stone.size = rect.size
	var tall := float(_label.get_content_height())
	_label.size = Vector2(wide, tall)
	_label.position = (rect.position + Vector2(0.0, TEXT_MIDDLE - tall * 0.5)).round()
	var words := UiStyle.get_text_width(_hint_text.text, UiStyle.SIZE_NOTE)
	var y := rect.end.y - HINT_BOTTOM
	_hint_text.position = Vector2(rect.end.x - PAD - words, y)
	_hint_text.size = Vector2(words, HINT_GLYPH)
	_hint.position = Vector2(_hint_text.position.x - 8.0 - _hint.get_glyph_width(), y)


func _on_hit_landed(_hit: HitData, result: HitResult) -> void:
	if result.outcome not in [Defs.Outcome.NONE, Defs.Outcome.EVADED] and is_instance_valid(result.target) and result.target is Player:
		close()


func _on_mode_changed(mode: Game.Mode) -> void:
	if mode not in [Game.Mode.PLAYING, Game.Mode.PAUSED]:
		_open = false
