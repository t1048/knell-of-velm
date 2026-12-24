shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// 塩の輪の前触れ（salt_floor.gd）。床に吹いた塩だけが、危険の赤橙に染まる。板の UV は中心から m。
// 端の線は始めから出る。中の色は中心から広がり、判定の始まりに端へ着く（fill 0→1）。輪が通った所は冷める（swept m まで）。
// reach は、柱や壁の陰。向きごとに、そこまでしか輪が届かない m。

const int WAYS = 72;

uniform float radius = 5.5;
uniform float fill = 0.0;
uniform float swept = -1.0;
uniform float life : hint_range(0.0, 1.0) = 0.0;
uniform float reach[72];
uniform vec3 tint : source_color = vec3(1.0, 0.294, 0.122);
uniform float energy = 0.95; // 上げすぎると、画面の明るさの処理で桃色に抜ける

uint mix_bits(uvec3 p) {
	uint h = p.x * 1664525u + p.y * 1013904223u + p.z * 747796405u;
	h ^= h >> 16u; h *= 2246822519u; h ^= h >> 13u; h *= 3266489917u; h ^= h >> 16u;
	return h;
}
float cell(vec2 p, uint kind) { return float(mix_bits(uvec3(uvec2(ivec2(p) + 4096), kind))) / 4294967295.0; }

// 塩が乾いてできる、多角形のひだ。x = ひだの線までの近さ、y = 区切りごとの乱数。
vec2 crust(vec2 at) {
	vec2 base = floor(at);
	float first = 8.0;
	float second = 8.0;
	float id = 0.0;
	for (int x = -1; x <= 1; x++) {
		for (int y = -1; y <= 1; y++) {
			vec2 corner = base + vec2(float(x), float(y));
			vec2 point = corner + 0.15 + 0.7 * vec2(cell(corner, 1u), cell(corner, 2u));
			float away = distance(at, point);
			if (away < first) {
				second = first;
				first = away;
				id = cell(corner, 3u);
			} else if (away < second) {
				second = away;
			}
		}
	}
	return vec2(second - first, id);
}

void fragment() {
	float far = length(UV);
	float turn = (atan(UV.y, UV.x) / TAU + 0.5) * float(WAYS);
	float limit = reach[int(floor(turn)) % WAYS];
	vec2 fold = crust(UV * 1.9);
	vec2 fine = crust(UV * 7.0);
	float ridge = 1.0 - smoothstep(0.03, 0.16, fold.x);
	float grain = (1.0 - smoothstep(0.02, 0.2, fine.x)) * step(0.45, fine.y);
	float front = fill * radius;
	float hot = 1.0 - smoothstep(front - 0.5, front, far);
	float flare = exp(-pow((far - front) / 0.22, 2.0)) * step(0.01, fill) * step(fill, 0.999);
	float body = (0.15 + 0.80 * ridge + 0.38 * grain) * mix(0.28, 1.0, hot) + flare * (0.35 + 0.5 * ridge);
	body *= 1.0 - 0.8 * smoothstep(0.0, 0.3, swept - far);
	float edge = exp(-pow((far - radius + 0.06) / 0.055, 2.0));
	float inside = 1.0 - smoothstep(radius - 0.02, radius + 0.02, far);
	ALBEDO = tint * energy * (0.55 + 0.60 * max(ridge * hot, edge));
	ALPHA = clamp(max(body * inside, edge), 0.0, 0.95) * life * (1.0 - smoothstep(limit - 0.1, limit, far));
}
