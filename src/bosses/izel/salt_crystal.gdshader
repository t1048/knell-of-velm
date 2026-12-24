shader_type spatial;
render_mode cull_back;
// 塩の結晶（イゼルの塩柱と塩片。形は salt_look.gd）。頂点色 r = 根元 0 → 先 1、g = 面ごとの明るさ。
// age が 0 以上なら、MultiMesh の 1 本ずつが INSTANCE_CUSTOM.x 秒に床から突き出て、stand 秒の後に沈む。負なら、そのままの形で出る。

uniform float age = -1.0;
uniform float rise = 0.07;
uniform float stand = 0.4;
uniform float sink = 0.25;
uniform float shine = 0.05; // 暗い所でも白く読めるだけの、自分の明るさ
uniform vec3 salt : source_color = vec3(0.788, 0.820, 0.808);
uniform vec3 shade : source_color = vec3(0.42, 0.49, 0.51);

varying float fresh;

void vertex() {
	fresh = 0.0;
	if (age >= 0.0) {
		float time = age - INSTANCE_CUSTOM.x;
		float up = clamp(time / rise, 0.0, 1.0);
		up = 1.0 - (1.0 - up) * (1.0 - up);
		float down = clamp((time - rise - stand) / sink, 0.0, 1.0);
		VERTEX.y -= 1.15 * (1.0 - up + down * down);
		VERTEX *= step(0.0, time) * step(down, 0.999);
		fresh = exp(-max(time - rise, 0.0) * 9.0);
	}
}

void fragment() {
	float tip = COLOR.r;
	vec3 color = mix(shade, salt, smoothstep(0.0, 0.55, tip)) * (0.78 + 0.34 * COLOR.g);
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
	ALBEDO = color;
	ROUGHNESS = 0.42;
	SPECULAR = 0.55;
	EMISSION = salt * (shine * (0.4 + tip + rim) + fresh * 0.35 * tip);
}
