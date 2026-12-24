extends LevelRoot
## 検証用の部屋（architecture.md 3.2）。`--level=test_room` で直接開く。区域と同じ形の子ノードを持つ。
## 開始点は原点（向き −Z）。段差 0.35 m・上れない段 0.5 m・坂 30 度と 50 度・高さ 6 m の台・深い水の穴がある。灯鐘と三つの鐘は、開始点の後ろの壁ぎわ。
## 潮起きの民が 3 体: 背を向けて立つ・穴の向こうの奥でこちらを向く・右の柱の先に伏せる。全員倒すか、休むか、主人公が倒れると、元の場所へ戻る。

const RESPAWN_SECONDS := 3.5  ## 倒れ切る（2.4 秒）まで見えるように
const REFILL_SECONDS := 8.0  ## 全員倒してから戻るまで

@onready var _spawns := $Spawns as Node3D


func _ready() -> void:
	super()
	Events.player_died.connect(_on_player_died)
	Events.enemy_died.connect(_refill_when_empty)


# STUB: GAM-1 … 死亡の流れができたら消す。今は最後の灯鐘（打つ前は開始点）へ戻して遊び続けられるようにする。
func _on_player_died(_position: Vector3) -> void:
	await get_tree().create_timer(RESPAWN_SECONDS, false, true).timeout
	var player := Game.get_player()
	if is_inside_tree() and player != null and not player.is_alive():
		reset_actors()
		var bell := GameState.get_last_bell()
		player.spawn_at(find_free_spot(get_spawn_point(bell if ProgressData.find_region(bell) == region_id else &"start")))
		Game.get_camera().snap_behind()


func _refill_when_empty(_enemy: EnemyBase, _echoes: int) -> void:
	if _count_alive() > 0:
		return
	await get_tree().create_timer(REFILL_SECONDS, false, true).timeout
	if is_inside_tree() and _count_alive() == 0:
		reset_actors()


func _count_alive() -> int:
	var count := 0
	for node: Node in _spawns.get_children():
		if node is EnemyBase and (node as EnemyBase).is_alive():
			count += 1
	return count
