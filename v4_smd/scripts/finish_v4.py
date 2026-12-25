#!/usr/bin/env python3
"""v4 後段：檢查、出 Gerber、嘉立創 BOM/CPL。

    /usr/bin/python3 finish_v4.py check    # 網表照功能逐腳比對 v3 + 內層平面檢查
    /usr/bin/python3 finish_v4.py gerber   # 填充平面、Gerber + 鑽孔 → zip
    /usr/bin/python3 finish_v4.py bom      # 嘉立創 BOM.csv / CPL.csv
"""
import csv
import os
import subprocess
import sys
import zipfile
from collections import Counter

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v4 as B  # noqa: E402  腳位功能表共用

PCB = os.path.join(HERE, "work", "68000sbc.kicad_pcb")
V3 = os.path.join(os.path.dirname(HERE), "v3_work", "68000sbc.kicad_pcb")
OUT = os.path.join(HERE, "work", "gerber")
JLC = os.path.join(HERE, "jlcpcb")
MM = pcbnew.ToMM

OSC_DIP8 = {1: "EN", 4: "GND", 5: "OUT", 8: "VCC"}
SMD4_PIN = {f: k for k, f in B.OSC_SMD4.items()}
SST_PIN = {f: k for k, f in B.SST39SF010A_PLCC32.items() if f != "NC"}


def padnets(b):
    d = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNumber() and p.GetNetname():
                d[(fp.GetReference(), p.GetNumber())] = p.GetNetname()
    return d


def map_v3_key(ref, pad):
    """v3 的 (ref, pad) → v4 的 (ref, pad)；None = 刻意不接。"""
    n = int(pad) if pad.isdigit() else None
    if ref in ("U5", "U7"):
        return ref, str(SST_PIN[B.AT28C256_DIP28[n]])
    if ref == "U8":
        f = B.TL16C550_DIP40[n]
        return None if f in B.UART_UNUSED else (ref, str(B.TL16C550D_PT48[f]))
    if ref == "X1":
        return "X1", str(SMD4_PIN[B.OSC_DIP14[n]])
    if ref == "X2":
        return "X1", str(SMD4_PIN[OSC_DIP8[n]])
    if ref == "RN1":
        return ("R8", "1") if n == 1 else ("R%d" % (n + 6), "2")
    return ref, pad


def check():
    b = pcbnew.LoadBoard(PCB)
    lay = Counter(t.GetLayerName() for t in b.GetTracks() if t.GetClass() == "PCB_TRACK")
    vias = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
    print("走線段數（各層）:", dict(lay), "| via:", vias)
    inner = lay.get("In1.Cu", 0) + lay.get("In2.Cu", 0)
    print("內層訊號線:", inner, "→", "OK 平面完整" if inner == 0 else "有訊號線切過平面")
    n = padnets(b)
    o = padnets(pcbnew.LoadBoard(V3))
    cnt = Counter(o.values())
    bad, skipped, covered = [], [], set()
    for (ref, pad), net in o.items():
        if cnt[net] < 2:                  # v3 單腳網路（沒接任何東西）
            continue
        k = map_v3_key(ref, pad)
        if k is None:
            skipped.append((ref, pad, net))
            continue
        covered.add(k)
        want = "VCC" if net == "Net-(X1-Pad1)" else net     # 振盪器 OE：v3 浮接 → v4 接 VCC
        if n.get(k) != want:
            bad.append(((ref, pad), k, net, n.get(k)))
    extra = sorted((k, v) for k, v in n.items() if k not in covered and Counter(n.values())[v] > 1)
    print("v3 有接的腳 → v4 逐腳比對：差異", len(bad))
    for x in bad[:20]:
        print("   ", x)
    print("v4 新增的連接（應只有 ROM A15/A16→GND、振盪器 OE→VCC）:", extra)
    print("刻意不接（v3 也只是單腳）:", skipped)


