shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform, fog_disabled;
// 火の玉が砕けた瞬間の、丸い光。大きくなりながらすぐ消える。

instance uniform float progress = 0.0;
uniform vec3 tint : source_color = vec3(1.0, 0.42, 0.12);
uniform float energy = 1.0;

void vertex() {
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	VERTEX = center + vec3(VERTEX.xy * length(MODEL_MATRIX[0].xyz) * mix(0.55, 1.15, sqrt(progress)), 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float d = length(UV * 2.0 - 1.0);
	float left = 1.0 - smoothstep(0.0, 0.6, progress);
	ALBEDO = tint * energy;
	ALPHA = pow(max(1.0 - d, 0.0), 1.7) * left;
}
