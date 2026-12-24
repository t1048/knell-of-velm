shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// 塩柱が出る前に床を走るひび（salt_spikes.gd）。UV.x = 列の始まりからの距離 m、UV.y = 帯の幅の中の位置 -1〜1。
// UV2.x = 0 ひび（暗い割れ目と、両側に吹いた塩）、1 = 列の幅に薄く吹いた塩の粉。reach まで見える。塩の白で、暖色にはしない（盾で防げる技）。

uniform float reach = 0.0;
uniform float life : hint_range(0.0, 1.0) = 1.0;
uniform vec3 salt : source_color = vec3(0.80, 0.87, 0.88);
uniform vec3 dark : source_color = vec3(0.03, 0.06, 0.08);

uint mix_bits(uvec2 p) {
	uint h = p.x * 1664525u + p.y * 1013904223u;
	h ^= h >> 16u; h *= 2246822519u; h ^= h >> 13u; h *= 3266489917u; h ^= h >> 16u;
	return h;
}
float cell(vec2 p) { return float(mix_bits(uvec2(ivec2(floor(p)) + 4096))) / 4294967295.0; }

void fragment() {
	float shown = smoothstep(reach, reach - 0.35, UV.x);
	float side = abs(UV.y);
	if (UV2.x < 0.5) {
		float core = 1.0 - smoothstep(0.16, 0.34, side);
		ALBEDO = mix(salt * 1.15, dark, core);
		ALPHA = (1.0 - smoothstep(0.7, 1.0, side)) * shown * life;
	} else {
		float grain = cell(vec2(UV.x * 34.0, UV.y * 11.0));
		float head = exp(-max(reach - UV.x, 0.0) * 1.6); // 先頭ほど濃い
		ALBEDO = salt;
		ALPHA = (0.10 + 0.22 * step(0.72, grain) + 0.25 * head) * (1.0 - smoothstep(0.55, 1.0, side)) * shown * life;
	}
}
