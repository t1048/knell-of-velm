shader_type canvas_item;
// 碑文の板。角の欠けた暗い石に、上下の縁へ波の線が彫ってある（床の read_slab と同じ意匠）。
// 乱数は整数で混ぜる。fract(sin()) だと、GPU の誤差で薄い四角の段が見える。

uniform vec2 size = vec2(960.0, 232.0);
uniform vec3 dark : source_color = vec3(0.055, 0.086, 0.102);
uniform vec3 pale : source_color = vec3(0.137, 0.188, 0.208);
uniform vec3 salt : source_color = vec3(0.62, 0.70, 0.70);
uniform float alpha = 0.94;

float pick(ivec2 at) {
	uint n = uint(at.x) * 1664525u ^ uint(at.y) * 22695477u;
	n = (n ^ (n >> 15u)) * 2246822519u;
	n = (n ^ (n >> 13u)) * 3266489917u;
	return float((n ^ (n >> 16u)) & 65535u) / 65535.0;
}

float noise(vec2 p) {
	ivec2 cell = ivec2(floor(p));
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	return mix(mix(pick(cell), pick(cell + ivec2(1, 0)), f.x), mix(pick(cell + ivec2(0, 1)), pick(cell + ivec2(1, 1)), f.x), f.y);
}

// 縁までの距離。中が負。角は丸く、ところどころ欠ける。
float edge(vec2 p) {
	vec2 q = abs(p - size * 0.5) - (size * 0.5 - 22.0);
	float d = length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - 16.0;
	return d + 7.0 * smoothstep(0.62, 0.95, noise(p / 26.0)) + 2.5 * (noise(p / 6.0) - 0.5);
}

void fragment() {
	vec2 p = UV * size;
	float d = edge(p);
	float body = 1.0 - smoothstep(-1.0, 0.6, d);
	float grain = 0.55 * noise(p / 58.0) + 0.27 * noise(p / 13.0) + 0.18 * noise(p / 2.5);
	vec3 color = mix(dark, pale, smoothstep(0.2, 0.85, grain));
	// 左上から光が当たる厚み
	float slope = edge(p + vec2(1.5, 2.0)) - edge(p - vec2(1.5, 2.0));
	float rim = smoothstep(-9.0, -1.0, d);
	color *= 1.0 - 0.45 * rim * smoothstep(0.0, 4.0, slope);
	color += pale * 0.9 * rim * smoothstep(0.0, 4.0, -slope);
	// 波の線。彫った溝の下の縁だけが光る
	float side = min(p.y, size.y - p.y);
	float wave = side - 22.0 - 3.0 * sin(p.x / 11.0);
	float inside = smoothstep(34.0, 58.0, min(p.x, size.x - p.x));
	color = mix(color, dark * 0.45, 0.85 * inside * (1.0 - smoothstep(0.8, 2.2, abs(wave))));
	color = mix(color, salt, 0.30 * inside * (1.0 - smoothstep(0.4, 1.6, abs(wave + (p.y < size.y * 0.5 ? -2.2 : 2.2)))));
	// 欠けた所に残る塩
	color = mix(color, salt, 0.55 * smoothstep(-5.0, -1.5, d) * smoothstep(0.55, 0.8, noise(p / 9.0 + 40.0)));
	COLOR = vec4(color, alpha * body * COLOR.a);
}
