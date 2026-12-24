extends BossState
## 戦いの前。登場をまだ見せていなければ、その始まりの姿で止まって待つ。2 回目からは構えて待つ。


func enter(_from: StringName, _params: Dictionary) -> void:
	var clip := _get_intro_clip()
	if clip == &"":
		enemy.get_anim().play_loop(&"idle")
	else:
		enemy.get_anim().hold_pose(clip, 0.0)


func physics_update(delta: float) -> void:
	motor.stand(delta, -enemy.get_home().basis.z)


func uses_gait() -> bool:
	return _get_intro_clip() == &""


func can_rest() -> bool:
	return true


func _get_intro_clip() -> StringName:
	var intro := boss.get_boss_data().intro if boss.get_boss_data() != null else null
	return intro.clip if intro != null and not boss.is_known() else &""
