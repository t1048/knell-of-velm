extends RefCounted
## コードで写して光らせる体の材質（灯持ちの灯・槍兵の目地・ボスの武器・イゼルの固まり）の描き方を、
## 初めて区域に立つ暗転の間に作っておくための見本（Fx が置く）。
## 光り方や霧の受け方の組み合わせが初めてだと、置いた瞬間に本体がシェーダーを作り、1 コマが 40〜50 ms 止まる
## （街から墓所へ初めて入った時の、槍兵の 1 体目がこれだった）。
## 人と敵の体の材質は、画像の使い方と裏表の描き方が全部同じなので、主人公の体から写した物で足りる。


## player の体に、材質の組み合わせを 1 つずつ着せる。描き方は Fx.keep_look が持ち続ける。
static func make_samples(player: Player) -> Node3D:
	var samples := Node3D.new()
	var body: MeshInstance3D = null
	for node: Node in player.get_anim().find_children("*", "MeshInstance3D", true, false):
		if (node as MeshInstance3D).skin != null:
			body = node as MeshInstance3D
			break
	var base := body.mesh.surface_get_material(0) as BaseMaterial3D if body != null else null
	if base == null:
		push_error("LookWarm: 主人公の体の材質が無い")
		return samples
	var looks: Dictionary[String, BaseMaterial3D] = {
		"seam": LancerSeam.make_look(base, true),
		"seam dark": LancerSeam.make_look(base, false),
		"glow": BossGlow.make_look(base),
	}
	for id: String in looks:
		Fx.keep_look(id, looks[id])
		samples.add_child(_dress(body.mesh, looks[id]))
	var hard := _dress(body.mesh, base)
	hard.material_overlay = IzelMoves.make_hard_look()
	Fx.keep_look("hard", hard.material_overlay as BaseMaterial3D)
	samples.add_child(hard)
	return samples


static func _dress(mesh: Mesh, look: Material) -> MeshInstance3D:
	var sample := MeshInstance3D.new()
	sample.mesh = mesh
	sample.material_override = look
	return sample
