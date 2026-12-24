shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform;
// 受け流しの鐘の波紋。カメラを向いた輪が 1 度だけ広がり、内側に細い輪が 2 本遅れて続く。
// 光るのは輪の線だけで、面は光らせない（目がくらまないように）。

instance uniform float progress = 0.0; // 0〜1
uniform vec3 tint : source_color = vec3(0.72, 0.95, 1.0);
uniform float energy = 1.6;
uniform float opacity : hint_range(0.0, 1.0) = 0.9;
uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform float thickness = 0.03; // 輪の太さ。半径に対する割合

void vertex() {
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	VERTEX = center + vec3(VERTEX.xy * length(MODEL_MATRIX[0].xyz), 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

float ring(float d, float late, float wide) {
	float t = clamp((progress - late) / (1.0 - late), 0.0, 1.0);
	float at = 0.95 * (1.0 - pow(1.0 - t, 3.0));
	float line = 1.0 - smoothstep(0.0, wide * (1.0 + 0.6 * t), abs(d - at));
	return line * step(late, progress) * (1.0 - t) * (1.0 - t * t);
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float d = length(at);
	float turn = atan(at.y, at.x);
	d += 0.008 * sin(turn * 8.0) * progress; // 打った鐘の縁のたわみ
	float lines = ring(d, 0.0, thickness) + 0.6 * ring(d, 0.12, thickness * 0.6) + 0.35 * ring(d, 0.24, thickness * 0.4);
	// 床や壁に埋もれる手前で薄くし、切り口を見せない。
	vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_texture, SCREEN_UV).r, 1.0);
	float gap = smoothstep(0.0, 0.3, VERTEX.z - behind.z / behind.w);
	ALBEDO = tint * energy;
	ALPHA = clamp(lines, 0.0, 1.0) * opacity * gap * smoothstep(0.4, 1.4, -VERTEX.z);
}
