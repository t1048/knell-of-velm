class_name MusicPlayer
extends Node
## 曲の入れ替えと、戦いの層（audio.md 2.4・2.5）。どの場面で何を鳴らすかは SceneSounds。

const FIGHT_IN := 1.2
const FIGHT_OUT := 5.0
const FIGHT_LINGER := 4.0  ## 敵がいなくなってから、戦いの層が消え始めるまで

var _library: SoundLibrary
var _decks: Array[MusicDeck] = []
var _current: MusicDeck  ## 鳴っている（入ってくる）曲。無ければ null
var _next_layer: int = 0  ## 曲が無い間に指定された層。次の曲の始めに使う
var _fighting: bool = false  ## 戦いの層が入っている
var _calm: float = 0.0  ## 敵が気づいていない秒


func setup(library: SoundLibrary) -> void:
	_library = library
	for index: int in 2:
		_decks.append(MusicDeck.new(self))


func _process(delta: float) -> void:
	for deck: MusicDeck in _decks:
		deck.step(delta)


## 無い曲なら false。そのときも前の曲は消える。同じ曲なら何もしない。
func play(id: StringName, fade: float) -> bool:
	if _current != null and _current.id == id:
		return true
	stop(fade)
	var data := _library.get_music(id)
	if data == null:
		return false
	for deck: MusicDeck in _decks:
		if deck.is_playing() and deck.id == id:
			deck.fade_to(1.0, fade)  # 消えかけている同じ曲へ戻る
			_current = deck
			return true
	# 2 つとも鳴っていれば、先に消え始めた方（今まで _current でなかった方）を使い直す。
	var target := _decks[0] if not _decks[0].is_playing() else _decks[1]
	if target.is_playing():
		target = _decks[0] if _decks[0].get_loudness() < _decks[1].get_loudness() else _decks[1]
	_fighting = false
	if not target.start(id, data, _library, _next_layer, fade):
		return false
	_next_layer = 0
	_current = target
	return true


## 曲のファイルを先に読んでおく。始める瞬間に、読み込みで止まらない。
func prepare(id: StringName) -> void:
	var data := _library.get_music(id)
	for stem: StringName in data.stems if data != null else []:
		_library.load_music(stem, data.loop_from)


func stop(fade: float) -> void:
	if _current != null:
		_current.fade_to(0.0, fade)
	_current = null


func stop_now() -> void:
	_current = null
	_next_layer = 0
	for deck: MusicDeck in _decks:
		deck.stop()


## 曲が無い間なら、次の曲の始めの層になる。
func set_layer(layer: int, fade: float) -> void:
	if _current == null:
		_next_layer = layer
	else:
		_current.set_layer(layer, fade)


## 無ければ null。
func get_current() -> MusicDeck:
	return _current


## 敵が気づいているかを、決まった間隔で渡す。探索の曲だけ、戦いの層を足し引きする。
func update_fight(aggro: bool, delta: float) -> void:
	_calm = 0.0 if aggro else _calm + delta
	if _current == null or not _current.data.is_explore():
		return
	if aggro and not _fighting:
		_fighting = true
		_current.set_layer(1, FIGHT_IN)
	elif _fighting and _calm >= FIGHT_LINGER:
		_fighting = false
		_current.set_layer(0, FIGHT_OUT)
