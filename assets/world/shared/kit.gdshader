shader_type spatial;
// 背景の部品すべてで使う材質 (art.md 5 章)。1 つの部品を 1 回の描画で済ませる。
// UV2.x = 層の番号 0..11 (10.25 = 藍に染めた布。画像は 10 のまま、色だけ掛ける。端数 0.5 = 塩そのもの。4.5 結晶、10.5 塩になった布)。UV2.y = 模様の貼り方:
//   0 = UV をそのまま使う (曲がった面、動く扉)。1 UV = 4 m
//   1・2・3 = 部品の X・Y・Z の向きへ平らに投影する。模様の場所はワールドの位置で決まるので、
//             部品をどの向きに並べても、隣の部品と切れ目なくつながる。UV には石の「種」の位置 (m) が入る。
//             種のワールドの位置から、石 1 個ごとの明るさと模様のずれを決める (境をまたぐ石は両側で同じ値になる)。
// 頂点色 R = 遮蔽、G = 濡れやすさ、B = 塩の付きやすさ、A = 角の擦れ。
// MultiMesh の custom_data: x 塩、y 濡れと苔、z 明るさ (0.5 が基準)、w 模様のずらし。全部 0 なら (0.5, 0.5, 0.5, 0)。
render_mode cull_back;

uniform sampler2DArray kit_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray kit_surf : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D kit_overlay : filter_linear_mipmap, repeat_enable;

group_uniforms region;  // 区域ごとの値 (art.md 4 章)
uniform float wet : hint_range(0.0, 1.0) = 0.6;
uniform float salt : hint_range(0.0, 1.0) = 0.3;
uniform float moss : hint_range(0.0, 1.0) = 0.4;
uniform float tide_top = 0.9;      // 潮の線のワールドの高さ m。使わない区域は -100
uniform vec3 stone_tint : source_color = vec3(1.0);
uniform float floor_tone = 1.0;                              // 石の床だけに掛ける明るさ。壁との差を保って床を落とす
uniform vec3 sand_tone = vec3(1.0);                        // 砂だけに掛ける明るさ
uniform float puddle : hint_range(0.0, 1.0) = 0.0;           // 石の床の、空を映す水たまりの広さ
uniform float cloud_shade : hint_range(0.0, 1.0) = 0.0;      // 流れる雲の影の濃さ（屋根のある区域は 0）
uniform float water_y = -100.0;                              // 海面の高さ m。砂がこの近くだけ濡れて照る。使わない区域は -100

uniform float iron_tone = 1.0;                               // 鉄だけに掛ける明るさ。歯車が黒くつぶれる区域で上げる
uniform float iron_metal : hint_range(0.0, 1.0) = 0.8;       // 鉄の金属らしさ。下げると、空の映り込みが無い屋内でも光を受ける

group_uniforms look;
uniform vec3 salt_color : source_color = vec3(0.788, 0.820, 0.808);
uniform vec3 moss_color : source_color = vec3(0.185, 0.225, 0.190);
uniform vec3 dye = vec3(0.34, 0.41, 0.64);   // 染め布に掛ける値 (線形)。灰に寄せた藍 #2A3345 になる
uniform float stone_vary = 0.17;   // 石 1 個ごとの明るさの幅
uniform float normal_depth = 1.0;

