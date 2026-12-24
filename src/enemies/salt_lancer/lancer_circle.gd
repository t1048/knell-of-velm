extends "res://src/enemies/states/circle.gd"
## 塩の槍兵の待ち方。間合いの内側に入られたら、まっすぐ下がる。下がれないか、下がり続けた後は、踏みとどまって向き合う。


func physics_update(delta: float) -> void:
	if (enemy as SaltLancer).get_footing().retreat(delta):
		return
	if brain.get_distance() < data.keep_distance.x:
		motor.stand(delta, brain.get_direction())
	else:
		super(delta)
