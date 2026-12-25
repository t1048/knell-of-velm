// 遠景の石積み (kit_far.gdshader・kit_far_near.gdshader が使う)。画像は背景の部品と同じ 3 枚。形に無い段と目地を、ここで描く。
// UV = 面に沿った長さ m。UV2.x = 画像の層。UV2.y = 段の大きさ: 1 = 周りの壁と同じ段 (kit の COURSE。3 m に 5 段)、負 = 石を積まず、画像を何倍に広げるか。
// 頂点色 R = 遮蔽、G = 奥の列の霞、B = 塩の垂れ、A = 濡れの垂れ。
// 細かさは、1 画素が何 m に当たるか (px) だけで決める。目地と石ごとの色は、画素より細かくなる前に平均へ溶けるので、動いてもちらつかない。

uniform sampler2DArray kit_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray kit_surf : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D kit_overlay : filter_linear_mipmap, repeat_enable;
uniform vec3 salt_color : source_color = vec3(0.788, 0.820, 0.808);
uniform float salt : hint_range(0.0, 1.0) = 0.35;
uniform float wet : hint_range(0.0, 1.0) = 0.6;
uniform float stone_vary = 0.17;         // 石 1 個ごとの明るさの幅

const float COURSE[6] = {0.0, 0.25, 0.45, 0.63333, 0.83333, 1.0};
const float FAR_COURSE = 3.0;            // 細かい段が見えない距離では、この倍の段を見せる

varying vec3 v_world;
varying vec3 v_normal;
varying vec3 v_side;                     // 面に沿う横の向き (UV の x)
varying flat vec2 v_kind;

