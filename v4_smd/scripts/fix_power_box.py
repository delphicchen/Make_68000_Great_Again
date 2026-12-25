#!/usr/bin/env python3
"""上游「POWER SOURCE」絲印框的頂邊與文字壓到 v4 新加的 C12（10uF）焊盤：
框頂邊上移到 C12 上方（C12 被框進去，電氣上本來就屬於電源區），文字縮成 0.8mm 並下移一點離開焊盤。"""
import sys
import pcbnew
mm, MM = pcbnew.FromMM, pcbnew.ToMM
TOP_Y = 102.0
b = pcbnew.LoadBoard(sys.argv[1])
n = 0
for d in b.GetDrawings():
    if d.GetLayerName() != "F.Silkscreen":
        continue
    if d.GetClass() == "PCB_TEXT" and d.GetText() == "POWER SOURCE":
        d.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        d.SetTextThickness(mm(0.15))
        d.SetPosition(pcbnew.VECTOR2I(d.GetPosition().x, mm(104.45)))
        n += 1
    elif d.GetClass() == "PCB_SHAPE" and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        for get, set_ in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
            p = get()
            if 144.2 < MM(p.x) < 155.8 and abs(MM(p.y) - 103.25) < 0.1:
                set_(pcbnew.VECTOR2I(p.x, mm(TOP_Y)))
                n += 1
pcbnew.SaveBoard(sys.argv[1], b)
print("power box items changed:", n)
