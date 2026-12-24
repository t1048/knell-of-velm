class_name UiScreen
extends Control
## すべての画面の親（architecture.md 5.5、足し方は src/ui/README.md）。開け閉めは UiRoot が行う。
## 中身は page（1920×1080。画面の比率が違っても中央）に置く。選べる物は UiItem で、必ずどれか 1 つが選ばれている。
## _process を上書きするときは super(delta) を呼ぶ。

signal selection_changed(item: UiItem)
signal closed  ## 閉じ始めた。消える動き（CLOSE_SECONDS）はこの後に続くので、待つ側はすぐ先へ進める

const OPEN_SECONDS := 0.18
const CLOSE_SECONDS := 0.12
const COVER_SECONDS := 0.08  ## 上に画面が重なるとき、中身を消す。文字どうしが重なって見えないよう速く
const RISE := 12.0  ## 開くときに下から上がる px
const BACKING := 0.88  ## 背景の板の濃さ
const ACROSS_COST := 3.0  ## 進む向きから横へ外れた項目を、遠いものとして数える倍率

@export var pauses_game: bool = true
@export var covers: bool = true  ## true なら、下の画面の中身を隠す（背景は残す）。確認の板のように重ねる物は false
@export var open_sound: StringName = &"ui_open"
@export var close_sound: StringName = &"ui_close"

var ui: UiRoot  ## open の前に UiRoot が入れる
var page := Control.new()

var _selected: UiItem
var _index: int = 0  ## 選んでいる項目の番号。項目が消えたときに、近くを選び直すため
var _shown: float = 0.0
var _closing: bool = false
var _covered: bool = false


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	page.name = "Page"
	page.size = UiStyle.DESIGN
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(page)


# --- UiRoot が呼ぶ。上書きしてよい（super を呼ぶ） ---

func open(params: Dictionary) -> void:
	modulate.a = 0.0
	_place_page()


## 消える動きの後、自分で消える。
func close() -> void:
	_closing = true
	closed.emit()


## コントローラーの最初の位置。押せる物が無い画面は null。
func get_first_focus() -> Control:
	var items := get_items()
	return null if items.is_empty() else items[0]


## B・Esc・右クリック。true なら閉じる。
func on_cancel() -> bool:
	return true


## 上下左右の 1 歩。held は同じ向きへ押し続けている秒（値を速く送るときに使う）。
func on_move(step: Vector2i, _held: float) -> void:
	select(_find_next(step))


## LB・RB。-1 か 1。
func on_tab(_step: int) -> void:
	pass


## Y・C。操作の帯に出している間だけ意味を持たせる。
func on_detail() -> void:
	pass


## 右スティックの上下とホイール。長い文を送る行の数で、正が下（ScrollText.scroll へ渡す）。
func on_scroll(_lines: float) -> void:
	pass


## 上に重なった画面が閉じて、また見えるようになった。値を読み直す所。
func on_revealed() -> void:
	pass


# --- 選択 ---

## 見えていて、選べる項目。木の順。
func get_items() -> Array[UiItem]:
	var items: Array[UiItem] = []
	for node: Node in page.find_children("*", "UiItem", true, false):
		if not node.is_queued_for_deletion() and _is_shown_in_page(node as Control):
			items.append(node as UiItem)
	return items


func get_selected() -> UiItem:
	return _selected if is_instance_valid(_selected) else null


## null は無視する。silent なら音を鳴らさない。
func select(item: UiItem, silent: bool = false) -> void:
	if item == null or item == get_selected():
		return
	if get_selected() != null:
		_selected.set_selected(false)
	_selected = item
	_index = get_items().find(item)
	item.set_selected(true)
	if not silent:
		AudioManager.play_ui(&"ui_move")
	selection_changed.emit(item)


## 決定。選んでいる項目へ伝える。
func accept() -> void:
	if get_selected() != null:
		_selected.accept()


## マウスを動かした。項目の上なら選ぶ。
func hover(at: Vector2) -> void:
	select(_find_at(at))


