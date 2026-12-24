shader_type spatial;
render_mode blend_mix, cull_disabled, shadows_disabled, depth_draw_always;
// 掬い波。平らな板を、前が立ち後ろへ長く引く三日月形の波に起こす。波頭と足もとだけが白く泡立つ。
// lanes は柱や舟に当たって崩れた筋（0）。UV.x = 幅、UV.y = 前の足もと 0 → 後ろの端 1。

uniform float height = 1.15;
uniform float tail = 1.5;
uniform float bend = 0.55;
uniform float width = 2.6;
uniform float life : hint_range(0.0, 1.0) = 1.0;
uniform float lanes[6];
uniform vec3 deep : source_color = vec3(0.09, 0.19, 0.22);
uniform vec3 thin : source_color = vec3(0.3, 0.48, 0.52);
uniform vec3 foam : source_color = vec3(0.78, 0.86, 0.87);

varying float tall;
varying vec3 flow;

uint mix_bits(uvec3 p) {
	uint h = p.x * 1664525u + p.y * 1013904223u + p.z * 747796405u;
	h ^= h >> 16u; h *= 2246822519u; h ^= h >> 13u; h *= 3266489917u; h ^= h >> 16u;
	return h;
}
float cell(vec3 p) { return float(mix_bits(uvec3(ivec3(floor(p)) + 4096))) / 4294967295.0; }
float noise(vec2 p, float at) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(cell(vec3(i, at)), cell(vec3(i + vec2(1.0, 0.0), at)), f.x),
			mix(cell(vec3(i + vec2(0.0, 1.0), at)), cell(vec3(i + vec2(1.0, 1.0), at)), f.x), f.y);
}

float lane_at(float u) {
	float at = clamp(u * 6.0 - 0.5, 0.0, 5.0);
	int low = int(at);
	return mix(lanes[low], lanes[min(low + 1, 5)], at - float(low));
}

vec3 shape(vec2 uv) {
	float across = uv.x * 2.0 - 1.0;
	float body = pow(max(1.0 - across * across, 0.0), 0.55) * lane_at(uv.x) * life;
	float crest = 0.36;
	// 前の面は反り返り、波頭が足もとより前へ出る。後ろはゆるく引く。
	float up = uv.y < crest ? sin(uv.y / crest * 1.5708) : pow(1.0 - (uv.y - crest) / (1.0 - crest), 1.7);
	float z = uv.y < crest ? 0.28 * (1.0 - uv.y / crest) - 0.34 * pow(uv.y / crest, 2.0)
			: mix(-0.34, tail, (uv.y - crest) / (1.0 - crest));
	float ripple = (noise(vec2(uv.x * 9.0, TIME * 6.0), 1.0) - 0.5) * 0.22 * up;
	return vec3(across * width * 0.5, up * height * body * (1.0 + ripple) - 0.04, z + bend * across * across);
}

void vertex() {
	vec3 at = shape(UV);
	vec3 du = shape(UV + vec2(0.01, 0.0)) - shape(UV - vec2(0.01, 0.0));
	vec3 dv = shape(UV + vec2(0.0, 0.02)) - shape(UV - vec2(0.0, 0.02));
	VERTEX = at;
	NORMAL = normalize(cross(dv, du) + vec3(0.0, 0.0001, 0.0));
	tall = at.y / height;
	flow = vec3(UV.x * width, UV.y, lane_at(UV.x) * life);
}

void fragment() {
	float streak = noise(vec2(flow.x * 6.0, flow.y * 5.0 - TIME * 7.0), 2.0) * 0.6
			+ noise(vec2(flow.x * 15.0, flow.y * 11.0 - TIME * 11.0), 3.0) * 0.4;
	float crest = smoothstep(0.62, 0.98, tall + 0.3 * streak - 0.12);
	float foot = smoothstep(0.16, 0.0, UV.y) * 0.8;
	float white = clamp(crest + foot * smoothstep(0.3, 0.7, streak) + smoothstep(0.66, 0.86, streak) * 0.45, 0.0, 1.0);
	float edge = smoothstep(0.0, 0.1, min(UV.x, 1.0 - UV.x));
	ALBEDO = mix(mix(deep, thin, clamp(tall, 0.0, 1.0)), foam, white);
	ROUGHNESS = mix(0.12, 0.8, white);
	SPECULAR = 0.5;
	EMISSION = foam * white * 0.1;
	ALPHA = mix(0.78, 0.95, white) * edge * smoothstep(0.0, 0.25, flow.z) * smoothstep(1.0, 0.62, UV.y);
}
