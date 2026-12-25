extends RefCounted
## 人の体の影だけを、粗い形で描く。影は、月で 1 回、近くの灯 1 つごとに 2〜6 回描き直すので、体の細かい形のままだと、
## 主人公 1 人の影で 12 万三角形になった（提灯 2 つの納骨堂）。影の縁はぼかすので、粗くしても見分けられない。
## 同じ骨で動く写しを隣に置き、体は影を落とさず、写しは影だけを落とす。

const NAME := "Shade"  ## 写しの名前の終わり
const BIAS := 0.05  ## 写しを、これだけ早く粗い形に替える（lod_bias）。取り込みで作られた、元の 4 分の 1 ほどの形になる
const SHARE := 0.2  ## 形を固定するときに選ぶ、元の三角形に対する割合の下限


## anim の下の、骨で動いて影を落とす体の全部。済んでいる物は飛ばす。戻り値は、今作った写し。
## fixed なら、粗い形だけのメッシュを作って持たせる。カメラが体を囲む箱に入ると、エンジンは距離を 0 とみなして細かい形を選ぶので、
## いつもカメラのそばにいる主人公に使う。作るのに 10 ms ほど掛かる。暗転の間に呼ぶ。
static func split(anim: Node, fixed: bool = false) -> Array[MeshInstance3D]:
	var made: Array[MeshInstance3D] = []
	for node: Node in anim.find_children("*", "MeshInstance3D", true, false):
		var body := node as MeshInstance3D
		if body.skin == null or body.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
			continue
		var mesh := _make_coarse(body.mesh) if fixed else body.mesh
		if mesh == null:
			continue
		var shade := MeshInstance3D.new()
		shade.name = body.name + NAME
		shade.mesh = mesh
		shade.skin = body.skin
		shade.layers = body.layers
		shade.transform = body.transform
		shade.lod_bias = 1.0 if fixed else BIAS
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		shade.physics_interpolation_mode = body.physics_interpolation_mode
		body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		body.get_parent().add_child(shade)
		shade.skeleton = body.skeleton  # 同じ親の下なので、道も同じ
		made.append(shade)
	return made


## 取り込みで作られた粗い形（LOD）の 1 つを、使う頂点だけのメッシュにする。粗い形が無ければ null。
static func _make_coarse(mesh: Mesh) -> ArrayMesh:
	var coarse := ArrayMesh.new()
	var plain := StandardMaterial3D.new()  # 元の材質は接線と画像を求める。影には要らない
	plain.cull_mode = BaseMaterial3D.CULL_DISABLED
	for surface: int in mesh.get_surface_count():
		var data := RenderingServer.mesh_get_surface(mesh.get_rid(), surface)
		var full: int = data.get("index_count", 0)
		var wide := 2 if int(data.get("vertex_count", 0)) <= 0x10000 else 4
		var bytes := PackedByteArray()
		for lod: Dictionary in data.get("lods", []):  # 細かい順
			if (lod["index_data"] as PackedByteArray).size() / wide >= full * SHARE:
				bytes = lod["index_data"]
		if bytes.is_empty():
			return null
		var from := mesh.surface_get_arrays(surface)
		var points: PackedVector3Array = from[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = from[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = from[Mesh.ARRAY_WEIGHTS]
		var per := bones.size() / points.size()
		var places: Dictionary[int, int] = {}  ## 元の頂点の番号 → 新しい番号
		var indices := PackedInt32Array()
		var kept := PackedVector3Array()
		var kept_bones := PackedInt32Array()
		var kept_weights := PackedFloat32Array()
		for at: int in range(0, bytes.size(), wide):
			var old := bytes.decode_u16(at) if wide == 2 else bytes.decode_u32(at)
			if not places.has(old):
				places[old] = kept.size()
				kept.append(points[old])
				kept_bones.append_array(bones.slice(old * per, (old + 1) * per))
				kept_weights.append_array(weights.slice(old * per, (old + 1) * per))
			indices.append(places[old])
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = kept
		arrays[Mesh.ARRAY_BONES] = kept_bones
		arrays[Mesh.ARRAY_WEIGHTS] = kept_weights
		arrays[Mesh.ARRAY_INDEX] = indices
		coarse.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {},
				Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if per == 8 else 0)
		coarse.surface_set_material(surface, plain)
	return coarse
