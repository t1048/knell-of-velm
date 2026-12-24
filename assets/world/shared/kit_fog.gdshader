shader_type spatial;
// 霧の壁 (fog_gate)。薄い幕 2 枚で、画面の同じ場所に重なるのは 2 回まで。光は受けない。
// 下ほど濃く、横へゆっくり流れる塊に、薄い縦の筋が混じる。真ん中が薄く、奥が見える (= 通れる)。
// part を上げると part_at のまわりに穴が開く (通り抜ける人のまわりだけ晴れる)。sealed を上げると濃くなる (戦いの間)。
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D kit_overlay : filter_linear_mipmap, repeat_enable;
uniform vec3 color : source_color = vec3(0.47, 0.56, 0.59);
uniform vec3 shade : source_color = vec3(0.16, 0.24, 0.28);
uniform float density : hint_range(0.0, 1.0) = 0.62;
uniform float sealed : hint_range(0.0, 1.0) = 0.0;
uniform float part : hint_range(0.0, 1.0) = 0.0;
uniform vec3 part_at = vec3(0.0, 1.0, 0.0);     // ワールドの位置
uniform float shift = 0.0;                      // 幕を横に並べるとき、口の真ん中からのずれ m。塊と、真ん中の薄い所を続ける

varying vec3 v_world;
varying float v_far;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_far = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z;
}

void fragment() {
	vec2 at = UV + vec2(shift, 0.0);
	float k = COLOR.r;                                        // 幕の番号 0・1
	float side = mix(1.0, -1.0, k);
	vec2 drift = vec2(TIME * 0.014 * side, TIME * 0.006);
	float bend = texture(kit_overlay, at * 0.045 + drift.yx).r - 0.5;                 // 塊の縁を巻く
	float cloud = 0.65 * texture(kit_overlay, at * vec2(0.080, 0.14) + drift + bend * 0.10 + k * 0.37).r
			+ 0.35 * texture(kit_overlay, at * vec2(0.19, 0.31) + drift * 1.9 - bend * 0.16 + k * 0.13).r;
	float strand = texture(kit_overlay, at * vec2(0.060, 0.012) + vec2(drift.x * 1.4 + k * 0.21 + bend * 0.05, 0.0)).r;
	float low = 1.0 - smoothstep(0.0, 3.6, at.y);                  // 下ほど濃い
	float clear_way = exp(-at.x * at.x / 0.8) * smoothstep(3.4, 1.2, at.y) * (1.0 - sealed);
	float a = density * (0.40 + 0.62 * low) + 0.62 * (cloud - 0.5) + 0.20 * (strand - 0.5);
	a = a * (1.0 - 0.45 * clear_way) + 0.35 * sealed;
	float gap = length(v_world - part_at) + (cloud - 0.5) * 0.5;
	a *= mix(1.0, smoothstep(0.55, 1.35, gap), part);
	a *= smoothstep(0.25, 1.4, v_far);                             // カメラが抜ける時
	ALBEDO = mix(shade, color, clamp(0.30 + 0.15 * strand + 0.30 * low + 0.70 * (cloud - 0.4), 0.0, 1.0));
	ALPHA = clamp(a, 0.03, 0.88);
}
