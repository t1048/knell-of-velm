extends RefCounted
## 区域とボスの場で使うシェーダーを、初めて区域に立つ暗転の間に全部 1 度描いておくための見本（Fx が置く）。
## ドライバが見たことのないシェーダーは、初めて描く瞬間に用意が終わるまで画面が止まる（kit 1.0 秒、sea 0.7 秒、
## 小さい物で 0.1 秒）。その PC で 1 度描けば、次の起動からはドライバの控えが効いて、ほとんど掛からない。
## 区域で使う新しいシェーダーを作ったら、ここに足す。

const PATHS: Array[String] = [
	"res://assets/world/shared/kit.gdshader",
	"res://assets/world/shared/kit_marks.gdshader",
	"res://assets/world/shared/kit_far.gdshader",
	"res://assets/world/shared/kit_far_near.gdshader",
	"res://assets/world/shared/kit_fog.gdshader",
	"res://assets/world/shared/kit_halo.gdshader",
	"res://assets/world/shared/kit_glow.gdshader",
	"res://src/world/shaders/sea.gdshader",
	"res://src/world/shaders/shallow.gdshader",
	"res://src/world/shaders/canal.gdshader",
	"res://src/world/shaders/mist.gdshader",
	"res://src/world/objects/bell_wave.gdshader",
	"res://src/npc/hearth_flame.gdshader",
	"res://src/fx/salt_chips.gdshader",
	"res://assets/fx/chimney_smoke.gdshader",
	"res://assets/fx/clear_aura.gdshader",
	"res://assets/fx/trail.gdshader",
	"res://src/bosses/garum/water_arc.gdshader",
	"res://src/bosses/garum/water_ring.gdshader",
	"res://src/bosses/izel/salt_crack.gdshader",
	"res://src/bosses/izel/salt_crystal.gdshader",
	"res://src/bosses/izel/salt_floor.gdshader",
	"res://src/bosses/oldren/toll_floor.gdshader",
]

## 扉は、カメラが重なると透ける（SeeThrough）。透かして描くのは別の描き方で、用意に 1.7 秒掛かった。
## 頂点の形まで同じでないと残りの用意が出るので、本物の扉を透かして描く。
const DOOR := "res://assets/world/common/door_4.glb"
const CLEAR := 0.5


## シェーダー 1 つに板 1 枚と、透けた扉。shaders には読んだ物を入れて返す。持っておけば、区域を離れても描き方が捨てられない。
static func make_samples(shaders: Array[Shader]) -> Node3D:
	var samples := Node3D.new()
	for path: String in PATHS:
		var shader := load(path) as Shader
		shaders.append(shader)
		var look := ShaderMaterial.new()
		look.shader = shader
		var sheet := MeshInstance3D.new()
		sheet.mesh = QuadMesh.new()
		sheet.material_override = look
		samples.add_child(sheet)
	var door := (load(DOOR) as PackedScene).instantiate()
	for part: Node in door.find_children("*", "GeometryInstance3D", true, false):
		(part as GeometryInstance3D).transparency = CLEAR
	samples.add_child(door)
	return samples
