shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_premul_alpha;
// 火だまりの床: 燃える油と、消えた後の焦げ。面の形は FirePool が床に沿って作る。UV = 中心からの位置（円の端で長さ 1）、COLOR.r = その向きの端までの割合。

uniform vec3 hot : source_color = vec3(1.0, 0.3, 0.05);
uniform float energy = 0.62;
instance uniform float spread = 1.0;
instance uniform float life = 1.0;
instance uniform float scorch = 0.0; // 焦げの濃さ 0〜1

float hash(vec2 p) {
	uint h = uint(int(p.x)) * 1597334677u ^ uint(int(p.y)) * 3812015801u;
	h = (h ^ (h >> 15u)) * 2246822519u;
	return float((h ^ (h >> 13u)) & 0xffffu) / 65535.0;
}
float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 p = UV * 4.0 + 20.0;
	float n = noise(p) * 0.65 + noise(p * 2.7) * 0.35;
	float reach = COLOR.r + (n - 0.5) * 0.22;
	float inside = 1.0 - smoothstep(spread - 0.1, spread, reach);
	float rim = smoothstep(spread - 0.24, spread - 0.07, reach) * inside;
	float flow = noise(p * 1.6 + vec2(TIME * 0.6, -TIME * 0.45)) * 0.6 + noise(p * 3.1 - vec2(TIME * 0.9)) * 0.4;
	float glow = clamp(smoothstep(0.42, 0.8, flow) * 0.7 + rim * 0.75, 0.0, 1.0) * inside * life;
	float dark = inside * (0.35 + 0.4 * n) * max(scorch, life * 0.8);
	ALBEDO = hot * energy * glow;
	ALPHA = clamp(dark + glow * 0.5, 0.0, 1.0);
}
