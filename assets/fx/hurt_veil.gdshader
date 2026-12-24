shader_type canvas_item;
// 食らった瞬間に、画面の縁へ濡れた闇がにじむ。明るく光らせず、中央（敵の動き）は隠さない。

uniform float level : hint_range(0.0, 1.0) = 0.0;
uniform vec3 tint : source_color = vec3(0.01, 0.03, 0.09);

void fragment() {
	vec2 at = abs(UV * 2.0 - 1.0);
	float edge = length(pow(at, vec2(2.4)));
	COLOR = vec4(tint, smoothstep(0.45, 1.15, edge) * level);
}
