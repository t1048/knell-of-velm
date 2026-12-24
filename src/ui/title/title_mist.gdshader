shader_type spatial;
// 海の上を流れる霧の板。端と上へ向かって消える。
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 color : source_color = vec3(0.25, 0.337, 0.369);
uniform float strength = 0.5;
uniform float speed = 0.01;
uniform float seed = 0.0;
uniform float evenness : hint_range(0.0, 1.0) = 0.0;   // むらの無さ

// 整数で混ぜる。sin を使う形は、計算の順が変わると値がずれ、マス目の境が四角く見える。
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
	vec2 p = vec2(UV.x * 7.0 + seed + TIME * speed * 7.0, UV.y * 2.2);
	float n = noise(p) * 0.6 + noise(p * 2.3 + 5.0) * 0.4;
	float edge = smoothstep(0.0, 0.25, UV.x) * smoothstep(1.0, 0.75, UV.x);
	float low = smoothstep(0.0, 0.75, UV.y) * smoothstep(1.0, 0.86, UV.y);
	ALBEDO = color;
	ALPHA = strength * edge * low * mix(smoothstep(0.25, 0.85, n), 1.0, evenness);
}
