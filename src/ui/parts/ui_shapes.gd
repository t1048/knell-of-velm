class_name UiShapes
extends RefCounted
## 画面の形: 鐘・塩の線・光の帯・板（docs/design/ui.md 1 章）。どれも _draw の中から呼ぶ。

const BELL_SIZE := Vector2(72, 86)  ## HudBell.BELL の元の大きさ
const SALT_STEP := 9.0
const BANNER_LINE := 260.0  ## 大きな知らせの、文の両側へ伸びる線
const BANNER_GAP := 40.0


## 鐘。at は吊り元（上の中央）、height は舌を含まない高さ。swing は度。fill の濃さが 0 なら線だけ。
static func draw_bell(on: CanvasItem, at: Vector2, height: float, line: Color, fill: Color = Color(0, 0, 0, 0),
		swing: float = 0.0, cracked: bool = false) -> void:
	var share := height / BELL_SIZE.y
	var thick := maxf(2.0, 4.5 * share)
	var place := Transform2D(deg_to_rad(swing), at) * Transform2D(0.0, Vector2(share, share), 0.0, Vector2.ZERO) \
			* Transform2D(0.0, Vector2(-36.0, 0.0))
	var body: PackedVector2Array = place * HudBell.BELL
	on.draw_circle(place * Vector2(36, 80), 6.0 * share, line)
	if fill.a > 0.0:
		on.draw_colored_polygon(body, fill)
	body.append(body[0])
	on.draw_polyline(body, line, thick, true)
	on.draw_line(place * Vector2(36, -6), place * Vector2(36, 8), line, thick, true)
	if cracked:
		var crack: PackedVector2Array = place * HudBell.CRACK
		on.draw_polyline(crack, UiStyle.PANEL, thick * 2.4)
		on.draw_polyline(crack, line, thick * 0.8, true)


## 選んだ物の後ろの光の帯。左が濃く、右へ消える。both なら中央が濃い。
static func draw_glow(on: CanvasItem, rect: Rect2, alpha: float, both: bool = false) -> void:
	if alpha <= 0.0:
		return
	var strong := Color(UiStyle.ROPE, alpha)
	var clear := Color(UiStyle.ROPE, 0.0)
	var stops: Array[float] = [0.0, 0.5, 1.0]
	var colors: Array[Color] = [clear, strong, clear]
	if not both:
		stops = [0.0, 0.06, 1.0]
	for i: int in 2:
		var from := rect.position.x + rect.size.x * stops[i]
		var to := rect.position.x + rect.size.x * stops[i + 1]
		on.draw_polygon(
				PackedVector2Array([Vector2(from, rect.position.y), Vector2(to, rect.position.y), Vector2(to, rect.end.y), Vector2(from, rect.end.y)]),
				PackedColorArray([colors[i], colors[i + 1], colors[i + 1], colors[i]]))


## 塩の欠けた線。使えない物・終わった物の上に引く。
static func draw_salt_line(on: CanvasItem, from: Vector2, length: float) -> void:
	var x := 0.0
	var i := 0
	while x < length:
		var step := SALT_STEP * (1.0 + 0.7 * sin(i * 2.4))
		if i % 5 != 3:  # 欠け
			on.draw_line(from + Vector2(x, 1.5 * sin(i * 1.7)), from + Vector2(minf(x + step, length), 1.5 * sin((i + 1) * 1.7)),
					Color(UiStyle.HEALTH, 0.75), 2.0, true)
		x += step
		i += 1


## 重ねて出す板。上の縁に綱、下の縁に細い線。
static func draw_board(on: CanvasItem, rect: Rect2, alpha: float = 0.96) -> void:
	on.draw_rect(rect, Color(UiStyle.PANEL, alpha))
	on.draw_line(rect.position, Vector2(rect.end.x, rect.position.y), UiStyle.ROPE, 4.0)
	on.draw_line(Vector2(rect.position.x, rect.end.y), rect.end, UiStyle.RULE, 2.0)


## 大きな知らせの文と、両側へ伸びる線。middle は文の中央、shown は現れた度合い 0〜1。返すのは文の幅の半分。
## 音が途切れるように、線は文から離れるほど薄い。
static func draw_banner(on: CanvasItem, text: String, middle: Vector2, shown: float) -> float:
	var half := UiStyle.get_text_width(text, UiStyle.SIZE_BANNER) * 0.5
	UiStyle.draw_text(on, text, middle, UiStyle.SIZE_BANNER, Color(UiStyle.TEXT, shown), HORIZONTAL_ALIGNMENT_CENTER)
	for side: float in [-1.0, 1.0]:
		var from := middle + Vector2(side * (half + BANNER_GAP), 0.0)
		var to := from + Vector2(side * BANNER_LINE * shown, 0.0)
		on.draw_polyline_colors(PackedVector2Array([from, to]),
				PackedColorArray([Color(UiStyle.TEXT_WEAK, 0.9 * shown), Color(UiStyle.TEXT_WEAK, 0.0)]), 2.0, true)
	return half
