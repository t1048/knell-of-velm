class_name Pickup
extends Interactable
## 拾い物（architecture.md 5.9、world.md 10 章）。床の青白い光。どの向きからでも拾え、拾うと印が立って、もう出ない。
## item_id は道具・武器・鐘技のどれでもよい。拾った物の名前は、Events.item_gained を聞いて画面が出す。
## 敵の落とす物は drop で置く（印が無いので、区域を出ると消える）。

const ENERGY := 1.0
const TAKEN := 0.55  ## 拾われた光が、胸へ上がって消える秒
const APPEAR := 0.6
const CHEST := 1.1
const GREAT: Array[StringName] = [&"clear_vessel"]  ## 武器・鐘技と同じく、胸の光を大きくする道具
const SCENE := "res://src/world/objects/pickup.tscn"

@export var item_id: StringName
@export var count: int = 1
@export var flag_id: StringName  ## 拾った印。&"a.pickup.shard_01" など
@export var look_offset: Vector3  ## 光だけをずらす m。台や祭壇の上の物は、原点を手前の床に置き、光を台の上へ上げる

var _look: ShaderMaterial
var _age: float = 0.0
var _taker: Player  ## 拾った人。いなければ、まだある
var _gone: float = 0.0
var _from: Vector3

@onready var _light := $Look as Node3D


## 敵が落とす物など。置いた物は parent（区域の Interactables など）の子になる。
static func drop(item: StringName, amount: int, at: Vector3, parent: Node3D) -> Pickup:
	var thing := (load(SCENE) as PackedScene).instantiate() as Pickup
	thing.item_id = item
	thing.count = amount
	parent.add_child(thing)
	thing.global_position = at
	thing.reset_physics_interpolation()
	return thing


func _ready() -> void:
	if flag_id != &"" and not ProgressData.is_flag(flag_id):
		push_error("Pickup %s: 印の形が違う: %s" % [name, flag_id])
	if GameState.has_flag(flag_id):
		set_process(false)
		queue_free()
		return
	var mesh := $Look/echo_pool_b as MeshInstance3D
	_look = WorldPart.own_material(mesh)
	($Look/echo_pool_a as MeshInstance3D).hide()
	_look.set_shader_parameter(&"energy", 0.0)
	_light.position = look_offset


func can_interact(_player: Player) -> bool:
	return _taker == null and not is_queued_for_deletion()


## 印と中身を、同じフレームで変える（save.md 2 章）。
func interact(player: Player) -> void:
	if not can_interact(player):
		return
	super(player)
	_taker = player
	_from = _light.global_position
	if flag_id != &"":
		GameState.set_flag(flag_id)
	GameState.add_item(item_id, count)
	SaveManager.request_autosave()
	var hint := _get_hint()
	if hint != &"":
		Game.get_ui().show_toast(DataDB.get_text(hint))


## 名前の知らせの次に出す、使い方の知らせ（story.md 8.3）。
func _get_hint() -> StringName:
	if item_id == &"clear_vessel":
		return &"toast_vessel"
	if DataDB.get_ids(&"weapon").has(item_id):
		return &"toast_weapon"
	return &"toast_art" if DataDB.get_ids(&"art").has(item_id) else &""


func _is_great() -> bool:
	return GREAT.has(item_id) or DataDB.get_ids(&"weapon").has(item_id) or DataDB.get_ids(&"art").has(item_id)


func _process(delta: float) -> void:
	_age += delta
	var level := clampf(_age / APPEAR, 0.0, 1.0)
	if _taker != null:
		_gone += delta
		var done := clampf(_gone / TAKEN, 0.0, 1.0)
		if is_instance_valid(_taker):
			var chest := _taker.get_global_transform_interpolated().origin + Vector3.UP * CHEST
			_light.global_position = _from.lerp(chest, ease(done, 2.0))
		_light.scale = Vector3.ONE * lerpf(1.0, 0.15, done)
		level *= (1.0 + 1.5 * sin(PI * done)) * (1.0 - done * done)
		if done >= 1.0:
			Fx.feel.play_on_player(&"gain_great" if _is_great() else &"gain")
			queue_free()
	_look.set_shader_parameter(&"energy", ENERGY * level)
