extends RefCounted
## character_preview.gd の --mode=layer。歩き・横歩き・後ろ歩き・走りに、盾の構え (guard_idle) を上半身だけ重ねて撮る。
## ゲームと同じ AnimDriver.set_upper_body で重ねる。上半分 = 斜め前、下半分 = 後ろ。1 行が 1 つの歩き。
##   godot_<ID>_layer.png   --clips=walk_f,strafe_l で歩きを選ぶ

const Preview = preload("res://tools/preview/character_preview.gd")
const UPPER := &"guard_idle"
const GAITS: Array[String] = ["idle", "walk_f", "strafe_l", "strafe_r", "walk_b", "run_f"]
const COLS := 6


func run(preview: Preview) -> void:
	(preview.get_model() as Node3D).visible = false
	var body := Node3D.new()
	preview.add_child(body)
	var anim := AnimDriver.new()
	body.add_child(anim)
	anim.setup(StringName(preview.character))
	preview.dress_as(anim)
	var tree := preview.get_tree()
	var shots: Array[Image] = []
	for azimuth: float in [30.0, 150.0]:
		for gait: String in GAITS:
			if not anim.has_clip(StringName(gait)) or not (preview.only.is_empty() or preview.only.has(gait)):
				continue
			anim.play_loop(StringName(gait), 1.0, 0.0)
			anim.set_upper_body(UPPER, 1.0)
			for i: int in 12:
				await tree.physics_frame
			for i: int in COLS:
				anim.set_loop_phase(float(i) / COLS)
				await tree.physics_frame
				await tree.physics_frame
				anim.set_frozen(true)
				preview.look(azimuth, 0.35, 4.2, Vector3(0, 0.95, 0))
				shots.append(await preview.shot(Vector2i(300, 330)))
				anim.set_frozen(false)
	preview.save(shots, COLS, "godot_%s_layer.png" % preview.character)
