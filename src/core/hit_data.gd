class_name HitData
extends RefCounted
## 命中 1 回の中身。攻撃側が作り、Hurtbox.take_hit へ渡す（architecture.md 4.2）。

var attacker: ActorBase
var move_id: StringName
var damage: float  ## 倍率を掛けた後。相手の軽減の前
var damage_type: Defs.DamageType = Defs.DamageType.PHYSICAL
var poise_damage: float
var guard_stamina: float  ## 防いだ側が失うスタミナ（軽減の前）
var weight: Defs.HitWeight = Defs.HitWeight.LIGHT
var direction: Vector3  ## 攻撃側から見た水平の向き。長さ 1
var position: Vector3  ## 当たった点（ワールド）
var guardable: bool = true
var parryable: bool = false
var evadable: bool = true
var hit_stop: float = 0.06
var glancing: bool = false  ## 効きの弱い所（槍の柄）で当たった。手応えの絵と音を軽くする
var stops_attacker: bool = true  ## 当たった瞬間に、攻撃側も止まるか。輪は 2 体目から false


## 相手ごとに position と direction を変えて渡すための写し。
func copy() -> HitData:
	var other := HitData.new()
	other.attacker = attacker
	other.move_id = move_id
	other.damage = damage
	other.damage_type = damage_type
	other.poise_damage = poise_damage
	other.guard_stamina = guard_stamina
	other.weight = weight
	other.direction = direction
	other.position = position
	other.guardable = guardable
	other.parryable = parryable
	other.evadable = evadable
	other.hit_stop = hit_stop
	other.glancing = glancing
	other.stops_attacker = stops_attacker
	return other
