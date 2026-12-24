shader_type spatial;
// 浅瀬と波打ちぎわ。深いほど濃く、寄せる波の縁に泡の筋が出る。深い側では海と同じ色・濃さになり、継ぎ目が見えない。
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled, specular_disabled;
#include "res://src/world/shaders/water.gdshaderinc"
#include "res://src/world/shaders/shallow_body.gdshaderinc"
