"""潮起きの民のクリップ。今は確認用の待機だけ (技と移動は CHR-5 が足す)。"""
from kov.clips import idle, lean, times

HIPS, SPINE = (14, 7, 3), (36, -8, -5)


def chest(*v):
    return lean(HIPS, SPINE, v)


# 猫背で、長い腕を前へ垂らし、首をかしげる。手・肘の値は世界で見た位置と向きで書く
STANCE = dict(
    hips=(.010, .085, -.075), hips_rot=HIPS, spine=SPINE, head=(24, 9, 9),
    footL=(.105, -.130, 0), footR=(-.135, .110, 0), footL_rot=(0, 10, 0), footR_rot=(0, -24, 0),
    kneeL=(.10, -1, 0), kneeR=(-.30, -1, 0),
    handR=chest(-.190, -.175, -.660), blade=chest(.25, -1, -.15), elbowR=chest(-.7, .7, 0),
    handL=chest(.230, -.120, -.640), shield=chest(.85, -.55, .05), elbowL=chest(.7, .7, 0),
)


def build():
    tm = times("risen_folk")["clips"]
    return [idle(STANCE, tm["idle"]["length"], breath=1.3, sway=3.8)]
