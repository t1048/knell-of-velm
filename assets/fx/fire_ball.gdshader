shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, skip_vertex_transform, fog_disabled;
// 飛ぶ火の玉の炎と尾。1 枚の板がカメラを向き、進む向きの後ろへ尾を引く。正面から来るときは丸い炎に見える。

instance uniform vec3 flight = vec3(0.0); // 進む速さ m/s
instance uniform float life = 1.0;
uniform float size = 0.3; // 炎の半径 m
uniform float tail = 0.11; // 速さの何秒ぶん尾を引くか
uniform vec3 core : source_color = vec3(1.0, 0.69, 0.44);
uniform vec3 body : source_color = vec3(1.0, 0.48, 0.15);
uniform vec3 tip : source_color = vec3(0.85, 0.2, 0.04);
uniform float energy = 1.6;
varying vec2 at;
varying float back;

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
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	vec2 pace = (VIEW_MATRIX * vec4(flight, 0.0)).xy;
	// 正面から来るときも、炎は上へなびく。
	pace = pace * tail + vec2(0.0, -0.16);
	float fast = length(pace);
	vec2 up = fast > 0.001 ? pace / fast : vec2(0.0, -1.0);
	vec2 side = vec2(up.y, -up.x);
	back = size + fast;
	at = vec2((UV.x * 2.0 - 1.0) * size, mix(size, -back, UV.y));
	VERTEX = center + vec3(side * at.x + up * at.y, 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float behind = clamp(-at.y / back, 0.0, 1.0);
	float n = noise(vec2(at.x * 9.0, at.y * 7.0 + TIME * 13.0) + 40.0);
	float x = at.x + (n - 0.5) * size * 1.3 * behind;
	float wide = size * 0.86 * (1.0 - pow(behind, 1.3));
	float d = at.y > 0.0 ? length(vec2(x, at.y)) / (size * 0.86) : abs(x) / max(wide, 0.01);
	d += (n - 0.5) * 0.35;
	float heat = 1.0 - d - behind * 0.75;
	vec3 color = mix(tip, body, smoothstep(-0.6, -0.1, heat));
	color = mix(color, core, smoothstep(0.1, 0.4, heat));
	ALBEDO = color * energy;
	ALPHA = (1.0 - smoothstep(0.7, 1.0, d)) * (1.0 - behind * behind) * life * smoothstep(0.3, 0.9, -VERTEX.z);
}
