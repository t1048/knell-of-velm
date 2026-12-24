extends Node3D
## 大鐘が鳴った時に、鐘の口から降る塩と錆。原点は鐘の口の真ん中。粉の煙は出さない（真下から見ると、鐘が隠れる）。

const SALT := 320
const RUST := 200
const RUST_COLOR := Color(0.16, 0.12, 0.09)  ## 暖色に見えない、暗い錆
const RIM := Vector2(1.6, 3.5)  ## 降り始める所の、中心からの距離 m
const HIGH := 5.0  ## 胴の中の、この高さまでの物が落ちてくる m
const FLOOR := 9.0


## 暗い間に 1 度描いて、描き方を用意する（EndingStage が呼ぶ）。
func warm_up() -> void:
	shake()


func cool_down() -> void:
	for chips: Node in get_children():
		chips.queue_free()


func shake() -> void:
	_drop(SALT, Vector2(0.03, 0.15))
	_drop(RUST, Vector2(0.03, 0.17)).set_shader_parameter(&"salt", RUST_COLOR)


func _drop(count: int, size: Vector2) -> ShaderMaterial:
	var chips := SaltChips.new()
	for index: int in count:
		var way := Vector3.FORWARD.rotated(Vector3.UP, randf() * TAU)
		var share := randf()
		chips.add(way * lerpf(RIM.x, RIM.y, sqrt(share)) + Vector3.UP * (1.0 - share) * HIGH, way,
				randf() * randf() * 1.3, randf_range(1.8, 3.0), lerpf(size.x, size.y, randf() * randf()))
	add_child(chips)
	chips.play(Vector2(-1.5, 0.0), 0.15, 0.3, FLOOR)
	return chips.material_override as ShaderMaterial
