shader_type spatial;
// 流れる霧の層（MistSheet）。立てた板（flat = 0）と、地面に寝かせた板（flat = 1）で同じ物を使う。光は受けない。
// 物と交わる所と、カメラの近くでは薄れる。板の縁へ向かっても消える。
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D clouds : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 color : source_color = vec3(0.25, 0.337, 0.369);
uniform float strength : hint_range(0.0, 1.0) = 0.5;
uniform float speed = 0.35;                 // 流れる速さ m/秒
uniform float grain = 26.0;                 // 塊の大きさ m
uniform float flat_sheet : hint_range(0.0, 1.0) = 0.0;
uniform float soft = 1.6;                   // 物の手前で薄れる長さ m
uniform float near_begin = 1.5;             // カメラからこの距離で消え、near_end で元の濃さ
uniform float near_end = 9.0;
uniform float seed = 0.0;
uniform vec3 moon_way = vec3(-0.60, 0.375, 0.715);
uniform float moonlit = 0.35;               // 月の側で明るくなる分

varying vec3 v_world;
varying vec2 v_size;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_size = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
}

void fragment() {
	vec2 at = flat_sheet > 0.5 ? v_world.xz : vec2(UV.x * v_size.x, (1.0 - UV.y) * v_size.y * 2.4);
	vec2 drift = vec2(TIME * speed, flat_sheet * TIME * speed * 0.35);
	vec4 big = texture(clouds, (at + drift) / grain + seed);
	vec4 small = texture(clouds, (at + drift * 1.7) / (grain * 0.37) - seed);
	float puff = smoothstep(0.22, 0.95, big.r * 0.62 + small.b * 0.38);
	vec2 rim = min(UV, 1.0 - UV);
	float shape = flat_sheet > 0.5
			? smoothstep(0.0, 0.22, rim.x) * smoothstep(0.0, 0.22, rim.y)
			: smoothstep(0.0, 0.22, rim.x) * smoothstep(0.0, 0.70, UV.y) * smoothstep(1.0, 0.93, UV.y);
	float far = length(VERTEX);
	float raw = texture(depth_map, SCREEN_UV).x;
	vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	float gap = VERTEX.z - behind.z / behind.w;
	float a = strength * shape * mix(0.25, 1.0, puff);
	a *= smoothstep(0.0, soft, gap) * smoothstep(near_begin, near_end, far);
	vec3 way = normalize(v_world - CAMERA_POSITION_WORLD);
	ALBEDO = color * (1.0 + moonlit * pow(max(dot(way, normalize(moon_way)), 0.0), 3.0));
	ALPHA = clamp(a, 0.0, 1.0);
}
