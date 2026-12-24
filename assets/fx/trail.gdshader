shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 武器の軌跡。UV.x = 古さ（0 = 今）、UV.y = 刃の根もとから先（1 = 刃先）。

uniform vec3 tint : source_color = vec3(0.68, 0.86, 0.95);
uniform float energy = 1.0;
uniform float opacity : hint_range(0.0, 1.0) = 0.32;

void fragment() {
	float edge = smoothstep(0.0, 0.85, UV.y) * (1.0 - smoothstep(0.97, 1.0, UV.y) * 0.5);
	float left = 1.0 - UV.x;
	ALBEDO = tint * energy;
	ALPHA = opacity * edge * edge * edge * left * left;
}
