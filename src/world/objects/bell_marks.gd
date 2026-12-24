class_name BellMarks
extends Node3D
## 門の鐘の印（world.md 2・7 章）。鳴る前は暗く、鐘を鳴らすと、その鐘の印が 1 つずつ青白く灯る。
## 大扉では gate_door の中の印 3 つと、そろった後の合わせ目を灯す。潮門では gate_door と letter を書き、門に付いた印を灯す。
## 印の無い門では、letter と part を書き、印 1 つを自分の所に置く。
## 灯りは門ごとに 1 つだけ。灯った印の数で明るくなる。

const FLAGS: Dictionary[String, StringName] = {"a": &"a.bell.rung", "b": &"b.bell.rung", "c": &"c.bell.rung"}
const SEAM := "seam"
const SEAM_WAIT := 1.2  ## 三つ目の印から、合わせ目が灯るまで 秒
const GLOW := 1.6
const PALE := Color("#A9E4F0")
const PREFIX := "great_gate_6_"
const LAMP_FAR := 30.0

@export var gate_door: NodePath  ## 大扉か潮門の RegionGateDoor。自分より前に置く
@export var letter: String = ""  ## 印 1 つの門だけ。a・b・c
@export var part: PackedScene  ## letter を書いたときの、印を取り出す great_gate_6 の .glb
@export var energy: float = 0.9

var _lights: Dictionary[String, BellLight] = {}
var _looks: Dictionary[String, Array] = {}  ## 印 → 材質
var _lamp: OmniLight3D
var _seam_wait: float = 0.0


func _ready() -> void:
	if letter != "" and not gate_door.is_empty():
		_add(letter, (get_node(gate_door) as RegionGateDoor).get_look().find_children("*_mark_" + letter, "MeshInstance3D", true, false))
	elif letter != "":
		var mark := WorldPart.copy_mesh(self, part, PREFIX + "mark_" + letter)
		mark.position = -mark.get_aabb().get_center()
		_add(letter, [mark])
	else:
		var look := (get_node(gate_door) as RegionGateDoor).get_look()
		for id: String in FLAGS:
			_add(id, look.find_children(PREFIX + "mark_" + id + "*", "MeshInstance3D", true, false))
		_add(SEAM, look.find_children(PREFIX + SEAM + "*", "MeshInstance3D", true, false))
	_lamp = OmniLight3D.new()
	_lamp.position = Vector3(0, 0, 1.0)
	_lamp.light_color = PALE
	_lamp.omni_range = 5.5
	_lamp.distance_fade_enabled = true
	_lamp.distance_fade_begin = LAMP_FAR
	add_child(_lamp)
	Events.flag_changed.connect(_on_flag_changed)
	_show()
	set_process(false)


func _add(id: String, meshes: Array) -> void:
	var materials := []
	for mesh: MeshInstance3D in meshes:
		materials.append(WorldPart.own_material(mesh))
	_looks[id] = materials
	_lights[id] = BellLight.new(_is_lit(id))


func _is_lit(id: String) -> bool:
	if id == SEAM:
		return FLAGS.values().all(func(flag: StringName) -> bool: return GameState.has_flag(flag))
	return GameState.has_flag(FLAGS[id])


func _on_flag_changed(flag: StringName, value: bool) -> void:
	var id: Variant = FLAGS.find_key(flag)
	if not value or id == null or not _lights.has(id):
		return
	_lights[id].strike(1.5)
	if _lights.has(SEAM) and _is_lit(SEAM):
		_seam_wait = SEAM_WAIT
	set_process(true)


func _process(delta: float) -> void:
	if _seam_wait > 0.0:
		_seam_wait -= delta
		if _seam_wait <= 0.0:
			_lights[SEAM].strike(2.0)
	var settled := _seam_wait <= 0.0
	for id: String in _lights:
		_lights[id].advance(delta)
		settled = settled and _lights[id].is_settled()
	_show()
	if settled:
		set_process(false)


func _show() -> void:
	var sum := 0.0
	for id: String in _lights:
		var level := _lights[id].get_level()
		sum += level
		for material: ShaderMaterial in _looks[id]:
			material.set_shader_parameter(&"glow", GLOW * level)
	_lamp.light_energy = energy * sum / _lights.size() ** 0.5
	_lamp.visible = sum > 0.0
