shader_type spatial;
// 沖の海。不透明な 1 枚の面。
render_mode cull_back, shadows_disabled, specular_disabled;
#include "res://src/world/shaders/water.gdshaderinc"

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_depth = UV2.x;
}

void fragment() {
	float far = clamp(length(VERTEX) / 130.0, 0.0, 1.0);
	vec3 normal = water_normal(far);
	vec3 view = normalize(CAMERA_POSITION_WORLD - v_world);
	NORMAL = normalize((VIEW_MATRIX * vec4(normal, 0.0)).xyz);
	ALBEDO = mix(shoal, deep, smoothstep(0.2, 1.6, v_depth));
	EMISSION = moon_path(normal, view, far);
	ROUGHNESS = 0.16;
	SPECULAR = 0.55;
}
