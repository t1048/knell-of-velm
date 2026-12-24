shader_type particles;
// 一度に散る粒（火花・飛沫・塩の粉・砂ぼこり）の動き。ノードの +Y へ向けて散る。ノードを大きくすると、速さと広がりが増え、粒は少しだけ大きくなる。
// 一部の粒を、ゆっくり広がる大きな煙（puff）にできる。

uniform vec2 speed = vec2(2.0, 5.0); // m/s 最小・最大
uniform float spread : hint_range(0.0, 180.0) = 45.0; // +Y からの片側の度
uniform float radius = 0.05; // 出る範囲 m
uniform float gravity = 9.8;
uniform float drag = 1.0; // 1 秒あたりの遅くなる強さ
uniform vec2 life = vec2(0.3, 0.5); // 秒。Particles の lifetime 以下にする
uniform vec2 size = vec2(0.02, 0.05); // m
uniform float grow = 0.0; // 消えるまでに大きくなる割合
uniform float puff_share : hint_range(0.0, 1.0) = 0.0; // 煙にする粒の割合
uniform vec2 puff_size = vec2(0.2, 0.4);
uniform float puff_speed = 0.35; // 煙の速さの、粒に対する割合
uniform float puff_gravity = 0.08; // 煙に効く重力の割合

float rand(inout uint state) {
	state = state * 747796405u + 2891336453u;
	uint word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
	return float((word >> 22u) ^ word) / 4294967295.0;
}

void start() {
	uint state = (NUMBER + 1u) * 1973u + RANDOM_SEED * 9277u;
	float puff = rand(state) < puff_share ? 1.0 : 0.0;
	float turn = rand(state) * TAU;
	float tilt = cos(radians(spread) * sqrt(rand(state)));
	float side = sqrt(max(1.0 - tilt * tilt, 0.0));
	vec3 way = vec3(cos(turn) * side, tilt, sin(turn) * side);
	float pace = mix(speed.x, speed.y, rand(state)) * mix(1.0, puff_speed, puff);
	float scale = length(EMISSION_TRANSFORM[0].xyz);
	VELOCITY = (EMISSION_TRANSFORM * vec4(way * pace, 0.0)).xyz;
	vec3 from = way * radius * rand(state);
	TRANSFORM = mat4(1.0);
	TRANSFORM[3].xyz = (EMISSION_TRANSFORM * vec4(from, 1.0)).xyz;
	vec2 range = mix(size, puff_size, puff);
	USERDATA1 = vec4(mix(life.x, life.y, rand(state)), 0.0, mix(range.x, range.y, rand(state)) * sqrt(scale), puff);
	CUSTOM = vec4(VELOCITY, rand(state));
	COLOR = vec4(0.0, puff, 0.0, 1.0);
}

void process() {
	USERDATA1.y += DELTA;
	float age = USERDATA1.y / USERDATA1.x;
	if (age >= 1.0) {
		ACTIVE = false;
	}
	float puff = USERDATA1.w;
	VELOCITY.y -= gravity * mix(1.0, puff_gravity, puff) * DELTA;
	VELOCITY *= exp(-drag * DELTA);
	float width = USERDATA1.z * (1.0 + grow * mix(0.0, 1.0, max(puff, step(puff_share, 0.0))) * age);
	TRANSFORM[0].xyz = vec3(width, 0.0, 0.0);
	TRANSFORM[1].xyz = vec3(0.0, width, 0.0);
	TRANSFORM[2].xyz = vec3(0.0, 0.0, width);
	CUSTOM.xyz = VELOCITY;
	COLOR.r = min(age, 1.0);
}
