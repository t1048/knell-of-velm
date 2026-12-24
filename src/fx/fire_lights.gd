class_name FireLights
extends Node
## 同時に灯る火の光の数を絞る。Fx の子に 1 つ。カメラに近い順に選び、入れ替わりは滑らかに移す。
## 炎そのもの（面の光と暈）は消えないので、遠い灯も点としては見える。
## 影なしの光は、街で 7（窓 2 を含む）、墓所で 6 まで（world.md 14 章）。

const LIMIT := 5  ## 影なしと影つきを合わせた、火の光の数
const SHADOWS := 1  ## そのうち、影を落とす提灯の数。灯鐘と合わせて 2 まで
const SHADOW_RANGE := 11.0  ## これより遠い提灯は影を落とさない m
const PICK := 0.15  ## 選び直す間隔 秒
const BLEND := 0.25  ## 入れ替わりの秒
const KEEP := 0.85  ## 今灯っている光を、この割合だけ近いとみなす（境目で入れ替わり続けない）

var _wait: float = 0.0
var _chosen: Array[FireLight] = []


func _process(delta: float) -> void:
	var lights: Array[FireLight] = []
	for node: Node in get_tree().get_nodes_in_group(FireLight.GROUP):
		lights.append(node as FireLight)
	if lights.is_empty():
		return
	_wait -= delta
	if _wait <= 0.0:
		_wait = PICK
		_pick(lights)
	for light: FireLight in lights:
		light.apply(delta, _chosen.has(light), BLEND)


## 今灯っている火の光の数（確認用）。
func count_lit() -> int:
	return get_tree().get_nodes_in_group(FireLight.GROUP).filter(func(node: Node) -> bool:
		return (node as FireLight).visible).size()


func _pick(lights: Array[FireLight]) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var from := camera.global_position
	var far: Dictionary[FireLight, float] = {}
	var ready: Array[FireLight] = []
	for light: FireLight in lights:
		if light.strength > 0.0 and light.is_inside_tree():
			far[light] = from.distance_to(light.global_position) * (KEEP if _chosen.has(light) else 1.0)
			ready.append(light)
	ready.sort_custom(func(a: FireLight, b: FireLight) -> bool: return far[a] < far[b])
	_chosen = ready.slice(0, LIMIT)
	var shadows := SHADOWS if LevelQuality.get_row()["lamps"] else 0
	for light: FireLight in lights:
		var casts := light.casts and shadows > 0 and _chosen.has(light) and far[light] < SHADOW_RANGE
		if casts:
			shadows -= 1
		light.shadow_enabled = casts
