shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform;
// burst.gdshader の粒を描く。いつもカメラを向き、速いほど進む向きへ伸びる。COLOR.r = 経過の割合、COLOR.g = 煙なら 1。

uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 tint_end : source_color = vec3(1.0);
uniform float energy = 1.0;
uniform float opacity : hint_range(0.0, 1.0) = 1.0;
uniform float puff_opacity : hint_range(0.0, 1.0) = 0.3;
uniform float stretch = 0.0; // 速さの何秒ぶん伸ばすか
uniform float softness : hint_range(0.01, 1.0) = 0.5; // 粒の縁のぼけ
varying float seed;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	vec2 pace = (VIEW_MATRIX * vec4(INSTANCE_CUSTOM.xyz, 0.0)).xy;
	seed = INSTANCE_CUSTOM.w;
	float width = length(MODEL_MATRIX[0].xyz);
	float fast = length(pace);
	vec2 up = fast > 0.01 && COLOR.g < 0.5 ? pace / fast : vec2(0.0, 1.0);
	vec2 side = vec2(up.y, -up.x);
	float tall = width + fast * stretch * (1.0 - COLOR.g);
	VERTEX = center + vec3(side * VERTEX.x * width + up * VERTEX.y * tall, 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float age = COLOR.r;
	float grain = 1.0 - smoothstep(1.0 - softness, 1.0, length(at));
	float cloud = smoothstep(1.0, 0.1, length(at)) * smoothstep(0.15, 0.75, noise(at * 2.2 + seed * 40.0) + 0.25 * (1.0 - age));
	float shape = mix(grain * opacity, cloud * puff_opacity, COLOR.g);
	ALBEDO = mix(tint, tint_end, age) * energy;
	// 終わりに向けて薄くし、カメラのすぐ前では消す（画面いっぱいに光らせない）。
	ALPHA = shape * (1.0 - age * age) * smoothstep(0.35, 1.1, -VERTEX.z);
}
