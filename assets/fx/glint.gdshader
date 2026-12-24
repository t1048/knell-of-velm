shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform;
// 当たった点の短いきらめき。カメラを向いた 4 本の細い光。

instance uniform float progress = 0.0;
uniform vec3 tint : source_color = vec3(0.92, 0.98, 1.0);
uniform float energy = 2.0;
uniform float ends = 0.35; // progress がここまでで消える

void vertex() {
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	float t = clamp(progress / ends, 0.0, 1.0);
	vec2 at = VERTEX.xy * length(MODEL_MATRIX[0].xyz) * mix(1.0, 0.6, t);
	float turn = 0.5;
	at = vec2(at.x * cos(turn) - at.y * sin(turn), at.x * sin(turn) + at.y * cos(turn));
	VERTEX = center + vec3(at, 0.12); // 相手の体に埋もれないよう少し手前
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 at = abs(UV * 2.0 - 1.0);
	float t = clamp(progress / ends, 0.0, 1.0);
	float star = max(0.0, 1.0 - at.x) * smoothstep(0.05, 0.0, at.y) + max(0.0, 1.0 - at.y) * smoothstep(0.05, 0.0, at.x);
	float core = 1.0 - smoothstep(0.0, 0.22, length(at));
	ALBEDO = tint * energy;
	ALPHA = clamp(star * 0.8 + core, 0.0, 1.0) * (1.0 - t) * smoothstep(0.35, 1.1, -VERTEX.z);
}
