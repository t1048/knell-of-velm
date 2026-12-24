extends "res://src/enemies/states/chase.gd"
## 塩の槍兵の寄り方。普段と違うのは 2 つ: 遠くからでも突進の順番を取る。懐で背や横へ回られたら、下がりながら向き直る。


func decide() -> void:
	var distance := brain.get_distance()
	if brain.is_lost() or brain.is_turn_stale():
		super()
	elif (distance <= tuning.approach_range or (brain as LancerBrain).wants_charge()) and brain.take_turn():
		brain.try_attack()
	elif distance <= brain.get_ring().y:
		machine.request(EnemyBase.CIRCLE)


func physics_update(delta: float) -> void:
	if brain.get_distance() < data.special[&"pocket"]:
		var plan := brain.get_plan()
		if (plan == null or brain.get_angle() > plan.angle) and (enemy as SaltLancer).get_footing().step_back(delta):
			return
	super(delta)
