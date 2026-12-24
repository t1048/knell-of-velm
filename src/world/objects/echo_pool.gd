class_name EchoPool
extends Interactable
## 響き溜まり（architecture.md 5.9）。死んだときに落とした残響。LevelRoot が、GameState の溜まりのとおりに置き、消す。
## 拾うと光が拾った人の胸へ上がり、拾う前にもう一度死ぬと、広がって消える。

const ENERGY := 1.15
const APPEAR_WAIT := 0.5
const APPEAR := 1.0  ## 現れる秒
const TAKEN := 0.7  ## 拾われて消える秒
const LOST := 1.4  ## 消えてなくなる秒
const CHEST := 1.0
const FLASH := 2.4  ## 拾ったとき、まわりを淡く照らす光の強さ
const FLOOR_WAIT := 3  ## 区域を足してから、床の当たりが使えるまでの刻み
const FLOOR_MASK := 0b1

var _look: ShaderMaterial
var _age: float = -APPEAR_WAIT
var _gone: float = -1.0  ## 消え始めてからの秒。負なら、まだある
var _taker: Player
var _ticks: int = 0
var _from: Vector3

@onready var _pool := $Look as Node3D
@onready var _lamp := $Look/Lamp as OmniLight3D


func _ready() -> void:
	var mesh := $Look/echo_pool_a as MeshInstance3D
	_look = mesh.mesh.surface_get_material(0).duplicate() as ShaderMaterial
	mesh.set_surface_override_material(0, _look)
	($Look/echo_pool_b as MeshInstance3D).hide()
	_look.set_shader_parameter(&"energy", 0.0)
	AudioManager.start_loop(&"echo_pool", self)
	Events.region_entered.connect(_on_region_entered)


func can_interact(_player: Player) -> bool:
	return _gone < 0.0


## 残響が戻ると、LevelRoot が vanish を呼ぶ。
func interact(player: Player) -> void:
	if not can_interact(player):
		return
	super(player)
	_taker = player
	var amount := GameState.collect_echo_pool()
	Fx.echoes.gather(Fx.echoes.get_ring(global_position), player, amount, &"echo_back")
	SaveManager.request_autosave()
	Game.get_ui().show_toast(DataDB.get_text(&"toast_echo_back"))


## 拾われたか、前の溜まりとして消える。動きの後で自分を消す。
func vanish() -> void:
	if _gone >= 0.0:
		return
	_gone = 0.0
	_from = _pool.global_position
	AudioManager.stop_loop(&"echo_pool", self)


func _process(delta: float) -> void:
	_age += delta
	var level := clampf(_age / APPEAR, 0.0, 1.0)
	if _gone >= 0.0:
		_gone += delta
		var done := clampf(_gone / (TAKEN if _taker != null else LOST), 0.0, 1.0)
		if is_instance_valid(_taker):
			# 縮みながら胸へ上がる。途中でいちばん明るい。
			var chest := _taker.get_global_transform_interpolated().origin + Vector3.UP * CHEST
			_pool.global_position = _from.lerp(chest, ease(done, 2.2))
			_pool.scale = Vector3.ONE * lerpf(1.0, 0.12, ease(done, 1.6))
			level *= (1.0 + 2.2 * sin(PI * done)) * (1.0 - done * done)
			_lamp.visible = true
			_lamp.light_energy = FLASH * sin(PI * sqrt(done))
		else:
			_pool.scale = Vector3(1.0 + 0.8 * done, 1.0 - 0.7 * done, 1.0 + 0.8 * done)
			level *= (1.0 - done) * (1.0 - done)
		if done >= 1.0:
			queue_free()
	_look.set_shader_parameter(&"energy", ENERGY * level)


## 坂の上では、波紋を床に沿わせる。
func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks < FLOOR_WAIT:
		return
	set_physics_process(false)
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(
			global_position + Vector3.UP * 0.5, global_position + Vector3.DOWN * 0.5, FLOOR_MASK))
	if not hit.is_empty():
		_pool.basis = Basis(Quaternion(Vector3.UP, hit["normal"]))


## 区域の入れ替えで音が止まるので、頼み直す。
func _on_region_entered(_region: StringName) -> void:
	if _gone < 0.0:
		AudioManager.start_loop(&"echo_pool", self)
