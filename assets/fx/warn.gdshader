shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform;
// 盾も受け流しも効かない攻撃の知らせ。敵の体の輪郭の後ろに赤橙の光がにじむ。暖色を使う数少ない所（vision.md 6 章）。
// 始めにさっと灯り、振るまで少しずつ強くなる。点滅はさせない。

instance uniform float progress = 0.0;
uniform vec3 tint : source_color = vec3(1.0, 0.27, 0.05);
uniform float energy = 1.7;

void vertex() {
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	VERTEX = center + vec3(VERTEX.xy * length(MODEL_MATRIX[0].xyz), 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float glow = pow(max(0.0, 1.0 - length(at)), 1.8);
	float line = max(0.0, 1.0 - abs(at.x)) * smoothstep(0.035, 0.0, abs(at.y)) * (1.0 - smoothstep(0.0, 0.22, progress));
	float level = smoothstep(0.0, 0.08, progress) * mix(0.55, 1.0, progress) * (1.0 - smoothstep(0.9, 1.0, progress));
	ALBEDO = tint * energy;
	ALPHA = clamp(glow * level * 0.8 + line, 0.0, 1.0);
}
