shader_type sky;
// 夜の空（art.md 4 章）。色の段・月と暈・薄い雲 2 段・東の薄明かりを計算で描く。値は区域ごとの材質（a_shore_sky.tres が手本）。
// TIME と光を使わない。使うと、反射用の空が毎コマ作り直される。
// 雲の画像は、背景の部品と同じ「むら」（kit_overlay。R 大きな塊、B 中の塊、A 細かい粒）。

uniform sampler2D clouds : filter_linear_mipmap, repeat_enable;
uniform vec3 top : source_color = vec3(0.030, 0.062, 0.090);
uniform vec3 middle : source_color = vec3(0.075, 0.130, 0.165);
uniform vec3 horizon : source_color = vec3(0.250, 0.337, 0.369);
uniform vec3 low : source_color = vec3(0.218, 0.312, 0.348);   // 水平線より下。区域の霧の色に合わせる
uniform vec3 moon_way = vec3(-0.60, 0.375, 0.715);              // 見える月の向き。影を作る月（高さ 42 度）と方角は同じで、高さだけ低い
uniform vec3 moon_color : source_color = vec3(0.87, 0.90, 0.91);
uniform float moon_size = 1.15;                                  // 見かけの半径 度
uniform float moon_energy = 1.0;                                 // 0 で月なし
uniform vec3 dawn_way = vec3(0.92, 0.0, -0.38);
uniform vec3 dawn_color : source_color = vec3(0.33, 0.46, 0.49);
uniform float dawn = 0.35;
uniform float cover : hint_range(0.0, 1.0) = 0.55;               // 雲の量
uniform vec3 cloud_color : source_color = vec3(0.60, 0.75, 0.82);  // 月に照らされた雲。青緑に寄せる
uniform float cloud_light = 0.95;                                // 月の近くの雲の明るさ

float layer(vec2 at, float cut, float soft) {
	vec4 a = texture(clouds, at);
	vec4 b = texture(clouds, at * 2.7 + 0.31);
	return smoothstep(cut, cut + soft, a.r * 0.52 + a.b * 0.23 + b.b * 0.17 + b.a * 0.08);
}

void sky() {
	vec3 d = EYEDIR;
	float up = max(d.y, 0.0);
	vec3 moon = normalize(moon_way);
	float near = max(dot(d, moon), 0.0);
	vec3 c = mix(horizon, middle, smoothstep(0.0, 0.24, up));
	c = mix(c, top, smoothstep(0.16, 0.80, up));
	float east = max(dot(normalize(vec3(d.x, 0.0, d.z) + 0.0001), normalize(dawn_way)), 0.0);
	c += dawn_color * dawn * east * east * exp(-up * 7.0);

	// 暈: 広い明るみと、月のまわりの輪
	float glow = 0.10 * pow(near, 6.0) + 0.22 * pow(near, 48.0) + 0.42 * pow(near, 700.0);
	// 雲: 平らな天井へ写す。水平線の近くは、横に長い筋になる
	vec2 at = d.xz / (up + 0.13);
	float high = layer(at * vec2(0.060, 0.085) + 0.17, 0.62 - 0.30 * cover, 0.42);
	float deep = layer(at * vec2(0.034, 0.050) + 0.63, 0.74 - 0.34 * cover, 0.26);
	float rise = smoothstep(0.015, 0.16, up);
	high *= rise * 0.75;
	deep *= rise;
	float thin_edge = deep * (1.0 - deep) * 4.0;
	vec3 lit = cloud_color * cloud_light * moon_energy;
	c += mix(cloud_color, moon_color, near * near) * glow * moon_energy * (1.0 - 0.55 * deep);
	c = mix(c, c * 1.12 + lit * (0.035 + 0.30 * pow(near, 10.0)), high * 0.8);
	c = mix(c, middle * 0.50 + lit * 0.10 * pow(near, 14.0), deep * 0.88);
	c += lit * thin_edge * (0.030 + 0.42 * pow(near, 18.0) + 0.05 * near * near);

	if (!AT_CUBEMAP_PASS) {
		float away = degrees(acos(clamp(dot(d, moon), -1.0, 1.0)));
		float disc = smoothstep(moon_size, moon_size * 0.90, away);
		float stain = texture(clouds, (d.xz - moon.xz) * 7.0 + 0.4).r;
		c += moon_color * disc * moon_energy * (1.45 - 0.55 * stain) * (1.0 - 0.80 * deep) * (1.0 - 0.35 * high);
	}
	c = mix(low, c, smoothstep(-0.060, 0.030, d.y));
	// 暗い段差（縞）を散らす
	float grain = fract(52.9829189 * fract(dot(floor(SKY_COORDS * vec2(4096.0, 2048.0)), vec2(0.06711056, 0.00583715))));
	COLOR = max(c + (grain - 0.5) * 0.0016, vec3(0.0));
}
