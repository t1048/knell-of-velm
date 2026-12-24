class_name Hearth
extends Node3D
## 小屋の前の小さな焚き火。石の輪・流木・炎・弱い光。当たりは石の輪だけで、触れても傷つかない。原点は床。
## 灯鐘より暗く、狭くする（道しるべは灯鐘だけ。world.md 8 章）。

const STONES := 9
const RING := 0.34  ## 石の輪の半径 m
const STONE_SCALE := 0.052  ## 岩の部品（約 4 m）を、手で持てる石にする
const LOGS := 5
const LOG_SCALE := 0.2  ## 杭の部品（3 m）を、薪にする
const FLAMES := 3  ## 炎の板。位置と高さと揺れをずらす
const LIGHT_BREATH := Vector2(0.18, 7.3)  ## 光の揺れ。割合と速さ

@export var stone: PackedScene  ## rock_4.glb
@export var stone_mesh: String = "rock_4_a"
@export var log_part: PackedScene  ## post_3.glb
@export var log_mesh: String = "post_3_a"
@export var kit: Material  ## 区域の材質
@export var flame: Material

var _energy: float = 0.0
var _clock: float = 0.0

@onready var _light := $Light as OmniLight3D


func _ready() -> void:
	_energy = _light.light_energy
	for index: int in STONES:
		var turn := TAU * index / STONES
		var one := _copy(stone, stone_mesh, STONE_SCALE * (0.85 + 0.3 * fmod(index * 0.37, 1.0)))
		one.position = Vector3(sin(turn), 0.0, cos(turn)) * RING
		one.rotation.y = index * 2.4
	for index: int in LOGS:
		var turn := TAU * index / LOGS + 0.3
		var one := _copy(log_part, log_mesh, LOG_SCALE)
		one.position = Vector3(sin(turn), 0.0, cos(turn)) * 0.24
		one.rotation = Vector3(-0.72, turn, 0.0)
		one.scale = Vector3(LOG_SCALE * 1.3, LOG_SCALE * 0.62, LOG_SCALE * 1.3)
	for index: int in FLAMES:
		var sheet := QuadMesh.new()
		sheet.size = Vector2(0.34, 0.60 - 0.10 * index)
		sheet.center_offset = Vector3(0.0, sheet.size.y * 0.5, 0.0)
		sheet.material = flame
		var one := MeshInstance3D.new()
		one.mesh = sheet
		one.position = Vector3(0.09, 0.0, 0.0).rotated(Vector3.UP, TAU * index / FLAMES) + Vector3.UP * 0.05
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		one.set_instance_shader_parameter(&"shift", 0.37 * index)
	var tube := CylinderShape3D.new()
	tube.radius = RING + 0.06
	tube.height = 0.5
	var shape := CollisionShape3D.new()
	shape.shape = tube
	shape.position.y = 0.25
	WorldPart.add_body(self, 2, &"stone").add_child(shape)


func _process(delta: float) -> void:
	_clock += delta * LIGHT_BREATH.y
	_light.light_energy = _energy * (1.0 - LIGHT_BREATH.x * (0.5 + 0.25 * sin(_clock) + 0.25 * sin(_clock * 1.73)))


func _copy(part: PackedScene, mesh_name: String, size: float) -> MeshInstance3D:
	var one := WorldPart.copy_mesh(self, part, mesh_name)
	one.material_override = kit
	one.scale = Vector3.ONE * size
	return one