def gerber():
    b = pcbnew.LoadBoard(PCB)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    layers = ("F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,"
              "F.Mask,B.Mask,Edge.Cuts")
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--layers", layers,
                    "--subtract-soldermask", "-o", OUT + "/", PCB], check=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon",
                    "--excellon-units", "mm", "--drill-origin", "absolute",
                    "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2",
                    "-o", OUT + "/", PCB], check=True)
    os.makedirs(JLC, exist_ok=True)
    z = os.path.join(JLC, "68k-nano_v4_SMD_gerber.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(OUT)):
            zf.write(os.path.join(OUT, f), f)
    print("Gerber zip:", z, len(os.listdir(OUT)), "files")


# ---- BOM / CPL ---------------------------------------------------------------------
LCSC = {"U1": "C5603", "U2": "C5605", "U4": "C2947424", "U6": "C2947424",
        "U5": "C72280", "U7": "C72280", "U8": "C544406", "X1": "C41361451",
        "D1": "C8598", "D2": "C8598", "D3": "C2297", "D4": "C84256", "D5": "C84256",
        "D6": "C84256", "J1": "C498173", "J2": "C492414", "J3": "C492406",
        "J4": "C56596894", "JP1": "C2937625", "SW1": "C2837517", "SW2": "C2837517"}
for i in range(1, 11):
    LCSC["C%d" % i] = "C49678"
LCSC.update({"C11": "C15850", "C12": "C15850"})
for r in ("R1", "R2", "R8", "R9", "R10", "R11", "R12", "R13"):
    LCSC[r] = "C17414"
for r in ("R3", "R4", "R5", "R6", "R7"):
    LCSC[r] = "C17513"
COMMENT = {"U4": "CY62148ELL-45ZSXI", "U6": "CY62148ELL-45ZSXI", "U5": "PLCC-32 socket DS1032-32SSKT1LA",
           "U7": "PLCC-32 socket DS1032-32SSKT1LA", "U8": "TL16C550DPTR", "X1": "10MHz 5V oscillator",
           "D3": "LED green 0805", "D4": "LED red 0805", "D5": "LED red 0805", "D6": "LED red 0805",
           "J1": "USB-B", "J2": "1x6 R/A header 2.54", "J3": "1x7 header 2.54", "J4": "2x22 header 2.00",
           "JP1": "1x3 header 2.54", "SW1": "6x6 tact switch", "SW2": "6x6 tact switch",
           "D1": "B5819W", "D2": "B5819W"}
STRIP = {10: ("C5146770", "X5511FV-10-C30D743-0743 round-hole 1x10"),
         6: ("C5146766", "X5511FV-06-C30D743-0743 round-hole 1x6"),
         1: ("C5146761", "X5511FV-01-C30D743-0743 round-hole 1x1")}


def cpu_strips(b):
    """CPU 插座 = 12 條圓孔排母：上下各兩排 1×10、左右各兩欄 1×6、內圈四角 1×1。"""
    u3 = b.FindFootprintByReference("U3")
    cx, cy = MM(u3.GetPosition().x), MM(u3.GetPosition().y)
    g = {}
    for p in u3.Pads():
        x, y = MM(p.GetPosition().x), MM(p.GetPosition().y)
        g[(round((x - cx) / 2.54 + 4.5), round((y - cy) / 2.54 + 4.5))] = (x, y)
    assert len(g) == 68, len(g)
    groups = []
    for j in (0, 1, 8, 9):                       # 整排 1×10（水平）
        groups.append((10, [g[(i, j)] for i in range(10)], 0))
    for i in (0, 1, 8, 9):                       # 左右 1×6（垂直）
        groups.append((6, [g[(i, j)] for j in range(2, 8)], 90))
    for k in ((2, 2), (7, 2), (2, 7), (7, 7)):   # 內圈四角
        groups.append((1, [g[k]], 0))
    assert sum(n for n, _, _ in groups) == 68
    out = []
    for k, (n, pts, rot) in enumerate(groups):
        x = sum(p[0] for p in pts) / n
        y = sum(p[1] for p in pts) / n
        out.append(("U3%s" % chr(ord("A") + k), n, x, y, rot))
    return out


def bom():
    b = pcbnew.LoadBoard(PCB)
    os.makedirs(JLC, exist_ok=True)
    rows, cpl = {}, []
    for fp in b.GetFootprints():
        r = fp.GetReference()
        if r not in LCSC:
            continue
        fpn = str(fp.GetFPID().GetLibItemName())
        key = (COMMENT.get(r, fp.GetValue()), fpn, LCSC[r])
        rows.setdefault(key, []).append(r)
        side = "Bottom" if fp.IsFlipped() else "Top"
        # 嘉立創要零件中心；KiCad 插件封裝（排針、USB、按鍵）原點在第 1 腳 → 取焊盤範圍中心
        bb = None
        for p in fp.Pads():
            pb = p.GetBoundingBox()
            if bb is None:
                bb = pb
            else:
                bb.Merge(pb)
        cpl.append((r, MM(bb.GetCenter().x), -MM(bb.GetCenter().y), side,
                    fp.GetOrientationDegrees() % 360))
    for ref, n, x, y, rot in cpu_strips(b):
        key = (STRIP[n][1], "PinSocket_1x%02d_P2.54mm_RoundHole" % n, STRIP[n][0])
        rows.setdefault(key, []).append(ref)
        cpl.append((ref, x, -y, "Top", rot))

    def natkey(r):
        import re
        m = re.match(r"([A-Z]+)(\d+)([A-Z]*)", r)
        return (m.group(1), int(m.group(2)), m.group(3)) if m else (r, 0, "")
    with open(os.path.join(JLC, "68k-nano_v4_BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (c, fpn, lc), refs in sorted(rows.items(), key=lambda kv: natkey(sorted(kv[1], key=natkey)[0])):
            w.writerow([c, ",".join(sorted(refs, key=natkey)), fpn, lc])
    with open(os.path.join(JLC, "68k-nano_v4_CPL.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r, x, y, s, rot in sorted(cpl, key=lambda t: natkey(t[0])):
            w.writerow([r, "%.3fmm" % x, "%.3fmm" % y, s, "%g" % rot])
    print("BOM lines:", len(rows), "| CPL parts:", len(cpl))


if __name__ == "__main__":
    {"check": check, "gerber": gerber, "bom": bom}[sys.argv[1]]()
