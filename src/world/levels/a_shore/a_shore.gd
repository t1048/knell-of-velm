extends LevelRoot
## 区域 A 弔いの岸。形は a_shore_rooms.json（部屋の表）、置き方の根拠は docs/design/world.md 3 章。
# STUB: WLD-3・GAM-1 … 落下死（KillZone）と、死亡からの復帰の流れができたら、このスクリプトを消して LevelRoot を直に使う。

const RESPAWN_SECONDS := 3.5
const BASE_EAST_OF := -20.0  ## これより東で倒れたら灯鐘、西の浜なら開始点へ戻す


func _ready() -> void:
	super()
	for zone: Node in get_node(^"Zones").get_children():
		if String(zone.name).begins_with("Kill"):
			(zone as Area3D).body_entered.connect(_on_fell)
	Events.player_died.connect(_on_player_died)


func _on_fell(body: Node3D) -> void:
	if body is Player:
		(body as Player).kill()


func _on_player_died(_position: Vector3) -> void:
	var player := Game.get_player()
	var spot := &"bell_a1" if player.global_position.x > BASE_EAST_OF or player.global_position.y > 2.0 else &"start"
	await get_tree().create_timer(RESPAWN_SECONDS, false, true).timeout
	if is_inside_tree() and not player.is_alive():
		reset_actors()
		player.spawn_at(get_spawn_point(spot))
