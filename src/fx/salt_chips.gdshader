shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// 飛び散る塩のかけら（salt_chips.gd）。MultiMesh の 1 個ずつを、時刻だけから動かす。
// INSTANCE_CUSTOM: x = 出る秒、y = 消えるまでの秒、z = 大きさ m、w = 乱数 0〜1。向きの -Z へ押し出される。

uniform float age = 0.0;
uniform vec2 lift = vec2(1.2, 4.0); // 上への速さ m/s
uniform float push = 1.5; // -Z への速さ m/s
uniform float scatter = 1.2; // 横へ散る速さ m/s
uniform float gravity = 11.0;
uniform float ground = 0.02; // 床のワールドの高さ m。これより下へは落ちない
uniform vec3 salt : source_color = vec3(0.788, 0.820, 0.808);

varying flat float tone;

float pick(float seed, float salted) {
	uint h = uint(seed * 65535.0) * 747796405u + uint(salted) * 2891336453u;
	h ^= h >> 16u; h *= 2246822519u; h ^= h >> 13u; h *= 3266489917u; h ^= h >> 16u;
	return float(h) / 4294967295.0;
}

void vertex() {
	float time = age - INSTANCE_CUSTOM.x;
	float life = INSTANCE_CUSTOM.y;
	float seed = INSTANCE_CUSTOM.w;
	vec3 speed = vec3((pick(seed, 1.0) - 0.5) * 2.0 * scatter, mix(lift.x, lift.y, pick(seed, 2.0)),
			-push * (0.4 + 0.9 * pick(seed, 3.0)) + (pick(seed, 4.0) - 0.5) * scatter);
	float turn = time * mix(5.0, 14.0, pick(seed, 5.0));
	float tilt = pick(seed, 6.0) * 6.28;
	mat3 spin = mat3(vec3(cos(turn), sin(turn), 0.0), vec3(-sin(turn), cos(turn), 0.0), vec3(0.0, 0.0, 1.0))
			* mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, cos(tilt), sin(tilt)), vec3(0.0, -sin(tilt), cos(tilt)));
	float size = INSTANCE_CUSTOM.z * step(0.0, time) * (1.0 - smoothstep(life * 0.7, life, time));
	float gone = (1.0 - exp(-1.4 * max(time, 0.0))) / 1.4;
	vec3 at = vec3(speed.x * gone, speed.y * time - 0.5 * gravity * time * time, speed.z * gone);
	at.y = max(at.y, ground - MODEL_MATRIX[3].y);
	VERTEX = spin * VERTEX * size + at;
	NORMAL = spin * NORMAL;
	tone = 0.75 + 0.4 * pick(seed, 7.0);
}

void fragment() {
	ALBEDO = salt * tone;
	ROUGHNESS = 0.6;
	EMISSION = salt * 0.04;
}
