shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// 沈王の輪の前触れ（toll_floor.gd）。床の塩が音に震えて、輪の縞に寄り、危険の赤橙に染まる。板の UV は中心から m。
// 中の色は中心から広がり、輪が出る時に radius へ着く（fill 0→1）。輪が通った所は冷める（swept m まで）。
// everywhere が 0 なら、輪は radius で終わる（端の線が出る）。1 なら一面へ行く。端の線は無く、縞が外へ走る。

uniform float radius = 5.0;
uniform float limit = 15.0; // 部屋の縁 m。これより外は描かない
uniform float everywhere = 0.0;
uniform float fill = 0.0;
uniform float swept = -1.0;
uniform float life : hint_range(0.0, 1.0) = 0.0;
uniform vec3 tint : source_color = vec3(1.0, 0.294, 0.122);
uniform float energy = 0.95; // 上げすぎると、画面の明るさの処理で桃色に抜ける

varying vec2 v_world;

uint mix_bits(uvec2 p) {
	uint h = p.x * 1664525u + p.y * 1013904223u;
	h ^= h >> 16u; h *= 2246822519u; h ^= h >> 13u; h *= 3266489917u; h ^= h >> 16u;
	return h;
}
float cell(vec2 p) { return float(mix_bits(uvec2(ivec2(p) + 4096))) / 4294967295.0; }
float cloud(vec2 p) {
	vec2 base = floor(p);
	vec2 share = fract(p);
	share = share * share * (3.0 - 2.0 * share);
	return mix(mix(cell(base), cell(base + vec2(1.0, 0.0)), share.x), mix(cell(base + vec2(0.0, 1.0)), cell(base + vec2(1.0, 1.0)), share.x), share.y);
}
// 1 ごとに 1 本の線。wide は線の片側の太さ（間隔に対する割合）。
float stripe(float at, float wide) { return 1.0 - smoothstep(wide * 0.35, wide, abs(fract(at) - 0.5)); }

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float far = length(UV);
	float grain = 0.35 + 0.65 * smoothstep(0.30, 0.62, cloud(v_world * 11.0));
	float bent = far + 0.16 * (cloud(v_world * 1.7) - 0.5);
	float front = fill * radius;
	float hot = 1.0 - smoothstep(front - 0.5, front, far);
	float flare = exp(-pow((far - front) / 0.22, 2.0)) * step(0.01, fill) * step(fill, 0.999);
	float rib = stripe(bent / 0.62, 0.34) * grain;
	float body = ((0.13 + 0.80 * rib) * mix(0.30, 1.0, hot) + flare * 0.55) * (1.0 - smoothstep(radius - 0.06, radius, far));
	float edge = exp(-pow((far - radius + 0.06) / 0.055, 2.0)) * (1.0 - everywhere);
	// 一面へ行く輪: 縞が中心から外へ走り、輪が出る前に部屋の端まで届く。
	float run = stripe(bent / 2.3 - fill * 3.0, 0.15) * grain;
	float shown = 1.0 - smoothstep(fill * limit * 1.35 - 2.5, fill * limit * 1.35, far);
	float away = run * shown * mix(0.62, 0.34, far / limit) * smoothstep(radius - 0.3, radius + 0.3, far) * everywhere;
	float light = max(max(body, edge), away) * (1.0 - 0.85 * smoothstep(0.0, 0.4, swept - far));
	ALBEDO = tint * energy * (0.6 + 0.55 * max(rib * hot, edge));
	ALPHA = clamp(light, 0.0, 0.95) * life * (1.0 - smoothstep(limit - 0.3, limit, far));
}
