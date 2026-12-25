shader_type spatial;
// 遠景のうち、歩く所のすぐそばに立つ物 (鎖の塔)。周りの石壁 (kit.gdshader) と同じ月・環境光・影を受け、同じ色と粗さで描く。
// 霧は区域の霧でなく、同じ色で、もっと遠くまで見える霞を自分で掛ける (浜からも目印に見えるように)。
render_mode fog_disabled, cull_back;

#include "res://assets/world/shared/kit_far_stone.gdshaderinc"

uniform vec3 haze : source_color = vec3(0.180, 0.263, 0.298);    // 区域の霧の色と同じにする
uniform float haze_begin = 18.0;        // カメラからの距離 m
uniform float haze_end = 170.0;
uniform float haze_most : hint_range(0.0, 1.0) = 0.82;
uniform float cloud_shade : hint_range(0.0, 1.0) = 0.5;    // 流れる雲の影。区域の kit と同じ値にする
uniform float stone_tone = 1.0;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_normal = normalize(mat3(MODEL_MATRIX) * NORMAL);
	vec3 side = cross(vec3(0.0, 1.0, 0.0), NORMAL);
	v_side = mat3(MODEL_MATRIX) * (dot(side, side) > 0.0025 ? side : vec3(1.0, 0.0, 0.0));
	v_kind = UV2;
}

void fragment() {
	Stone s = read_stone(UV, v_kind, COLOR);
	vec3 n = normalize(v_normal);
	vec3 side = normalize(v_side);
	n = normalize(n + side * s.lean.x + cross(n, side) * s.lean.y);
	vec4 sky = texture(kit_overlay, v_world.xz / 96.0 + vec2(0.0042, 0.0026) * TIME);
	float cloud = 1.0 - cloud_shade * smoothstep(0.42, 0.72, sky.r * 0.8 + sky.b * 0.2);
	float h = haze_most * pow(clamp((-VERTEX.z - haze_begin) / (haze_end - haze_begin), 0.0, 1.0), 1.4);
	ALBEDO = s.color * stone_tone * cloud * mix(0.22, 1.0, COLOR.r) * (1.0 - h);
	EMISSION = haze * h;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	bool iron = v_kind.x > 6.5 && v_kind.x < 7.5;
	ROUGHNESS = s.rough;
	METALLIC = iron ? 0.5 * (1.0 - s.white) : 0.0;
	SPECULAR = 0.40 * (1.0 - h);
	AO = mix(0.25, 1.0, COLOR.r);
	AO_LIGHT_AFFECT = 0.25;
}
