shader_type spatial;
// 街の水路。浅瀬と同じ面に、提灯と灯鐘の照り返しを足す。月（平行光）の照り返しは、浅瀬と同じく月の道（glint）だけで描く。
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
#include "res://src/world/shaders/water.gdshaderinc"
#include "res://src/world/shaders/shallow_body.gdshaderinc"

uniform float lamp_shine = 1.0;      // 灯の照り返しの強さ

void light() {
	DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	if (!LIGHT_IS_DIRECTIONAL) {
		// 波で縦に伸びた灯の筋。浅い角度で見るほど長い
		float hit = max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0);
		SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * (pow(hit, 90.0) * 0.55 + pow(hit, 900.0) * 1.6) * lamp_shine;
	}
}
