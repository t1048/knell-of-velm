class_name Notices
extends Control
## お知らせの係。出来事を聞いて、左の小さな知らせ（Toasts）と中央の大きな知らせ（Banner）へ渡し、拾った記録を開く。
## 遊んでいる間と、鐘を使う・会話などの演出の間だけ時間を進める。ポーズや暗転の間は止めて待ち、続きから出す。
## ほかの部品が出す知らせは UiRoot.show_toast・show_banner を通る。

const NOTE_WAIT := 0.75  ## 拾ってから記録を開くまで。拾い物の光が胸に入るのを待つ
const SCREENS_BELOW: Array[StringName] = [&"", &"rest", &"dialogue"]  ## この画面の上には出してよい（場所が重ならない）

var _hud: Hud
var _region: StringName  ## 最後に名前を出した区域。境の通路から戻っただけでは、もう出さない
var _had_pool: bool = false  ## 響き溜まりが残っている。保存を読んだときは知らせが来ないので、体が現れた時にも見直す
var _lost: bool = false  ## 溜まりを残したまま倒れた
var _note: StringName  ## これから開く記録
var _note_wait: float = 0.0
var _toasts := Toasts.new()
var _banner := Banner.new()


func setup(hud: Hud) -> void:
	_hud = hud


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_toasts)
	add_child(_banner)
	UiStyle.place(_toasts, Toasts.RECT, Vector2(0.0, 1.0))
	UiStyle.place(_banner, Banner.RECT, Vector2(0.5, 0.0))
	Events.item_gained.connect(_on_item_gained)
	Events.region_entered.connect(_on_region_entered)
	Events.echo_pool_changed.connect(_on_echo_pool_changed)
	Events.player_spawned.connect(_on_player_spawned)
	Game.mode_changed.connect(_on_mode_changed)
	SaveManager.save_failed.connect(func(_slot: int, _reason: String) -> void:
		_toasts.add(DataDB.get_text(&"toast_save_failed"), null, 1, Toasts.Look.LOSS))


func add_toast(text: String, icon: Texture2D) -> void:
	_toasts.add(text, icon)


func add_banner(kind: StringName, text: String) -> void:
	_banner.add(kind, text)


func _process(delta: float) -> void:
	var top := Game.get_ui().get_top() if Game.get_ui() != null else &""
	var mode := Game.get_mode()
	visible = mode in [Game.Mode.PLAYING, Game.Mode.SCRIPTED] and top in SCREENS_BELOW
	if not visible:
		return
	_toasts.advance(delta)
	_banner.advance(_hud.is_fighting(), delta)
	if _note != &"" and mode == Game.Mode.PLAYING:
		_note_wait -= delta
		if _note_wait <= 0.0 and top == &"":
			var id := _note
			_note = &""
			Game.get_ui().open_screen(&"note", {"id": id})


## 店で買った物は、店の画面に数が出るので知らせない。記録は、題の付いた画面が開く。
func _on_item_gained(id: StringName, count: int) -> void:
	if Game.get_ui().get_top() != &"":
		return
	var title := ""
	if DataDB.get_ids(&"weapon").has(id):
		title = DataDB.get_weapon(id).name
	elif DataDB.get_ids(&"art").has(id):
		title = DataDB.get_art(id).name
	elif DataDB.get_ids(&"item").has(id):
		if DataDB.get_item(id).kind == &"note":
			_note = id
			_note_wait = NOTE_WAIT
			return
		title = DataDB.get_item(id).name
	if title != "":
		var path := HudSlots.ITEM_PATH % id
		_toasts.add(title, load(path) as Texture2D if ResourceLoader.exists(path) else null, count)


## 表に無い区域（検証用の場面）では出さない。
func _on_region_entered(id: StringName) -> void:
	if id == _region or not DataDB.get_ids(&"region").has(id):
		return
	_region = id
	_banner.add(Banner.REGION, DataDB.get_region(id).name)


## 倒れたときは、前の溜まりがあったかを覚えてから、新しい溜まりに替える。
func _on_echo_pool_changed(exists: bool) -> void:
	var player := Game.get_player()
	if _had_pool and player != null and not player.is_alive():
		_lost = true
	_had_pool = exists


func _on_player_spawned(_player: Player) -> void:
	if _lost:
		_lost = false
		_toasts.add(DataDB.get_text(&"toast_echo_lost"), null, 1, Toasts.Look.LOSS)
	_had_pool = not GameState.get_echo_pool().is_empty()


func _on_mode_changed(mode: Game.Mode) -> void:
	if mode in [Game.Mode.DEAD, Game.Mode.TITLE, Game.Mode.ENDING]:
		_toasts.clear()
		_banner.clear()
		_note = &""
	elif mode == Game.Mode.LOADING:
		_banner.clear()  # 灯鐘を渡った先で、前の場所の知らせの続きを出さない
	if mode == Game.Mode.TITLE:
		_region = &""
		_had_pool = false
		_lost = false
