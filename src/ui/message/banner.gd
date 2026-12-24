class_name Banner
extends Control
## 中央の上の大きな知らせ: 区域名・灯鐘と三つの鐘・ボスの撃破（docs/design/ui.md 5.1・5.2）。1 つずつ、来た順に出す。
## 時間は Notices が advance で進める。区域名だけは、戦っている間は待つ。

const RECT := Rect2(360, 236, 1200, 120)
const APPEAR := 0.6
const STAY := 2.2
const FADE := 0.8
const REGION := &"region"
const BOSS := &"boss_down"
const BELL := &"bell"
const BELL_HEIGHT := 40.0

var _queue: Array[PackedStringArray] = []  ## [種類, 文]
var _kind: StringName
var _text: String
var _age: float = -1.0  ## 負なら、何も出していない


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## 区域名は、いちばん新しい 1 つだけを残す。
func add(kind: StringName, text: String) -> void:
	if kind == REGION:
		_queue = _queue.filter(func(one: PackedStringArray) -> bool: return one[0] != String(REGION))
	_queue.append(PackedStringArray([kind, text]))


func clear() -> void:
	_queue.clear()
	_age = -1.0
	queue_redraw()


func advance(fighting: bool, delta: float) -> void:
	if _age < 0.0:
		for one: PackedStringArray in _queue:
			if not fighting or one[0] != String(REGION):
				_queue.erase(one)
				_begin(StringName(one[0]), one[1])
				break
		return
	_age += delta
	if _age >= APPEAR + STAY + FADE:
		_age = -1.0
	queue_redraw()


func _begin(kind: StringName, text: String) -> void:
	_kind = kind
	_text = text
	_age = 0.0
	if kind != BELL:  # 灯鐘と三つの鐘は、その鐘の音だけを聞かせる（鐘 C とは半音でぶつかる）
		AudioManager.play_ui(&"ui_banner")


## 種類は、文の上の印でも見分けられる: 区域名は印なし、鐘は鐘、撃破は塩で消された線。
func _draw() -> void:
	if _age < 0.0:
		return
	var shown := smoothstep(0.0, 1.0, clampf(_age / APPEAR, 0.0, 1.0))
	modulate.a = 1.0 - smoothstep(0.0, 1.0, clampf((_age - APPEAR - STAY) / FADE, 0.0, 1.0))
	var middle := RECT.size * 0.5
	UiStyle.draw_band(self, Rect2(0.0, -24.0, RECT.size.x, RECT.size.y + 48.0), 0.46 * shown, 420.0, 64.0)
	var half := UiShapes.draw_banner(self, _text, middle, shown)
	if _kind == BELL:
		var swing := 16.0 * sin(_age * TAU * 0.8) * exp(-_age * 0.9)
		UiShapes.draw_bell(self, Vector2(middle.x, -BELL_HEIGHT - 2.0), BELL_HEIGHT, Color(UiStyle.ROPE, shown),
				Color(UiStyle.PANEL, 0.6 * shown), swing)
	elif _kind == BOSS:
		UiShapes.draw_salt_line(self, Vector2(middle.x - half * shown, RECT.size.y - 10.0), half * 2.0 * shown)