float hash2(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

// 幅 half_wide の線を、画素の幅 px でならした濃さ
float line_cover(float away, float half_wide, float px) {
	return clamp(min(half_wide, away + px * 0.5) - max(-half_wide, away - px * 0.5), 0.0, px) / px;
}

// 段と目地。返り値: x 目地の濃さ、y 石ごとの明るさ -0.5〜0.5、zw 石の縁の傾き。shift = 石ごとの画像のずれ
vec4 lay_stones(vec2 p, float size, float px, out vec2 shift) {
	float t = p.y / (3.0 * size);
	float base = floor(t);
	float f = t - base;
	int k = 0;
	for (int i = 1; i < 5; i++) {
		if (f >= COURSE[i]) {
			k = i;
		}
	}
	float row = base * 5.0 + float(k);
	float tall = (COURSE[k + 1] - COURSE[k]) * 3.0 * size;
	float wide = tall * mix(1.9, 3.3, hash2(vec2(row, 3.0)));
	float x = p.x / wide + hash2(vec2(row, 17.0)) * 8.0;
	float cell = floor(x);
	float left = cell + 0.42 * (hash2(vec2(cell, row)) - 0.5);       // 縦の目地は、1 つずつずれる
	float right = cell + 1.0 + 0.42 * (hash2(vec2(cell + 1.0, row)) - 0.5);
	if (x < left) {
		right = left;
		cell -= 1.0;
		left = cell + 0.42 * (hash2(vec2(cell, row)) - 0.5);
	} else if (x > right) {
		left = right;
		cell += 1.0;
		right = cell + 1.0 + 0.42 * (hash2(vec2(cell + 1.0, row)) - 0.5);
	}
	vec2 low = vec2(x - left, f - COURSE[k]) * vec2(wide, 3.0 * size);
	vec2 high = vec2(right - x, COURSE[k + 1] - f) * vec2(wide, 3.0 * size);
	vec2 away = min(low, high);
	float groove = 0.019 * pow(size, 0.8);
	float slope = 0.050 * pow(size, 0.8);
	float clear = 1.0 - smoothstep(0.30, 0.75, px / tall);            // 段が 3 画素より細かくなったら消す
	vec2 gap = vec2(line_cover(away.x, groove, px), line_cover(away.y, groove, px));
	vec2 lean = (1.0 - smoothstep(vec2(groove), vec2(groove + slope + px), away)) * sign(high - low) * -1.0;
	shift = vec2(hash2(vec2(cell, row + 5.0)), hash2(vec2(row, cell + 9.0)));
	return vec4(max(gap.x, gap.y) * clear, (hash2(vec2(cell + 31.0, row)) - 0.5) * clear, lean * clear * clamp(slope * 2.0 / px, 0.0, 1.0));
}

struct Stone {
	vec3 color;
	vec3 mean;       // 層の平均の色
	vec2 lean;       // 法線の傾き (横、上)
	float rough;
	float white;     // 塩
};

Stone read_stone(vec2 uv, vec2 kind, vec4 paint) {
	Stone s;
	float layer = floor(kind.x + 0.5);
	vec2 dx = dFdx(uv);
	vec2 dy = dFdy(uv);
	float px = max(max(length(dx), length(dy)), 0.0001);
	bool laid = kind.y > 0.0;
	float spread = laid ? 0.25 : 0.25 / -kind.y;
	vec4 stone = vec4(0.0);
	vec2 shift = vec2(0.0);
	vec2 small_shift;
	float see_small = 0.0;
	if (laid) {
		vec4 small = lay_stones(uv, kind.y, px, small_shift);
		vec2 big_shift;
		vec4 big = lay_stones(uv, kind.y * FAR_COURSE, px, big_shift);
		see_small = 1.0 - smoothstep(0.10, 0.30, px / (0.6 * kind.y));    // 段が 10 画素から 3 画素になる間に、大きな段へ替わる
		stone = mix(big, small, see_small);
		stone.y += big.y * 0.35 * see_small;
		shift = small_shift;
	}
	vec2 flip = vec2(1.0, -1.0);
	vec3 at = vec3(uv * flip * spread + shift, layer);
	vec3 close = textureGrad(kit_color, at, dx * flip * spread, dy * flip * spread).rgb;
	vec3 surf = textureGrad(kit_surf, at, dx * flip * spread, dy * flip * spread).rgb;
	s.mean = textureLod(kit_color, vec3(0.5, 0.5, layer), 10.0).rgb;
	vec3 broad = texture(kit_color, vec3(uv.yx * vec2(1.0, 1.0) / 27.0, layer)).rgb / s.mean;  // 同じ画像を大きく広げた、汚れとひび
	vec4 wide = texture(kit_overlay, uv / 24.0);
	vec4 vast = texture(kit_overlay, uv / 83.0 + 0.37);
	vec4 drip = texture(kit_overlay, vec2(uv.x / 9.0, uv.y / 95.0));          // 縦に長い、雨と塩の筋
	float away = smoothstep(0.02, 0.20, px);
	s.color = close * mix(vec3(1.0), broad, away * 0.85);
	s.color *= (1.0 + stone.y * 2.0 * stone_vary * mix(1.7, 1.0, see_small)) * (0.82 + 0.36 * wide.r) * mix(1.0, 0.72 + 0.56 * vast.r, away);
	s.color *= 1.0 - stone.x * mix(0.55, 0.80, see_small);
	// 濡れ: 張り出しの下から、暗い筋が垂れる
	float soaked = smoothstep(0.48, 0.80, drip.b * 0.62 + vast.b * 0.20 + paint.a * 0.34) * wet;
	s.color *= 1.0 - 0.42 * soaked;
	// 塩: 張り出しの下と、目地の縁に白い筋
	float crust = smoothstep(0.0, 0.40, drip.g * 0.62 + wide.g * 0.30 - 1.0 + paint.b * 0.52 + salt * 0.55);
	s.white = laid || layer < 2.5 ? crust * 0.75 : crust * 0.25;
	s.color = mix(s.color, salt_color * 0.62, s.white * 0.62);
	s.lean = stone.zw * 0.62 + (surf.rg * 2.0 - 1.0) * (1.0 - away) * 0.9;
	s.rough = mix(mix(surf.b, 0.42, soaked * 0.7), 0.66, s.white);
	return s;
}
