shader_type spatial;
// 印 16 個 (kit_marks.png、4 x 4) を面の上に重ねる。彫り跡は暗く沈み、塩や海藻は盛り上がる。
// UV = 画像の中の場所そのまま。頂点色 RGB = 掛ける色 (彫り跡は暗い石、ひびは塩の白)。
// glow を上げると、鳴った鐘の印や壊せる壁のひびが青白く光る (art.md 3 章)。
render_mode cull_back, depth_draw_never;

uniform sampler2D kit_marks : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 glow_color : source_color = vec3(0.663, 0.894, 0.941);
uniform float glow : hint_range(0.0, 4.0) = 0.0;

void fragment() {
	vec4 t = texture(kit_marks, UV);
	ALBEDO = COLOR.rgb * (0.4 + 1.2 * t.b);
	ALPHA = t.a * COLOR.a;
	NORMAL_MAP = vec3(t.rg, 1.0);
	ROUGHNESS = 0.8;
	EMISSION = glow_color * glow * t.a;
}
