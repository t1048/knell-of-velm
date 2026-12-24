shader_type spatial;
// 漁の網。斜めに交わる縄の目だけを残して抜く。
render_mode cull_disabled;

uniform vec3 cord : source_color = vec3(0.27, 0.27, 0.24);
uniform float mesh_size = 0.07;    // 目の大きさ m
uniform float thickness = 0.10;     // 目に対する縄の太さ

void fragment() {
	vec2 at = mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * UV / mesh_size;
	vec2 near = abs(fract(at) - 0.5) * 2.0;           // 1 が縄の真ん中
	float line = max(near.x, near.y);
	float knot = min(near.x, near.y);
	float wide = fwidth(line);
	float shown = smoothstep(1.0 - thickness - wide, 1.0 - thickness + wide, line);
	ALBEDO = cord * mix(0.75, 1.15, smoothstep(0.7, 1.0, knot));
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	ALPHA = shown;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
}
