extends "res://src/enemies/states/recover.gd"
## 塩の槍兵の、技の後の間。突進の後だけは、しばらく向き直れない。横へ避けた人に背中が空く。

var _stiff: float = 0.0


func enter(from: StringName, params: Dictionary) -> void:
	super(from, params)
	_stiff = data.special[&"charge_stiff"] if (brain as LancerBrain).was_charge() else 0.0


func decide() -> void:
	if _time >= _stiff:
		super()


func physics_update(delta: float) -> void:
	if _time < _stiff:
		_time += delta
		motor.stand(delta)
	else:
		super(delta)


func blocks_flinch_counter() -> bool:
	return _time < _stiff
