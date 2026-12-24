shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform, fog_disabled;
// 火だまりの炎。1 枚の板が炎 1 つで、縦に立ったままカメラを向く。面の形は FirePool が作る。
// VERTEX = 炎の根もと、UV = 板の中の位置（y は 0 が根もと）、UV2 = 幅と高さ m、COLOR.r = 中心からの遠さ、COLOR.g = 種。

uniform vec3 core : source_color = vec3(1.0, 0.69, 0.44);
uniform vec3 body : source_color = vec3(1.0, 0.48, 0.15);
uniform vec3 tip : source_color = vec3(0.85, 0.2, 0.04);
uniform float energy = 1.5;
instance uniform float spread = 1.0; // どこまで燃え広がったか 0〜1
instance uniform float life = 1.0; // 火の勢い 0〜1
varying float seed;
varying float grown;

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

void vertex() {
	seed = COLOR.g * 37.0;
	grown = smoothstep(COLOR.r - 0.12, COLOR.r + 0.1, spread * 1.12) * life;
	float beat = 0.8 + 0.2 * sin(TIME * (5.0 + COLOR.g * 4.0) + seed);
	vec3 foot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 toward = INV_VIEW_MATRIX[3].xyz - foot;
	vec3 side = normalize(vec3(toward.z, 0.0, -toward.x) + vec3(0.0001, 0.0, 0.0));
	float tall = UV2.y * beat * grown;
	vec3 at = foot + side * (UV.x - 0.5) * UV2.x * mix(0.6, 1.0, grown) + vec3(0.0, UV.y * tall - 0.04, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float x = UV.x * 2.0 - 1.0;
	float y = UV.y;
	float n = noise(vec2(x * 1.7 + seed, y * 2.6 - TIME * 2.4 + seed));
	float m = noise(vec2(x * 3.6 - seed, y * 5.0 - TIME * 3.7));
	x += (n - 0.5) * 0.9 * y;
	float wide = pow(1.0 - y, 0.75) * (0.55 + 0.45 * smoothstep(0.0, 0.2, y));
	float d = abs(x) / max(wide, 0.02) + (m - 0.45) * 0.55 * y;
	float shape = 1.0 - smoothstep(0.78, 0.95, d);
	// 3 色の段。中ほどが明るく、先へ向かって暗い赤になる。
	float heat = (1.0 - d) * 1.1 + (0.45 - y) * 0.9;
	vec3 color = mix(tip, body, smoothstep(-0.05, 0.12, heat));
	color = mix(color, core, smoothstep(0.5, 0.68, heat));
	ALBEDO = color * energy;
	ALPHA = shape * smoothstep(0.0, 0.06, y) * smoothstep(0.02, 0.3, grown) * 0.92 * smoothstep(0.5, 1.4, -VERTEX.z);
}
