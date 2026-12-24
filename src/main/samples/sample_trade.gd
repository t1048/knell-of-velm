extends SamplePart
## 店と打ち直しの画面を開く見本。検証用の部屋だけに置く。開き方と閉じ方は Npc と同じ（操作を止め、攻撃を受けたら閉じる）。
## screen が空なら、試すための鐘片 5・残響 2,000・大鉈をくれる箱になる。使うたびに貰える。
# STUB: NPC-2 … トルクが区域に立ったら、test_room.tscn の TradeShop・TradeForge・TradeGoods と一緒に消す。

const SHARDS := 5
const ECHOES := 2000

@export var screen: StringName  ## shop・forge
@export var look: PackedScene

var _open: bool = false


func _ready() -> void:
	add_child(look.instantiate())
	Events.hit_landed.connect(_on_hit_landed)


func can_interact(_player: Player) -> bool:
	return not _open


func interact(player: Player) -> void:
	super(player)
	if screen == &"":
		GameState.add_item(GameState.SHARD, SHARDS)
		GameState.add_echoes(ECHOES)
		if GameState.get_item_count(&"cleaver") == 0:
			GameState.add_item(&"cleaver")
	elif not _open and Game.get_mode() == Game.Mode.PLAYING:
		_open = true
		Game.set_scripted(true)
		await Game.get_ui().open_screen(screen).tree_exited
		if is_inside_tree():
			_open = false
			Game.set_scripted(false)


func _on_hit_landed(_hit: HitData, result: HitResult) -> void:
	if _open and result.target is Player and result.outcome not in [Defs.Outcome.NONE, Defs.Outcome.EVADED]:
		Game.get_ui().close_all()
