shader_type spatial;
// 光のにじみ・波紋・立ちのぼる筋。足し算で重ねる。灯鐘の暖色 (kit_halo.tres) と、青白い光 (kit_echo.tres) で同じシェーダーを使う。
// UV2.y = 貼り方: 0 = そのままの面 (頂点色 R = 強さ)。1 = カメラを向く円 (R 強さ、G 半径 / 4)。
//   2 = 床の波紋 (UV -1..1、R 輪の数 / 8)。3 = 縦の筋 (R 位相、G 幅の半分 / 4、B 高さ / 4)。
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 color : source_color = vec3(1.0, 0.718, 0.396);
uniform float energy = 1.0;
uniform float period = 2.4;         // 明滅の周期 (秒)
uniform float depth : hint_range(0.0, 1.0) = 0.08;
uniform float far_fade = 110.0;     // この距離 m で消える。遠景の灯は 0 (消えない)
uniform float far_grow = 1.6;       // 遠いほど、にじみを大きく明るくする (40 m で 1 + この値の倍)。遠くから道しるべになる

varying flat int v_mode;
varying float v_far;
varying flat float v_grow;

void vertex() {
	v_mode = int(floor(UV2.y + 0.5));
	v_grow = 0.0;
	if (v_mode == 1 || v_mode == 3) {
		vec2 size = vec2(COLOR.g, v_mode == 1 ? COLOR.g : COLOR.b * 0.5) * 4.0;
		vec3 center = VERTEX - vec3(UV * size, 0.0);
		if (v_mode == 1) {
			v_grow = clamp((length((MODELVIEW_MATRIX * vec4(center, 1.0)).xyz) - 6.0) / 34.0, 0.0, 1.0) * far_grow;
			size *= 1.0 + v_grow;
		}
		vec3 right = INV_VIEW_MATRIX[0].xyz;
		vec3 up = INV_VIEW_MATRIX[1].xyz;
		if (v_mode == 3) {
			up = vec3(0.0, 1.0, 0.0);
			right = normalize(vec3(right.x, 0.0, right.z));
		}
		vec3 world = (MODEL_MATRIX * vec4(center, 1.0)).xyz + right * UV.x * size.x + up * UV.y * size.y;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
	}
	v_far = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z;
}

void fragment() {
	float a = COLOR.r;
	if (v_mode == 0) {
		float edge = abs(dot(normalize(NORMAL), normalize(VIEW)));      // 筒の縁を消す (舞台の照明に見せない)
		a *= smoothstep(0.05, 0.95, edge) * edge * 0.55;
	} else if (v_mode == 1) {
		float r = clamp(1.0 - length(UV), 0.0, 1.0);
		a *= r * r * (0.45 + 0.75 * r * r * r) * (1.0 + 0.5 * v_grow);
	} else if (v_mode == 2) {
		float r = length(UV);
		float rings = floor(COLOR.r * 8.0 + 0.5);
		float wave = fract(r * rings - TIME * 0.28);                    // 外へ広がる
		float line = smoothstep(0.62, 0.90, wave) * smoothstep(1.0, 0.93, wave);
		float rim = smoothstep(0.10, 0.02, abs(r - 0.88)) * 0.55;          // 動かない縁の輪
		a = (line + rim + 0.16 * (1.0 - r)) * smoothstep(1.0, 0.80, r) * 0.85;
	} else if (v_mode == 3) {
		float y = UV.y * 0.5 + 0.5;
		float sway = sin(y * 5.0 + TIME * 1.1 + COLOR.r * 25.0) * 0.38 * y;
		float w = mix(0.62, 0.10, y);
		float x = abs(UV.x * 1.0 - sway);
		a = smoothstep(w, 0.0, x) * smoothstep(0.0, 0.08, y) * (1.0 - y) * (0.75 + 0.25 * sin(TIME * 1.7 + COLOR.r * 40.0));
	}
	float near = smoothstep(0.3, 1.2, v_far);                          // カメラが中へ入っても、画面を白くしない
	float away = far_fade > 0.0 ? 1.0 - smoothstep(far_fade * 0.6, far_fade, v_far) : 1.0;
	ALBEDO = color * energy;
	ALPHA = clamp(a, 0.0, 1.0) * near * away * (1.0 - depth * (0.5 + 0.5 * sin(TIME * TAU / period)));
}
