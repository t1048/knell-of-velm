shader_type spatial;
// 題の画面の海。法線の画像を 2 回重ねて流し（art.md 4 章の水）、塔の根元から 4.8 秒ごとに波紋を 1 つ広げる。
render_mode cull_back, shadows_disabled;

uniform sampler2D waves : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 deep : source_color = vec3(0.055, 0.125, 0.149);
uniform vec3 ring_color : source_color = vec3(0.663, 0.894, 0.941);
uniform vec2 center = vec2(0.0);     // 波紋の中心。ワールドの x と z
uniform float inner = 20.0;          // 波紋の始まりと終わりの半径 m
uniform float outer = 225.0;
uniform float period = 4.8;

varying vec3 v_world;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = v_world.xz;
	vec3 a = texture(waves, at / 7.0 + vec2(0.02, 0.007) * TIME).xyz * 2.0 - 1.0;
	vec3 b = texture(waves, at.yx / 17.0 - vec2(0.013, 0.004) * TIME).xyz * 2.0 - 1.0;
	float far = clamp(length(VERTEX) / 120.0, 0.0, 1.0);
	vec2 tilt = (a.xy + b.xy) * mix(0.22, 0.06, far);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(tilt.x, 1.0, tilt.y)), 0.0)).xyz);
	float t = fract(TIME / period);
	float r = distance(at, center) + (a.x + b.y) * 0.8;
	float edge = mix(inner, outer, sqrt(t));
	float band = smoothstep(4.0, 0.0, abs(r - edge)) + 0.45 * smoothstep(3.0, 0.0, abs(r - edge + 12.0));
	ALBEDO = deep;
	EMISSION = ring_color * band * 0.34 * pow(1.0 - t, 1.1) * smoothstep(0.0, 0.06, t);
	ROUGHNESS = 0.16;
	SPECULAR = 0.6;
}
