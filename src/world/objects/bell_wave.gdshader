shader_type spatial;
// 鐘の音の輪。中心からの距離が front の所にある床・壁・柱を、輪の形に光らせる（奥行きの画像から場所を求める）。
// 地形に沿って広がるので、段や坂でも途切れない。空には出ない。値は bell_wave.gd が動かす。
render_mode unshaded, blend_add, cull_front, depth_test_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 color : source_color = vec3(0.663, 0.894, 0.941);
uniform float strength = 0.0;
uniform vec3 center = vec3(0.0); // ワールドの位置
uniform float front = 0.0;       // 先頭の輪の半径 m
uniform float gap = 2.6;         // 後に続く輪との間 m
uniform float tail = 5.0;        // 輪の内側に残る、薄い光の幅 m

float ring(float behind, float wide) {
	// 外側は短く、内側は長く消える。線でなく、通り過ぎる光に見せる。
	float edge = behind < 0.0 ? wide * 0.6 : wide * 1.8;
	return 0.75 * exp(-behind * behind / (edge * edge)) + 0.17 * step(0.0, behind) * (1.0 - smoothstep(0.0, tail, behind));
}

void fragment() {
	float depth = texture(depth_texture, SCREEN_UV).r;
	if (depth <= 0.0) {
		discard;
	}
	vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	vec3 at = (INV_VIEW_MATRIX * vec4(view.xyz / view.w, 1.0)).xyz;
	float behind = front - length(at - center);
	float wide = 0.16 + 0.025 * front;
	float light = ring(behind, wide)
			+ 0.30 * step(gap, front) * ring(behind - gap, wide * 0.7)
			+ 0.12 * step(gap * 2.0, front) * ring(behind - gap * 2.0, wide * 0.5);
	ALBEDO = color;
	ALPHA = clamp(light * strength, 0.0, 1.0);
}
