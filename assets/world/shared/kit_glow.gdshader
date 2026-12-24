shader_type spatial;
// 自分で光る面 (灯鐘の火、炉の火、青白い光)。色は art.md 3 章の表から選ぶ。
// 頂点色 R = 光の強さ (縁へ向けて落とす)。ゆっくり明滅する。
render_mode unshaded, cull_back;

uniform vec3 color : source_color = vec3(1.0, 0.718, 0.396);
uniform float energy = 1.6;
uniform float period = 2.4;         // 明滅の周期 (秒)。灯鐘は大鐘の拍と同じ
uniform float depth : hint_range(0.0, 1.0) = 0.08;

void fragment() {
	ALBEDO = color * energy * COLOR.r * (1.0 - depth * (0.5 + 0.5 * sin(TIME * TAU / period)));
}
