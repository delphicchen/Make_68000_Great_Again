#!/usr/bin/env python3
"""把撞到焊盤 / via / 別的絲印的參考標號搬到零件旁空位（上、下、左、右，必要時縮成 0.8mm）。
只動「現在有撞」的標號，其餘不變。

    /usr/bin/python3 place_refs.py work/68000sbc.kicad_pcb drc.json
"""
import sys

import pcbnew

PCB = sys.argv[1]
# 只處理 DRC 真的報到的標號（第 2 個參數：kicad-cli drc 的 json）
import json, re
FLAG = set()
for v in json.load(open(sys.argv[2]))["violations"]:
    if v["type"] in ("silk_overlap", "silk_over_copper"):
        for i in v["items"]:
            m = re.match(r"(\S+) 的參考欄位", i["description"])
            if m:
                FLAG.add(m.group(1))
mm, MM = pcbnew.FromMM, pcbnew.ToMM
GAP = 0.15          # 絲印離焊盤 / 其他絲印
b = pcbnew.LoadBoard(PCB)
EB = b.GetBoardEdgesBoundingBox()
EDGE = (MM(EB.GetLeft()) + 0.4, MM(EB.GetTop()) + 0.4, MM(EB.GetRight()) - 0.4, MM(EB.GetBottom()) - 0.4)


def rect(bb, g=0.0):
    return (MM(bb.GetLeft()) - g, MM(bb.GetTop()) - g, MM(bb.GetRight()) + g, MM(bb.GetBottom()) + g)


def hit(a, c):
    return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]


def seg_hits_rect(s, r):
    """線段（含線寬）碰矩形：取樣檢查，絲印線都很短，夠用。"""
    (x0, y0), (x1, y1), w = s
    n = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) / 0.1) + 1)
    rr = (r[0] - w / 2, r[1] - w / 2, r[2] + w / 2, r[3] + w / 2)
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        if rr[0] <= x <= rr[2] and rr[1] <= y <= rr[3]:
            return True
    return False


# ---- 障礙物 --------------------------------------------------------------------------
pads = [rect(p.GetBoundingBox(), GAP) for f in b.GetFootprints() for p in f.Pads()]
pads += [rect(t.GetBoundingBox(), GAP) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
silk_segs, silk_rects = [], []          # (owner, geom)


def add_shape(owner, s):
    if s.GetLayerName() != "F.Silkscreen":
        return
    st = s.GetShape() if s.GetClass() in ("PCB_SHAPE", "PCB_FP_SHAPE") else None
    w = (MM(s.GetWidth()) if st is not None else 0) + 2 * GAP
    pts = None
    if st == pcbnew.SHAPE_T_SEGMENT:
        pts = [s.GetStart(), s.GetEnd()]
    elif st == pcbnew.SHAPE_T_RECT:                     # 外框拆成 4 條邊，框內是空的
        c = s.GetRectCorners()
        pts = [c[0], c[1], c[2], c[3], c[0]]
    elif st == pcbnew.SHAPE_T_POLY:
        o = s.GetPolyShape().Outline(0)
        pts = [o.CPoint(i) for i in range(o.PointCount())] + [o.CPoint(0)]
    if pts:
        for p, q in zip(pts, pts[1:]):
            silk_segs.append((owner, ((MM(p.x), MM(p.y)), (MM(q.x), MM(q.y)), w)))
    else:
        silk_rects.append((owner, rect(s.GetBoundingBox(), GAP)))


for d in b.GetDrawings():
    add_shape(None, d)
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        add_shape(f.GetReference(), g)
    if f.Value().IsVisible() and f.Value().GetLayerName() == "F.Silkscreen":
        silk_rects.append((f.GetReference(), rect(f.Value().GetBoundingBox(), GAP)))
refs = {f.GetReference(): f for f in b.GetFootprints()
        if f.Reference().IsVisible() and f.Reference().GetLayerName() == "F.Silkscreen"}
placed = {r: rect(f.Reference().GetBoundingBox(), 0.08) for r, f in refs.items()}


def blocked(r, me):
    if not (EDGE[0] <= r[0] and r[2] <= EDGE[2] and EDGE[1] <= r[1] and r[3] <= EDGE[3]):
        return True
    if any(hit(r, p) for p in pads):
        return True
    if any(seg_hits_rect(s, r) for _, s in silk_segs):
        return True
    if any(hit(r, q) for _, q in silk_rects):
        return True
    return any(o != me and hit(r, q) for o, q in placed.items())


moved = []
for ref in sorted(refs):
    f = refs[ref]
    t = f.Reference()
    if ref not in FLAG:
        continue
    body = None
    for g in list(f.GraphicalItems()) + list(f.Pads()):
        if getattr(g, "GetLayerName", lambda: "")() in ("F.Courtyard",) or g.GetClass() == "PAD":
            body = rect(g.GetBoundingBox()) if body is None else (
                min(body[0], rect(g.GetBoundingBox())[0]), min(body[1], rect(g.GetBoundingBox())[1]),
                max(body[2], rect(g.GetBoundingBox())[2]), max(body[3], rect(g.GetBoundingBox())[3]))
    cx, cy = (body[0] + body[2]) / 2, (body[1] + body[3]) / 2
    orig = (t.GetPosition(), t.GetTextSize(), t.GetTextThickness(), t.GetTextAngle())
    done = False
    for h in (MM(t.GetTextHeight()), 0.8):
        t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
        t.SetTextThickness(mm(0.15))
        for ang in (0, 90):
            t.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
            t.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(cy)))
            r0 = rect(t.GetBoundingBox(), 0)
            w, hh = r0[2] - r0[0], r0[3] - r0[1]
            cands = [(cx, body[1] - hh / 2 - 0.25), (cx, body[3] + hh / 2 + 0.25),
                     (body[0] - w / 2 - 0.25, cy), (body[2] + w / 2 + 0.25, cy)]
            for step in (0, 0.6, -0.6, 1.2, -1.2):
                for (x, y) in cands:
                    xs, ys = (x + step, y) if (x, y) in cands[:2] else (x, y + step)
                    t.SetPosition(pcbnew.VECTOR2I(mm(xs), mm(ys)))
                    r = rect(t.GetBoundingBox(), 0.08)
                    if not blocked(r, ref):
                        placed[ref] = r
                        moved.append((ref, round(xs, 2), round(ys, 2), ang, h))
                        done = True
                        break
                if done:
                    break
            if done:
                break
        if done:
            break
    if not done:
        # 找不到空位：還原，改放 F.Fab（不印在板上，嘉立創組裝只看座標檔）
        t.SetPosition(orig[0]); t.SetTextSize(orig[1]); t.SetTextThickness(orig[2]); t.SetTextAngle(orig[3])
        t.SetLayer(pcbnew.F_Fab)
        del placed[ref]
        print("找不到空位，標號移到 F.Fab:", ref)

pcbnew.SaveBoard(PCB, b)
for m in moved:
    print("moved", *m)
print("moved refs:", len(moved))
