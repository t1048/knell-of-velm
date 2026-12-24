shader_type spatial;
// 浅瀬と波打ちぎわ。深いほど濃く、寄せる波の縁に泡の筋が出る。深い側では海と同じ色・濃さになり、継ぎ目が見えない。
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled, specular_disabled;
#include "res://src/world/shaders/water.gdshaderinc"

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_depth = UV2.x;
}

void fragment() {
	float far = clamp(length(VERTEX) / 130.0, 0.0, 1.0);
	vec3 normal = water_normal(far);
	vec3 view = normalize(CAMERA_POSITION_WORLD - v_world);
	float depth = wash(v_world.xz);
	float facing = clamp(dot(view, normal), 0.0, 1.0);
	float mist = pow(1.0 - facing, 4.0);                                 // 浅い角度ほど、底が見えない
	float body = smoothstep(0.0, 0.10, depth) * mix(0.30, 1.0, smoothstep(0.05, 0.85, depth));
	body = max(body, mist * 0.75 * smoothstep(0.0, 0.10, depth));

	vec4 spots = texture(overlay, v_world.xz / 3.1 + vec2(0.010, 0.006) * TIME);
	vec4 fine = texture(overlay, v_world.xz / 1.3 - vec2(0.006, 0.012) * TIME);
	float lace = smoothstep(0.42, 0.95, spots.b * 0.55 + fine.g * 0.45);
	float edge = smoothstep(0.0, 0.015, depth) * smoothstep(0.075, 0.020, depth);        // 波の先の泡
	float trail = smoothstep(0.24, 0.10, depth) * smoothstep(0.02, 0.10, depth) * lace;  // 引いた後に残る泡
	float white = clamp(edge * (0.45 + 0.75 * lace) + trail * 0.42, 0.0, 1.0);

	NORMAL = normalize((VIEW_MATRIX * vec4(normal, 0.0)).xyz);
	ALBEDO = mix(mix(shoal, deep, smoothstep(0.2, 1.6, depth)), foam, white);
	EMISSION = moon_path(normal, view, far) * smoothstep(0.02, 0.12, depth) * (1.0 - white);
	ROUGHNESS = mix(0.14, 0.7, white);
	SPECULAR = mix(0.55, 0.2, white);
	ALPHA = clamp(max(body, white * 0.85), 0.0, 1.0);
}
