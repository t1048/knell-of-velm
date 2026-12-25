class_name EnemyState
extends ActorState
## 敵の状態の土台（combat.md 12 章）。1 刻みに decide（次へ移るかの判断）→ physics_update（動き）の順で 1 回ずつ呼ばれる。

const TIME_EPSILON := 0.0001

var enemy: EnemyBase:
	get:
		return actor as EnemyBase
var brain: EnemyBrain:
	get:
		return enemy.get_brain()
var motor: EnemyMotor:
	get:
		return enemy.get_motor()
var looks: EnemyLook:
	get:
		return enemy.get_looks()
var data: EnemyData:
	get:
		return enemy.get_enemy_data()

@onready var tuning := DataDB.get_enemy_tuning()


func decide() -> void:
	pass


## 見失った・離れすぎたときに、途中でやめて移ってよいか。技や被弾の途中は false。
func can_leave() -> bool:
	return false


## まだ気づいていない敵が、相手に気づける状態か。
func can_notice() -> bool:
	return false


## 体の速さに合わせて、足の運びを選ぶか。1 回再生のクリップを使う状態は false。
func uses_gait() -> bool:
	return true


## 当てられても、ひるまないか。ダメージは受ける。
func resists_hurt() -> bool:
	return false


## 正面の致命を受ける状態か（受け流された後、または鐘割り・ボスの体幹崩れ）。
func accepts_front_critical() -> bool:
	return false


## 雑魚が軽い攻撃以外（強・溜め・響撃など）で崩れた大よろけ中か（break_mult の対象）。
func has_break_bonus() -> bool:
	return false


## ひるみ上限後の打ち返しを禁じる状態か（槍兵の突進後の硬直など）。
func blocks_flinch_counter() -> bool:
	return false


## 盾を持つ敵が、正面の軽攻撃を防げるか。技の間は MoveData.guard の区間で決まる。
func can_guard() -> bool:
	return false


## 上半身に盾の構えを重ねるか。
func shows_guard() -> bool:
	return can_guard()


## 主人公が遠いとき、処理を止めてよいか。
func can_rest() -> bool:
	return false


## 途中の割り込みが終わった後の行き先。
func resume() -> void:
	machine.force(EnemyBase.CHASE if enemy.is_aggro() else EnemyBase.RETURN)


func get_walk_speed() -> float:
	return data.walk_speed * looks.get_pace()


func get_run_speed() -> float:
	return data.run_speed * looks.get_pace()
