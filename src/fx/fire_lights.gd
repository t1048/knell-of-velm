class_name FireLights
extends Node
## 同時に灯る火の光の数を絞る。Fx の子に 1 つ。カメラに近い順に選び、入れ替わりは滑らかに移す。
## 炎そのもの（面の光と暈）は消えないので、遠い灯も点としては見える。
## 光の数と影の上限は world.md 13 章。

const LIMIT := 5  ## 影なしと影つきを合わせた、火の光の数
const SHADOWS := 1  ## そのうち、影を落とす提灯の数。灯鐘と合わせて 2 まで
const REGION_SHADOWS: Dictionary[StringName, int] = {&"c_crypt": 2, &"d_tower": 0}  ## 区域で違う数。月の影が無い墓所は、柱と棚の影が動くのを見せる。大鐘楼は、窓からの月の影だけにする（敵を入れると、提灯の影 1 つで上限の 60 万三角形を超えた）。墓所の灯は、影を半球 2 枚で描く（6 面では、2 つで三角形が 83 万になった）
const REGION_GLOW: Dictionary[StringName, float] = {&"c_crypt": 1.6}  ## 火の光の強さに掛ける割合。墓所は石を暗くしたので、火の届く所をはっきり見せる
const BELL_RANGE := 28.0  ## 灯った灯鐘がこれより近ければ、その影を 1 つに数える m（rest_bell.tscn の distance_fade_shadow と同じ）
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
		_chosen.clear()
		return
	_wait -= delta
	if _wait <= 0.0:
		_wait = PICK
		_pick(lights)
	var glow: float = REGION_GLOW.get(_get_region(), 1.0)
	for light: FireLight in lights:
		light.apply(delta, _chosen.has(light), BLEND)
		light.light_energy *= glow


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
	var shadows := _count_shadows(from) if LevelQuality.get_row()["lamps"] else 0
	var halves := REGION_SHADOWS.has(_get_region())
	for light: FireLight in lights:
		light.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID if halves else OmniLight3D.SHADOW_CUBE
		var casts := light.casts and shadows > 0 and _chosen.has(light) and far[light] < SHADOW_RANGE
		if casts:
			shadows -= 1
		light.shadow_enabled = casts


func _get_region() -> StringName:
	var loader := Game.get_loader()
	var level := loader.get_current() if loader != null else null
	return level.region_id if level != null else &""


## 影を落としてよい提灯の数。灯鐘の影が見えている間は、その分を減らす。
func _count_shadows(from: Vector3) -> int:
	var count: int = REGION_SHADOWS.get(_get_region(), SHADOWS)
	for node: Node in get_tree().get_nodes_in_group(RestBell.GROUP):
		var bell := node as RestBell
		if GameState.is_bell_lit(bell.bell_id) and from.distance_to(bell.global_position) < BELL_RANGE:
			return maxi(count - 1, mini(SHADOWS, count))
	return count
