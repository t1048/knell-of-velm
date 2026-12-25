shader_type spatial;
// 焚き火の炎。いつもカメラを向く縦の板 3 枚を重ね、下から上へ流れる揺らぎで先を裂く。段の少ない色で、低ポリゴンの絵に合わせる。
// 足し算で重ねると、明るい床の上で桃色に白けるので、ふつうに重ねる。
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec3 hot : source_color = vec3(1.0, 0.86, 0.52);
uniform vec3 middle : source_color = vec3(1.0, 0.52, 0.14);
uniform vec3 cool : source_color = vec3(0.80, 0.20, 0.05);
uniform float energy = 1.25;
instance uniform float shift = 0.0;  // 板ごとに揺れをずらす

// 乱数は整数で混ぜる（sin の乱数は GPU の誤差で段が出る）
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
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	right = normalize(vec3(right.x, 0.0, right.z));
	vec2 scale = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	vec3 world = MODEL_MATRIX[3].xyz + right * (VERTEX.x * scale.x) + vec3(0.0, VERTEX.y * scale.y, 0.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
}

void fragment() {
	float height = 1.0 - UV.y;
	float time = mod(TIME, 900.0) + shift * 7.0;
	float wave = noise(vec2(shift * 9.0 + UV.x * 3.0, height * 2.2 - time * 2.1)) * 0.6
			+ noise(vec2(shift * 5.0 + UV.x * 8.0, height * 5.0 - time * 3.7)) * 0.4;
	float sway = (noise(vec2(shift * 3.0, height * 1.6 - time * 1.4)) - 0.5) * 0.7 * height;
	float side = abs((UV.x - 0.5) * 2.0 + sway);
	float width = 0.72 * pow(1.0 - height, 0.75) * smoothstep(-0.25, 0.22, height);   // 下がふくらみ、先が細い
	float heat = 1.0 - side / max(width, 0.001) - height * 0.25 + (wave - 0.5) * (0.25 + height * 1.3);
	float outer = smoothstep(0.08, 0.16, heat);
	vec3 color = mix(cool, middle, smoothstep(0.22, 0.34, heat));
	color = mix(color, hot, smoothstep(0.56, 0.68, heat));
	ALBEDO = color * energy;
	ALPHA = outer * mix(0.55, 0.92, smoothstep(0.1, 0.5, heat)) * smoothstep(0.0, 0.06, height);
}