varying flat float v_layer;
varying flat vec4 v_inst;
varying flat float v_stone;
varying vec3 v_world;
varying vec2 v_plane;
varying flat vec2 v_grain;       // 塩と苔の模様の細かさ。壁では縦に長く垂れる

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1130, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	mat3 basis = mat3(MODEL_MATRIX);
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_layer = floor(UV2.x * 4.0 + 0.5) * 0.25;
	int mode = int(floor(UV2.y + 0.5));
	v_inst = INSTANCE_CUSTOM;
	if (dot(v_inst, v_inst) < 0.0001) {
		v_inst = vec4(0.5, 0.5, 0.5, 0.0);
	}
	v_grain = mode == 2 ? vec2(0.32) : vec2(0.46, 0.15);
	vec3 origin = floor(MODEL_MATRIX[3].xyz * 4.0 + 0.5);
	if (mode == 0) {
		v_stone = hash(origin + vec3(floor(UV * 4.0), 7.0));
		v_plane = UV * 4.0;
		UV += vec2(hash(origin), hash(origin.zxy)) * step(0.001, v_inst.w) * v_inst.w;
	} else {
		vec3 local = mode == 1 ? vec3(0.0, UV.y, UV.x) : (mode == 2 ? vec3(UV.x, 0.0, UV.y) : vec3(UV.x, UV.y, 0.0));
		vec3 axis = mode == 1 ? basis[0] : (mode == 2 ? basis[1] : basis[2]);
		vec3 seed = floor((MODEL_MATRIX * vec4(local, 1.0)).xyz * 4.0 + 0.5);
		vec3 a = abs(axis);
		vec3 u;
		vec3 v;
		if (a.y > a.x && a.y > a.z) {
			u = vec3(1.0, 0.0, 0.0);
			v = vec3(0.0, 0.0, 1.0);
			seed.y = 0.0;
		} else if (a.x > a.z) {
			u = vec3(0.0, 0.0, 1.0);
			v = vec3(0.0, -1.0, 0.0);
			seed.x = 3.0;
		} else {
			u = vec3(1.0, 0.0, 0.0);
			v = vec3(0.0, -1.0, 0.0);
			seed.z = 5.0;
		}
		v_plane = vec2(dot(v_world, u), dot(v_world, v));
		v_stone = hash(seed);
		// 石ごとに模様の場所を変え、床は 90 度ずつ回し、壁は左右を裏返す (同じひびが並んで見えない)
		float turn = hash(seed.zyx + 37.0);
		if (mode == 2 && turn > 0.5) {
			vec3 swap = u;
			u = v;
			v = -swap;
		}
		if (fract(turn * 2.0) > 0.5) {
			u = -u;
		}
		UV = vec2(dot(v_world, u), dot(v_world, v)) * 0.25 + vec2(hash(seed.yzx + 11.0), hash(seed.zxy + 23.0));
		mat3 back = inverse(basis);
		TANGENT = normalize(back * u);
		BINORMAL = normalize(back * -v);
	}
}

