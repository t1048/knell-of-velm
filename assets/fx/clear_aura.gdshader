shader_type spatial;
// 清鐘の間、体と剣に重ねる青白い光（PlayerVisual.set_aura）。輪郭だけを光らせ、元の色と形を残す。
// 剣（blade > 0）は面にも光が乗り、響きが根もとから刃先へ走る。
render_mode unshaded, blend_add, shadows_disabled, depth_draw_never, fog_disabled;

uniform vec3 tint : source_color = vec3(0.373, 0.722, 1.0); // 響きの青
uniform float level = 0.0;
uniform float energy = 0.55;
uniform float blade = 0.0;

varying float along; // 武器の原点は握り、+Y が刃先

void vertex() {
	along = VERTEX.y;
	VERTEX += NORMAL * 0.0015;
}

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.6);
	float run = fract(along * 0.8 - TIME * 0.9);
	float wave = exp(-pow((run - 0.5) * 6.0, 2.0));
	float light = rim * energy + blade * smoothstep(0.05, 0.2, along) * (0.30 + 0.55 * wave);
	ALBEDO = tint;
	ALPHA = clamp(light * level, 0.0, 1.0);
}
