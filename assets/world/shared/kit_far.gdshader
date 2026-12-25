shader_type spatial;
// 遠景の大鐘楼・街・岸 (far_tower_a・far_town)。区域の霧と光を受けず、月の側と影の側の色を自分で持つ。裾は自分の霞へ溶ける。
// 色は区域の空と霧から選ぶ (README 7 章)。石積みの段・目地・汚れは kit_far_stone.gdshaderinc。
render_mode unshaded, fog_disabled, shadows_disabled, cull_back;

#include "res://assets/world/shared/kit_far_stone.gdshaderinc"

uniform vec3 shade : source_color = vec3(0.070, 0.110, 0.137);   // 月の当たらない側
uniform vec3 lit : source_color = vec3(0.270, 0.360, 0.392);      // 月の当たる側
uniform vec3 haze : source_color = vec3(0.180, 0.263, 0.298);    // 裾が溶ける色。区域の霧の色と同じにする
uniform float haze_low = 0.0;           // ワールドの高さ m。ここから下は全部霞
uniform float haze_high = 30.0;         // ここから上は霞まない
uniform float air : hint_range(0.0, 1.0) = 0.10;   // 全体に掛かる霞
uniform vec3 moon = vec3(-0.48, 0.67, 0.57);      // 月のある向き
uniform float contrast = 0.80;           // 石の明暗の強さ。1 で画像のまま

const vec3 STONE = vec3(0.140, 0.159, 0.165);     // 切石の画像の平均。lit と shade は、この色の石の明るさ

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
	float light = smoothstep(-0.10, 0.90, dot(n, normalize(moon)));
	float strata = v_kind.x > 1.5 && v_kind.x < 2.5 ? 2.0 : 1.0;      // 崖は目地が無いので、地層の濃淡を強める
	vec3 tone = pow(s.mean / STONE, vec3(contrast)) * pow(max(s.color / s.mean, vec3(0.05)), vec3(contrast * strata));
	vec3 c = mix(shade, lit, light) * tone * mix(0.22, 1.0, COLOR.r);
	float low = 1.0 - smoothstep(haze_low, haze_high, v_world.y);
	float h = 1.0 - (1.0 - low * low) * (1.0 - air) * (1.0 - COLOR.g * 0.8);
	ALBEDO = mix(c, haze, clamp(h, 0.0, 1.0));
}
