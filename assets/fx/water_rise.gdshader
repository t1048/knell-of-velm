shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// 澄み水が効いた瞬間。足もとから胸の上へ、水の輪が 1 度だけ昇る。形は高さ 1・半径 0.5 の筒（FxEffect が progress を動かす）。
// 明るいのは先頭の線だけ。下に残る水は薄く、向こうの敵を隠さない。

instance uniform float progress = 0.0; // 0〜1
uniform vec3 tint : source_color = vec3(0.663, 0.894, 0.941);
uniform vec3 deep : source_color = vec3(0.26, 0.6, 0.78);
uniform float energy = 1.1;
uniform float opacity : hint_range(0.0, 1.0) = 0.6;
varying float up;

void vertex() {
	up = VERTEX.y + 0.5;
	VERTEX.xz *= mix(1.2, 0.86, up);
}

void fragment() {
	float turn = UV.x * TAU;
	float front = 1.12 * (1.0 - pow(1.0 - progress, 1.8));
	float sway = 0.012 * sin(turn * 2.0 + TIME * 4.0) + 0.008 * sin(turn * 5.0 - TIME * 6.0);
	float behind = front + sway - up;
	float line = exp(-pow(behind / 0.018, 2.0)) + 0.3 * exp(-pow((behind - 0.1) / 0.014, 2.0));
	// 昇った後に、筋になって垂れる水。
	float streak = 0.5 + 0.5 * sin(turn * 11.0 + 2.0 * sin(turn * 4.0));
	float veil = step(0.0, behind) * exp(-behind * 4.5) * (0.12 + 0.3 * streak * streak);
	float light = clamp(line * 0.9 + veil, 0.0, 1.0);
	ALBEDO = mix(deep, tint, clamp(line + 0.3, 0.0, 1.0)) * energy;
	ALPHA = light * opacity * (1.0 - progress * progress) * smoothstep(0.0, 0.06, up) * smoothstep(0.4, 1.3, -VERTEX.z);
}