void fragment() {
	vec3 uvw = vec3(UV, floor(v_layer));
	vec3 color = texture(kit_color, uvw).rgb;
	vec3 surf = texture(kit_surf, uvw).rgb;
	vec4 wide = texture(kit_overlay, v_plane / 24.0);     // 24 m 周期の大きなむら
	vec4 near = texture(kit_overlay, v_plane * v_grain);      // 塩と苔の細かい縁

	bool is_stone = v_layer < 1.5 || v_layer > 1.5 && v_layer < 2.5 || v_layer > 3.5 && v_layer < 5.5;
	bool is_sand = v_layer > 2.5 && v_layer < 3.5;
	bool is_floor = v_layer > 0.5 && v_layer < 1.5;                          // 床は主人公の後ろに来るので、明暗の幅を狭める
	float vary = is_floor ? stone_vary * 0.65 : (is_stone ? stone_vary : stone_vary * 0.35);
	color *= (1.0 + (v_stone - 0.5) * 2.0 * vary) * (is_floor ? 0.92 + 0.22 * wide.r : 0.82 + 0.36 * wide.r) * (0.70 + 0.60 * v_inst.z);
	if (is_stone) {
		color *= mix(vec3(0.985, 1.0, 1.015), vec3(1.02, 1.0, 0.965), fract(v_stone * 7.31)) * stone_tint;
	}
	if (is_floor) {
		color *= floor_tone;
	} else if (is_sand) {
		color *= sand_tone;
	}
	if (v_layer > 6.5 && v_layer < 7.5) {
		color *= iron_tone;
	}
	bool is_salt = fract(v_layer) > 0.4;                                     // 結晶・塩の像。区域の塩の量に関わらず、いつも白い
	if (fract(v_layer) > 0.1 && !is_salt) {
		color *= dye;
	}
	if (cloud_shade > 0.0) {
		vec4 sky = texture(kit_overlay, v_world.xz / 96.0 + vec2(0.0042, 0.0026) * TIME);
		color *= 1.0 - cloud_shade * smoothstep(0.42, 0.72, sky.r * 0.8 + sky.b * 0.2);
	}
	float occ = COLOR.r;
	color *= mix(0.30, 1.0, occ) * (1.0 + 0.30 * COLOR.a * (0.4 + near.a));   // 擦れた角は明るい

	float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	float below = 1.0 - smoothstep(tide_top - 0.10, tide_top + 0.05, v_world.y + (wide.g - 0.5) * 0.25);
	float rough = surf.b;

	// 苔: 濡れやすい所と、影になったくぼみ
	float damp = COLOR.g * (0.45 + 1.1 * v_inst.y) * mix(wet, 1.0, below * 0.6);
	float green = smoothstep(0.0, 0.30, near.b * 0.55 + wide.b * 0.45 - 1.0 + moss * (0.35 + 0.85 * damp)) * (v_layer < 6.5 ? 1.0 : 0.25);
	color = mix(color, moss_color * (0.45 + 0.9 * near.a) * (0.4 + 0.6 * occ), green * 0.80);
	rough = mix(rough, 0.92, green * 0.7);

	// 濡れ: 暗く、照りが出る。上向きの面はむらに沿って水がたまる
	float pool = smoothstep(0.52, 0.72, wide.b * 0.55 + near.b * 0.30 + damp * 0.38) * mix(0.35, 1.0, up);
	float mirror = is_floor ? puddle * smoothstep(0.80 - 0.42 * puddle, 0.98 - 0.36 * puddle, wide.b * 0.72 + near.b * 0.16 + (1.0 - occ) * 0.25) * step(0.7, up) : 0.0;
	if (is_sand && water_y > -50.0) {
		below = 0.30 * below + 0.85 * (1.0 - smoothstep(water_y + 0.12, water_y + 0.42, v_world.y + (wide.g - 0.5) * 0.16));
	}
	float soaked = clamp(max(max(pool * wet, below * 0.85), mirror), 0.0, 1.0) * (v_layer > 6.5 && v_layer < 8.5 ? 0.4 : 1.0);
	color *= mix(1.0, 0.66, soaked);
	rough = mix(rough, 0.30, soaked * 0.80);
	rough = mix(rough, 0.07, mirror);

	// 塩: 付きやすい所と潮の線に、粉を吹いた白い縁
	float line = smoothstep(0.17, 0.0, abs(v_world.y + (wide.g - 0.5) * 0.25 - tide_top - 0.05));
	float crust = COLOR.b * (0.35 + 1.3 * v_inst.x) * (0.35 + 1.1 * salt) + line * 0.75;
	crust += smoothstep(0.93, 1.0, COLOR.b) * 0.7;                 // ひびの目地は、いつも塩で埋まる
	float white = smoothstep(0.0, 0.50, near.g * 0.55 + near.a * 0.12 + wide.g * 0.33 - 1.0 + crust) * (1.0 - below * 0.8);
	if (v_layer > 8.5 && v_layer < 9.5) {
		white *= 0.3;
	}
	color = mix(color, salt_color * (0.60 + 0.42 * near.a) * mix(0.55, 1.0, occ), white * 0.80);
	rough = mix(rough, 0.66, white);
	if (is_salt) {
		white = 1.0;
		color = mix(color, salt_color * (1.02 + 0.16 * near.a) * mix(0.55, 1.0, occ), 0.88);
		rough = 0.55;
	}

	ALBEDO = color;
	ROUGHNESS = rough;
	METALLIC = (v_layer > 6.5 && v_layer < 7.5 ? iron_metal : (v_layer > 7.5 && v_layer < 8.5 ? 0.9 : 0.0)) * (1.0 - white) * (1.0 - green);
	SPECULAR = is_sand && v_world.y < water_y - 0.04 ? 0.0 : 0.40;      // 水の底は照らない（照るのは水面）
	NORMAL_MAP = vec3(surf.rg, 1.0);
	NORMAL_MAP_DEPTH = normal_depth * (1.0 - 0.45 * white) * (1.0 - 0.92 * mirror);
	AO = mix(0.25, 1.0, occ);
	AO_LIGHT_AFFECT = 0.25;
}
