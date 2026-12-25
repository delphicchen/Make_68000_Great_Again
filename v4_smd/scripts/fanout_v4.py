#!/usr/bin/env python3
"""v4 電源扇出：每個 SMD 的 GND/VCC 焊盤拉一小段線到 via，接上內層平面（FreeRouting 不做這件事）。

    /usr/bin/python3 fanout_v4.py work/68000sbc.kicad_pcb
方向：2 腳零件 → 遠離另一顆焊盤；IC → 沿焊盤長軸往晶片外。
J5/J6（板緣正反面排針）照 v3：GND 第 25 腳焊盤內打 via；J6 第 13 腳 VCC（背面）往下拉到 via。
"""
import math
import sys

import pcbnew

PCB = sys.argv[1]
mm, MM = pcbnew.FromMM, pcbnew.ToMM
VIA_D, VIA_DR, GAP = 0.7, 0.3, 0.2
b = pcbnew.LoadBoard(PCB)
POWER = ("GND", "VCC")


def via(x, y, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.Padstack().SetSize(pcbnew.VECTOR2I(mm(VIA_D), mm(VIA_D)), pcbnew.F_Cu)
    v.SetDrill(mm(VIA_DR))
    v.SetNet(b.FindNet(net))
    b.Add(v)


def track(x0, y0, x1, y1, layer, net, w):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
    t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(b.FindNet(net))
    b.Add(t)


INWARD = {"U8"}                 # LQFP 0.5mm 間距：via 打在晶片底下（外面要留給訊號出線）
placed = []                     # (x, y, net)：同網路 0.9mm 內已有 via 就共用


def near_via(x, y, net):
    for qx, qy, qn in placed:
        if qn == net and math.hypot(qx - x, qy - y) < 0.9:
            return qx, qy
    return None


n = 0
for fp in b.GetFootprints():
    ref = fp.GetReference()
    pads = list(fp.Pads())
    smd = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if not smd or ref in ("J5", "J6"):
        continue
    fx, fy = MM(fp.GetPosition().x), MM(fp.GetPosition().y)
    for p in smd:
        net = p.GetNetname()
        if net not in POWER:
            continue
        px, py = MM(p.GetPosition().x), MM(p.GetPosition().y)
        bb = p.GetBoundingBox()
        w, h = MM(bb.GetWidth()), MM(bb.GetHeight())
        if len(pads) == 2:
            o = next(q for q in pads if q is not p and q.GetNumber() != p.GetNumber())
            dx, dy = px - MM(o.GetPosition().x), py - MM(o.GetPosition().y)
        else:
            dx, dy = px - fx, py - fy
            # IC：沿焊盤長軸（長邊方向）往外
            if w > h:
                dy = 0
            else:
                dx = 0
        if abs(dx) >= abs(dy):
            ux, uy, ext = (1 if dx > 0 else -1), 0, w / 2
        else:
            ux, uy, ext = 0, (1 if dy > 0 else -1), h / 2
        if ref in INWARD:
            ux, uy = -ux, -uy
        d = ext + GAP + VIA_D / 2
        vx, vy = px + ux * d, py + uy * d
        tw = min(0.4, min(w, h))
        q = near_via(vx, vy, net)
        if q:
            track(px, py, q[0], q[1], pcbnew.F_Cu, net, tw)
            continue
        track(px, py, vx, vy, pcbnew.F_Cu, net, tw)
        via(vx, vy, net)
        placed.append((vx, vy, net))
        n += 1

# J5/J6
j5 = b.FindFootprintByReference("J5")
j6 = b.FindFootprintByReference("J6")
g = j5.FindPadByNumber("25")
assert g.GetNetname() == "GND" and j6.FindPadByNumber("25").GetNetname() == "GND"
gx, gy = MM(g.GetPosition().x), MM(g.GetPosition().y)
via(gx, gy + 0.2, "GND")
v = j6.FindPadByNumber("13")
assert v.GetNetname() == "VCC"
vx, vy = MM(v.GetPosition().x), MM(v.GetPosition().y)
VY = 46.6                       # J5 正面焊墊下緣 y≈44.5 之下
track(vx, vy, vx, VY, pcbnew.B_Cu, "VCC", 0.5)
via(vx, VY, "VCC")
n += 2

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print("fanout vias:", n)
