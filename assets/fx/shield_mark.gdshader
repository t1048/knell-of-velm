shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 盾の打痕。打った点から外へ走るひび。盾より大きく、背中側からも見える。

instance uniform float progress = 0.0;
uniform vec3 tint : source_color = vec3(0.75, 0.9, 1.0);
uniform float energy = 1.4;

float hash(float n) { return fract(sin(n * 91.17) * 43758.5453); }

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float d = length(at);
	float turn = (atan(at.y, at.x) / TAU + 0.5) * 9.0;
	float cell = floor(turn);
	float crack = smoothstep(0.10 * (1.0 - d), 0.0, abs(fract(turn) - 0.3 - 0.4 * hash(cell)) * d)
			* step(d, 0.35 + 0.4 * hash(cell + 7.0));
	ALBEDO = tint * energy;
	ALPHA = clamp(crack * 0.9, 0.0, 1.0) * (1.0 - progress) * (1.0 - progress);
}
