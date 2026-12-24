shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform, fog_disabled;
// 胸の小鐘が鳴った光。カメラを向いた、やわらかいにじみと、ごく薄い輪 1 本。
// 輪を強くしない。受け流しと体幹の崩れの輪（parry_ring = 致命を入れられる印）と見間違えるため。
// 小鐘の所に置くので、背後からは体の輪郭のまわりだけがにじむ。

instance uniform float progress = 0.0;
uniform vec3 tint : source_color = vec3(0.663, 0.894, 0.941);
uniform float energy = 1.3;
uniform float haze : hint_range(0.0, 1.0) = 0.6;
uniform float rim : hint_range(0.0, 1.0) = 0.16;

void vertex() {
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	VERTEX = center + vec3(VERTEX.xy * length(MODEL_MATRIX[0].xyz), 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float d = length(UV * 2.0 - 1.0);
	float left = 1.0 - progress;
	float soft = max(1.0 - d, 0.0);
	float at = 0.3 + 0.45 * (1.0 - left * left * left);
	float line = 1.0 - smoothstep(0.0, 0.035, abs(d - at));
	ALBEDO = tint * energy;
	ALPHA = clamp(soft * soft * haze * 1.6 + line * rim, 0.0, 1.0) * left * left * smoothstep(0.0, 0.08, progress + 0.02)
			* smoothstep(0.4, 1.4, -VERTEX.z);
}
