shader_type spatial;
// 遠景の影 (far_tower・far_town)。区域の霧を受けず、裾が自分の霞へ溶ける。色は区域の空と霧から選ぶ (README 7 章)。
// 頂点色 R = 明るさ (口の中は暗い)、G = 奥の列の霞。
render_mode unshaded, fog_disabled, shadows_disabled, cull_back;

uniform vec3 shade : source_color = vec3(0.070, 0.110, 0.137);   // 月の当たらない側
uniform vec3 lit : source_color = vec3(0.270, 0.360, 0.392);      // 月の当たる側
uniform vec3 haze : source_color = vec3(0.180, 0.263, 0.298);    // 裾が溶ける色。区域の霧の色と同じにする
uniform float haze_low = 0.0;           // ワールドの高さ m。ここから下は全部霞
uniform float haze_high = 30.0;         // ここから上は霞まない
uniform float air : hint_range(0.0, 1.0) = 0.10;   // 全体に掛かる霞
uniform vec3 moon = vec3(-0.48, 0.67, 0.57);      // 月のある向き

varying vec3 v_world;
varying vec3 v_normal;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_normal = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	float light = smoothstep(-0.15, 0.85, dot(normalize(v_normal), normalize(moon)));
	vec3 c = mix(shade, lit, light) * mix(0.55, 1.0, COLOR.r);
	float low = 1.0 - smoothstep(haze_low, haze_high, v_world.y);
	float h = 1.0 - (1.0 - low * low) * (1.0 - air) * (1.0 - COLOR.g * 0.8);
	ALBEDO = mix(c, haze, clamp(h, 0.0, 1.0));
}