## 左クリック。項目の上なら選んで決定、操作の帯の上ならそのアクションの名前を返す。何もない所なら何もしない。
func click(at: Vector2) -> StringName:
	var item := _find_at(at)
	if item != null:
		select(item, true)
		item.accept()
		return &""
	for bar: Node in page.find_children("*", "HintBar", true, false):
		var action := (bar as HintBar).get_action_at(at)
		if action != &"":
			return action
	return &""


## 下の画面を隠す・戻す。
func set_covered(covered: bool) -> void:
	if _covered and not covered:
		on_revealed()
	_covered = covered


# --- 組み立ての助け ---

## 画面いっぱいの暗い板。page の後ろに置く。
func add_backing(alpha: float = BACKING) -> ColorRect:
	var board := ColorRect.new()
	board.color = Color(UiStyle.PANEL, alpha)
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(board)
	move_child(board, page.get_index())
	return board


## page の中の決まった場所に部品を置く。ui.md 6 章の表の数をそのまま渡す。
func put(part: Control, rect: Rect2) -> Control:
	page.add_child(part)
	part.position = rect.position
	part.size = rect.size
	return part


## 見出し（ui.md 6 章の共通の部品）。
func add_heading(text: String) -> Label:
	var label := Label.new()
	label.theme_type_variation = &"UiHeading"
	label.text = text
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return put(label, Rect2(160, 54, 900, 64)) as Label


# --- 中身 ---

func _process(delta: float) -> void:
	_shown = move_toward(_shown, 0.0 if _closing else 1.0, delta / (CLOSE_SECONDS if _closing else OPEN_SECONDS))
	modulate.a = _shown
	page.modulate.a = move_toward(page.modulate.a, 0.0 if _covered else 1.0, delta / (COVER_SECONDS if _covered else OPEN_SECONDS))
	page.visible = page.modulate.a > 0.0
	_place_page()
	if _closing:
		if _shown <= 0.0:
			queue_free()
	elif not _covered:
		_keep_selection()


func _place_page() -> void:
	page.position = ((size - UiStyle.DESIGN) * 0.5 + Vector2(0, RISE * (1.0 - _shown))).round()


## 選択が必ずどこかにあるようにする。項目が消えたら、同じ番号の次の項目へ。
func _keep_selection() -> void:
	if get_selected() != null and not _selected.is_queued_for_deletion() and _is_shown_in_page(_selected):
		return
	var items := get_items()
	if not items.is_empty():
		select(items[clampi(_index, 0, items.size() - 1)], true)


## page 自体は消える途中でもよい。
func _is_shown_in_page(item: Control) -> bool:
	var node: Node = item
	while node != page:
		if node == null or not (node is CanvasItem) or not (node as CanvasItem).visible:
			return false
		node = node.get_parent()
	return true


func _find_at(at: Vector2) -> UiItem:
	for item: UiItem in get_items():
		if item.get_global_rect().has_point(at):
			return item
	return null


## step の向きの、いちばん近い項目。無ければ反対の端へ回る。それも無ければ null。
func _find_next(step: Vector2i) -> UiItem:
	if get_selected() == null:
		return null
	var axis := 0 if step.x != 0 else 1
	var from := _selected.get_global_rect()
	var ahead: UiItem = null
	var ahead_cost := INF
	var wrapped: UiItem = null
	var wrapped_cost := INF
	for item: UiItem in get_items():
		if item == _selected:
			continue
		var rect := item.get_global_rect()
		var side := absf(rect.get_center()[1 - axis] - from.get_center()[1 - axis]) * 0.01 \
				+ maxf(maxf(rect.position[1 - axis] - from.end[1 - axis], from.position[1 - axis] - rect.end[1 - axis]), 0.0)
		# 進む向きのすき間と、反対の端までの遠さ
		var gap := rect.position[axis] - from.end[axis] if step[axis] > 0 else from.position[axis] - rect.end[axis]
		var back := from.position[axis] - rect.end[axis] if step[axis] > 0 else rect.position[axis] - from.end[axis]
		if gap >= -1.0 and gap + side * ACROSS_COST < ahead_cost:
			ahead = item
			ahead_cost = gap + side * ACROSS_COST
		elif back >= -1.0 and side * ACROSS_COST - back < wrapped_cost:
			wrapped = item
			wrapped_cost = side * ACROSS_COST - back
	return ahead if ahead != null else wrapped
