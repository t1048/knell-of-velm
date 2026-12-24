extends LevelRoot
## 区域 A 弔いの岸。形は a_shore_rooms.json（部屋の表）、置き方の根拠は docs/design/world.md 3 章。

const RESPAWN_SECONDS := 3.5


func _ready() -> void:
	super()
	Events.player_died.connect(_on_player_died)


# STUB: GAM-1 … 死亡の流れができたら、このスクリプトを消して LevelRoot を直に使う。
# 今は最後の灯鐘（打つ前は開始点）へ戻して、遊び続けられるようにする。
func _on_player_died(_position: Vector3) -> void:
	await get_tree().create_timer(RESPAWN_SECONDS, false, true).timeout
	var player := Game.get_player()
	if is_inside_tree() and player != null and not player.is_alive():
		reset_actors()
		var bell := GameState.get_last_bell()
		player.spawn_at(find_free_spot(get_spawn_point(bell if ProgressData.find_region(bell) == region_id else &"start")))
		Game.get_camera().snap_behind()
