extends LevelRoot
## 検証用の部屋（architecture.md 3.2）。`--level=test_room` で直接開く。区域と同じ形の子ノードを持つ。
## 開始点は原点（向き −Z）。段差 0.35 m・上れない段 0.5 m・坂 30 度と 50 度・高さ 6 m の台・深い水の穴がある。灯鐘と三つの鐘は、開始点の後ろの壁ぎわ。
## 開始点の右の武器立てを使うと、武器 4 つが手に入る（十字キー左右で持ち替え）。
## 潮起きの民が 3 体: 背を向けて立つ・穴の向こうの奥でこちらを向く・右の柱の先に伏せる。全員倒すか、休むか、主人公が倒れると、元の場所へ戻る。
## 東の口の先は、塩の墓所と同じ暗さの広間（太い柱 5 本、北は浅い水）。灯持ちが 1 体いる。
## 西の口の先は、幅 4 m・高さ 4.8 m の通路と、鐘割りの広間（16 × 18 m）。北西の角は天井が 3.3 m と低く、南西の角は階段で上がる高さ 1.6 m の台。
## 南東の口（幅 2 m・高さ 2.6 m）の先は、塩の槍兵の広間（15 × 15 m、墓所の暗さ）。手前の 6 m は天井が 3 m と低く、柱 2 本、東は 1.4 m 低い段（南の階段で戻る）。

const REFILL_SECONDS := 8.0  ## 全員倒してから戻るまで

@onready var _spawns := $Spawns as Node3D


func _ready() -> void:
	super()
	Events.enemy_died.connect(_refill_when_empty)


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
