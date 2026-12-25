shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 煙出しから昇る細い煙。縦に立ったままカメラを向く板 1 枚。原点は筒の口で、口のすぐ上だけが、中の火でわずかに赤い。

uniform vec3 smoke : source_color = vec3(0.36, 0.42, 0.45);
uniform vec3 ember : source_color = vec3(1.0, 0.54, 0.23);
uniform float density : hint_range(0.0, 1.0) = 0.42;
uniform float lean = 0.9; // 上の端が風で流れる m
varying float drift;

float cell(ivec2 at) {
	uint n = uint(at.x + 4096) * 1597334677u ^ uint(at.y + 4096) * 3812015801u;
	n = (n ^ (n >> 15u)) * 2246822519u;
	return float((n ^ (n >> 13u)) & 65535u) / 65535.0;
}

float noise(vec2 at) {
	ivec2 base = ivec2(floor(at));
	vec2 part = smoothstep(vec2(0.0), vec2(1.0), fract(at));
	return mix(mix(cell(base), cell(base + ivec2(1, 0)), part.x),
			mix(cell(base + ivec2(0, 1)), cell(base + ivec2(1, 1)), part.x), part.y);
}

void vertex() {
	vec3 right = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	float up = 1.0 - UV.y;
	vec2 scale = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	vec3 at = MODEL_MATRIX[3].xyz + right * (VERTEX.x * scale.x) + vec3(lean * up * up * scale.x, VERTEX.y * scale.y, 0.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at, 1.0)).xyz;
}

void fragment() {
	float up = 1.0 - UV.y;
	float time = mod(TIME, 900.0);
	float sway = (noise(vec2(3.0, up * 2.4 - time * 0.35)) - 0.5) * 0.7 * up;
	float side = abs((UV.x - 0.5) * 2.0 + sway);
	float wide = mix(0.13, 0.72, up);
	float puff = noise(vec2(UV.x * 4.0, up * 6.0 - time * 0.55)) * 0.65 + noise(vec2(UV.x * 9.0 + 7.0, up * 13.0 - time * 0.9)) * 0.35;
	float body = (1.0 - smoothstep(wide * 0.3, wide, side)) * smoothstep(0.12, 0.7, puff + 0.35 * (1.0 - up));
	ALBEDO = mix(ember * 0.6, smoke, smoothstep(0.0, 0.05, up));
	ALPHA = body * density * smoothstep(0.0, 0.02, up) * pow(1.0 - up, 1.3);
}
