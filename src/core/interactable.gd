class_name Interactable
extends Area3D
## 調べられる物の土台（architecture.md 4.7）。置き方と、物の側の書き方の手本は src/world/objects/。
## 原点は床の高さ、−Z が物の奥、+Z が使う人の立つ側。立つ位置・体の動き・知らせる時刻は action の行（InteractData）で決まる。
##
## 主人公が使うと、この順に呼ばれる:
##   begin_use → advance_use（刻みごと）→ interact（知らせる時刻に 1 回。ここで初めて「使われた」になる）→ end_use
## 知らせる時刻より前に攻撃などで中断されたら、interact は呼ばれず、end_use(false) が来る。
## 継いだクラスは要る物だけを上書きし、interact の中で super(player) を呼ぶ。

signal interacted(player: Player)

const INTERACTABLE_LAYER := 1 << 6  ## 物理レイヤー 7
const ZONE_HEIGHT := 1.6  ## 選べる範囲の高さ m。原点の上下 0.8 m までの足元から選べる
const ZONE_MIDDLE := 0.9

@export var action: StringName = &"look"  ## data/player.json の interactions の ID
@export var prompt_key: StringName  ## data/text/ui.json のキー。いつ変えてもよい
@export var focus_priority: int = 0  ## 重なったときに大きいほうを選ぶ
@export var underfoot: float = 0.0  ## 踏んで使う物（床の碑文）。原点からこの距離 m の中では、どちらを向いていても使え、体の向きも変えない
@export var needs_calm: bool = false  ## 気づいた敵が近くにいる間と、ボス戦の間は使えない。休息と会話だけ true（D-020）


# _ready でなく _init と _notification で決める。継いだクラスが _ready を書いても消えない。
func _init() -> void:
	collision_layer = INTERACTABLE_LAYER
	collision_mask = 0
	monitoring = false


func _notification(what: int) -> void:
	if what == NOTIFICATION_READY and find_children("*", "CollisionShape3D", false, false).is_empty():
		_add_zone()


# --- 物が答える ---

## 今使えるか。false の間は、案内も出ない。
func can_interact(_player: Player) -> bool:
	return true


## 使われた。
func interact(player: Player) -> void:
	if can_interact(player):
		interacted.emit(player)


func get_action() -> InteractData:
	return DataDB.get_interaction(action)


## 選ぶときの近さと向きを測る点（ワールド）。ふだんは原点。幅のある物は、主人公に近い点。
func get_aim_point(_player: Player) -> Vector3:
	return global_position


## 体が立つ所の候補（ワールド。−Z が体の向き）。前から順に、歩いて行ける所が選ばれる。
func get_stands(player: Player) -> Array[Transform3D]:
	var data := get_action()
	var frame := global_transform.orthonormalized()
	var turns: Array[float] = [0.0]
	if data.any_side:
		frame.basis = Basis.looking_at(-_get_side(player))
		turns = [0.0, 45.0, -45.0, 90.0, -90.0, 135.0, -135.0, 180.0]
	elif data.both_sides and is_behind(player):
		turns = [180.0]
	var stands: Array[Transform3D] = []
	for turn: float in turns:
		var way := frame.basis.rotated(Vector3.UP, deg_to_rad(turn))
		stands.append(Transform3D(way, frame.origin + way * Vector3(data.stand.x, 0.0, data.stand.y)))
	return stands


## 立つ所へ寄る前に、歩いて通る点（ワールド）。空なら、まっすぐ寄る。歩く間は攻撃を受け、受けたら中断する。
func get_way(_player: Player) -> Array[Vector3]:
	return []


## 物の裏（−Z の側）にいるか。
func is_behind(player: Player) -> bool:
	return global_basis.z.dot(player.global_position - global_position) < 0.0


# --- 使われている間（物を動かす側が上書きする） ---

## 体の動きが始まる。
func begin_use(_player: Player) -> void:
	pass


## 体の動きの時刻。刻みごとに、姿勢と同じ時刻で呼ばれる。物は PropTrack の表をこの秒で引いて動かす。
func advance_use(_time: float) -> void:
	pass


## 体が離れた。used = interact まで届いたか。立ち上がる動き（after）の間は advance_use は来ず、最後にこれが来る。
func end_use(_used: bool) -> void:
	pass


# --- 中身 ---

## 物から主人公への水平の向き。真上に立っていれば、主人公の背中の側。
func _get_side(player: Player) -> Vector3:
	var side := player.global_position - global_position
	side.y = 0.0
	return side.normalized() if side.length() > 0.05 else -player.get_facing()


## 当たりの形を子に置いていない物は、立つ位置のまわりを選べる範囲にする。
func _add_zone() -> void:
	var data := get_action()
	var middles: Array[Vector3] = [Vector3.ZERO]
	if data.clip != &"" and not data.any_side:
		middles = [Vector3(data.stand.x, 0.0, data.stand.y)]
		if data.both_sides:
			middles.append(-middles[0])
	for middle: Vector3 in middles:
		var shape := CylinderShape3D.new()
		shape.radius = data.reach
		shape.height = ZONE_HEIGHT
		var zone := CollisionShape3D.new()
		zone.shape = shape
		zone.position = middle + Vector3.UP * ZONE_MIDDLE
		add_child(zone)
