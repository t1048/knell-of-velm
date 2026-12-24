// 海（sea.gdshader。不透明）と浅い水（shallow.gdshader。透ける）の共通。art.md 4 章の水。
// 頂点の UV2.x = 水の深さ m（地面から海面まで。負なら波が寄せるだけの砂の上）。tools/world/level_ground.gd が焼き込む。
// 月の道は、見える月（sky.gdshader の moon_way）の向きに合わせて自分で描く。影を作る月の照り返しは使わない（白く飛ぶため）。

uniform sampler2D waves : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D overlay : repeat_enable, filter_linear_mipmap;
uniform vec3 deep : source_color = vec3(0.040, 0.098, 0.120);
uniform vec3 shoal : source_color = vec3(0.130, 0.225, 0.240);     // 浅い所の色
uniform vec3 foam : source_color = vec3(0.56, 0.65, 0.67);
uniform vec3 moon_way = vec3(-0.60, 0.375, 0.715);
uniform vec3 moon_color : source_color = vec3(0.78, 0.86, 0.88);
uniform float glint = 1.0;
uniform float choppy = 1.0;            // 波の立ち方
uniform float swell = 0.085;           // 寄せ波の高さ m

varying vec3 v_world;
varying float v_depth;

vec3 water_normal(float far) {
	vec2 at = v_world.xz;
	vec3 a = texture(waves, at / 5.5 + vec2(0.020, 0.007) * TIME).xyz * 2.0 - 1.0;
	vec3 b = texture(waves, at.yx / 13.0 - vec2(0.013, 0.004) * TIME).xyz * 2.0 - 1.0;
	vec3 c = texture(waves, at / 47.0 + vec2(-0.004, 0.006) * TIME).xyz * 2.0 - 1.0;
	vec2 tilt = (a.xy * mix(0.20, 0.03, far) + b.xy * mix(0.20, 0.07, far) + c.xy * 0.10) * choppy;
	return normalize(vec3(tilt.x, 1.0, tilt.y));
}

// 月の道。view は点からカメラへ向かう向き（ワールド）
vec3 moon_path(vec3 normal, vec3 view, float far) {
	vec3 back = reflect(-view, normal);
	float hit = max(dot(back, normalize(moon_way)), 0.0);
	float path = pow(hit, 26.0) * 0.10 + pow(hit, 240.0) * 1.30;
	return moon_color * path * glint * mix(0.55, 5.0, far * far);     // 遠くは霧に薄められる分、強くする
}

// 寄せる波: 今の水の深さ。岸に沿って、少しずつずれて寄せる
float wash(vec2 at) {
	float lag = texture(overlay, at / 38.0).r * 5.0;
	float t = TIME * 0.62 + lag;
	return v_depth + swell * (sin(t) * 0.75 + sin(t * 0.43 + 1.3) * 0.45);
}
