shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 水面を広がる輪。板は 2 m 四方で、大きさはノードの倍率で決める。progress が 0→1 で広がって消える。

instance uniform float progress = 0.0;
uniform vec3 tint : source_color = vec3(0.62, 0.74, 0.77);
uniform float opacity : hint_range(0.0, 1.0) = 0.42;

varying float size;

void vertex() {
	size = length(MODEL_MATRIX[0].xyz);
}

float ring(float d, float late, float wide) {
	float t = clamp((progress - late) / (1.0 - late), 0.0, 1.0);
	float at = 0.94 * (1.0 - pow(1.0 - t, 2.2));
	float off = (d - at) / wide;
	return exp(-off * off) * step(late, progress) * (1.0 - t) * smoothstep(0.0, 0.08, t);
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float d = length(at);
	float turn = atan(at.y, at.x);
	d += (0.012 * sin(turn * 5.0 + size) + 0.006 * sin(turn * 11.0)) / max(size, 1.0);
	float wide = clamp(0.045 / size, 0.006, 0.05); // 線の太さは、輪の大きさによらず 5 cm ほど
	float light = ring(d, 0.0, wide) + 0.55 * ring(d, 0.14, wide * 0.8) + 0.3 * ring(d, 0.28, wide * 0.7);
	ALBEDO = tint;
	ALPHA = clamp(light, 0.0, 1.0) * opacity * (1.0 - smoothstep(0.92, 1.0, d));
}
