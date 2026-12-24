shader_type spatial;
// 広がる輪（src/fx/ring_wave.gd）。UV.x = 輪に沿った位置 0〜1、UV.y = 近い辺から遠い辺への割合。
// UV2.x = 0 は先頭に立つ幕（下が明るい）、1 は後ろの床に残る光（先頭の線と、遅れて続く 2 本の線）。
// COLOR.r = 扇の端の薄れ、COLOR.a = 残り。面は薄く、線だけを明るくして、向こうの敵を隠さない。
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;

uniform vec3 tint : source_color = vec3(0.373, 0.722, 1.0);
uniform float energy = 1.5;
uniform float width = 7.0; // 広がり切ったときの、輪に沿った長さ m

float line(float at, float where, float wide) {
	float off = (at - where) / wide;
	return exp(-off * off);
}

void fragment() {
	float along = UV.x * width;
	float light;
	if (UV2.x < 0.5) {
		// 鳴っている鐘の縁のように、細かい縦の節が立つ。
		float ripple = 0.62 + 0.38 * sin(along * 9.0) * sin(along * 3.7 + TIME * 26.0);
		float up = 1.0 - UV.y;
		light = 0.95 * exp(-UV.y * 14.0) + 0.42 * up * up * ripple;
	} else {
		float left = 1.0 - UV.y;
		light = 0.95 * exp(-UV.y * 11.0) + 0.42 * line(UV.y, 0.36, 0.035) + 0.22 * line(UV.y, 0.68, 0.03) + 0.16 * left * left;
	}
	ALBEDO = tint * energy;
	ALPHA = clamp(light, 0.0, 1.0) * COLOR.r * COLOR.a;
}
