#!/usr/bin/env python3
"""v4：v3 → 全嘉立創零件（貼片）版。只做「換零件 + 照功能接網路 + 擺放 + 規則 + 內層平面」，不佈線。

    /usr/bin/python3 build_v4.py            # 輸出 work/68000sbc.kicad_pcb + .kicad_pro
零件與庫存見 PLAN.md；網路一律由 v3 的「腳位功能 → 網路」換算到新封裝的腳號。
"""
import json
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
V3_PCB = os.path.join(ROOT, "v3_work", "68000sbc.kicad_pcb")
V3_PRO = os.path.join(ROOT, "v3_work", "68000sbc.kicad_pro")
WORK = os.path.join(HERE, "work")
OUT_PCB = os.path.join(WORK, "68000sbc.kicad_pcb")
OUT_PRO = os.path.join(WORK, "68000sbc.kicad_pro")
KLIB = "/usr/share/kicad/footprints"
V4LIB = os.path.join(HERE, "V4.pretty")

# ---- 規則：嘉立創 4 層標準製程內 ---------------------------------------------
TRACK, CLR, VIA_D, VIA_DR = 0.2, 0.15, 0.7, 0.3   # via 0.7：FreeRouting 不管孔距，靠 via 尺寸撐出 ≥0.5mm 孔距
PWR_TRACK = 0.5
POWER_NETS = ["VCC", "GND", "Net-(J1-Pad1)", "Net-(J2-Pad3)"]
PLANE_INSET = 0.5
RULES = {"min_clearance": 0.15, "min_copper_edge_clearance": 0.3,
         "min_hole_clearance": 0.25, "min_hole_to_hole": 0.5,
         "min_through_hole_diameter": 0.3, "min_track_width": 0.15,
         "min_via_annular_width": 0.13, "min_via_diameter": 0.5}

# ---- 腳位功能表 ------------------------------------------------------------------
AT28C256_DIP28 = {1: "A14", 2: "A12", 3: "A7", 4: "A6", 5: "A5", 6: "A4", 7: "A3", 8: "A2",
                  9: "A1", 10: "A0", 11: "D0", 12: "D1", 13: "D2", 14: "GND", 15: "D3",
                  16: "D4", 17: "D5", 18: "D6", 19: "D7", 20: "CE", 21: "A10", 22: "OE",
                  23: "A11", 24: "A9", 25: "A8", 26: "A13", 27: "WE", 28: "VCC"}
SST39SF010A_PLCC32 = {1: "NC", 2: "A16", 3: "A15", 4: "A12", 5: "A7", 6: "A6", 7: "A5",
                      8: "A4", 9: "A3", 10: "A2", 11: "A1", 12: "A0", 13: "D0", 14: "D1",
                      15: "D2", 16: "GND", 17: "D3", 18: "D4", 19: "D5", 20: "D6", 21: "D7",
                      22: "CE", 23: "A10", 24: "OE", 25: "A11", 26: "A9", 27: "A8", 28: "A13",
                      29: "A14", 30: "NC", 31: "WE", 32: "VCC"}
TL16C550_DIP40 = {1: "D0", 2: "D1", 3: "D2", 4: "D3", 5: "D4", 6: "D5", 7: "D6", 8: "D7",
                  9: "RCLK", 10: "SIN", 11: "SOUT", 12: "CS0", 13: "CS1", 14: "CS2",
                  15: "BAUDOUT", 16: "XIN", 17: "XOUT", 18: "WR1", 19: "WR2", 20: "VSS",
                  21: "RD1", 22: "RD2", 23: "DDIS", 24: "TXRDY", 25: "ADS", 26: "A2", 27: "A1",
                  28: "A0", 29: "RXRDY", 30: "INTRPT", 31: "OUT2", 32: "RTS", 33: "DTR",
                  34: "OUT1", 35: "MR", 36: "CTS", 37: "DSR", 38: "DCD", 39: "RI", 40: "VCC"}
TL16C550D_PT48 = {"A0": 28, "A1": 27, "A2": 26, "ADS": 24, "BAUDOUT": 12, "CS0": 9, "CS1": 10,
                  "CS2": 11, "CTS": 38, "D0": 43, "D1": 44, "D2": 45, "D3": 46, "D4": 47,
                  "D5": 2, "D6": 3, "D7": 4, "DCD": 40, "DDIS": 22, "DSR": 39, "DTR": 33,
                  "INTRPT": 30, "MR": 35, "OUT1": 34, "OUT2": 31, "RCLK": 5, "RD1": 19,
                  "RD2": 20, "RI": 41, "RTS": 32, "RXRDY": 29, "SIN": 7, "SOUT": 8,
                  "TXRDY": 23, "VCC": 42, "VSS": 18, "WR1": 16, "WR2": 17, "XIN": 14, "XOUT": 15}
UART_UNUSED = {"XOUT", "DDIS", "TXRDY", "RXRDY"}        # v3 也是單腳網路（不接）
OSC_DIP14 = {1: "EN", 7: "GND", 8: "OUT", 14: "VCC"}
OSC_SMD4 = {1: "EN", 2: "GND", 3: "OUT", 4: "VCC"}

# ---- 擺放（中心座標 mm、角度）------------------------------------------------------
PLACE = {
    "U1": (51.5, 76.0, 0), "U2": (51.5, 96.0, 0), "X1": (51.5, 63.0, 0),
    "U4": (99.06, 62.0, 0), "U6": (121.92, 62.0, 0),
    "U5": (99.06, 101.6, 0), "U7": (121.92, 101.6, 0),
    "U8": (144.0, 62.0, 0),
    "D1": (48.5, 106.5, 0), "D2": (48.5, 109.5, 0),
    "R1": (55.0, 106.5, 0), "R2": (55.0, 109.5, 0), "R3": (55.0, 112.5, 0),
    "C11": (48.5, 112.5, 0), "C12": (151.0, 103.0, 0),
    "D3": (133.99, 113.67, 0), "D4": (140.97, 113.67, 0),
    "D5": (147.96, 113.67, 180), "D6": (154.94, 113.67, 0),   # D5 陰極(pad1)朝右接 R4
    # LED 限流電阻：直放在 LED 右邊，VCC 腳朝下（via 往下打，不擠在 LED 橫排裡）
    "R6": (136.94, 113.67, 270), "R5": (143.92, 113.67, 90),
    "R4": (150.91, 113.67, 90), "R7": (157.89, 113.67, 270),
}
for i, ref in enumerate(["R8", "R9", "R10", "R11", "R12", "R13"]):
    PLACE[ref] = (155.0, 52.0 + 2.2 * i, 0)

# 去耦電容 → (晶片, VCC 腳號)；C4/C5 給 CPU，另算
DECAP = {"C1": ("U1", "16"), "C2": ("X1", "4"), "C3": ("U2", "14"), "C6": ("U4", "32"),
         "C7": ("U5", "32"), "C8": ("U6", "32"), "C9": ("U7", "32"), "C10": ("U8", "42")}

# 新零件：(footprint 庫, 名稱, 數值)
SMD = {
    "U1": ("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "74HC139"),
    "U2": ("Package_SO", "SOIC-14_3.9x8.7mm_P1.27mm", "74HC14"),
    "U4": ("Package_SO", "TSOP-II-32_21.0x10.2mm_P1.27mm", "CY62148ELL-45ZSXI"),
    "U6": ("Package_SO", "TSOP-II-32_21.0x10.2mm_P1.27mm", "CY62148ELL-45ZSXI"),
    "U5": ("V4", "PLCC-32_Socket_SMD_CONNFLY_DS1032-32SS", "SST39SF010A (socket)"),
    "U7": ("V4", "PLCC-32_Socket_SMD_CONNFLY_DS1032-32SS", "SST39SF010A (socket)"),
    "U8": ("Package_QFP", "LQFP-48_7x7mm_P0.5mm", "TL16C550DPTR"),
    "X1": ("Oscillator", "Oscillator_SMD_EuroQuartz_XO53-4Pin_5.0x3.2mm", "10MHz 5V"),
    "D1": ("Diode_SMD", "D_SOD-123", "B5819W"), "D2": ("Diode_SMD", "D_SOD-123", "B5819W"),
}
for r in ["C%d" % i for i in range(1, 11)]:
    SMD[r] = ("Capacitor_SMD", "C_0805_2012Metric", "100nF")
for r in ("C11", "C12"):
    SMD[r] = ("Capacitor_SMD", "C_0805_2012Metric", "10uF")
for r in ("R1", "R2"):
    SMD[r] = ("Resistor_SMD", "R_0805_2012Metric", "10k")
for r in ("R3", "R4", "R5", "R6", "R7"):
    SMD[r] = ("Resistor_SMD", "R_0805_2012Metric", "1k")
for r in ("D3", "D4", "D5", "D6"):
    SMD[r] = ("LED_SMD", "LED_0805_2012Metric", None)     # 沿用原值（POWER/LED/CARD/HALT）


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def strip_copper(text):
    """字串層級刪掉頂層 (segment …)/(via …)/(zone …)（pcbnew 大量 Remove 會 segfault）。"""
    out, i, n = [], 0, len(text)
    heads = tuple("\n%s(%s%s" % (ind, kw, sep) for ind in ("\t", "  ")
                  for kw in ("segment", "via", "zone", "arc") for sep in (" ", "\n"))
    while i < n:
        j = min((k for k in (text.find(h, i) for h in heads) if k != -1), default=-1)
        if j == -1:
            out.append(text[i:])
            break
        out.append(text[i:j + 1])
        k = text.index("(", j)
        depth, instr = 0, False
        while True:
            c = text[k]
            if instr:
                if c == "\\":
                    k += 1
                elif c == '"':
                    instr = False
            elif c == '"':
                instr = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        i = k + 1
    return "".join(out)


def write_project():
    p = json.load(open(V3_PRO))
    p["board"]["design_settings"]["rules"].update(RULES)
    cls = p["net_settings"]["classes"]
    base = next(c for c in cls if c["name"] == "Default")
    base.update({"clearance": CLR, "track_width": TRACK, "via_diameter": VIA_D, "via_drill": VIA_DR})
    for c in cls:
        if c["name"] == "Power":
            c.update({"clearance": CLR, "track_width": PWR_TRACK, "via_diameter": VIA_D,
                      "via_drill": VIA_DR})
    json.dump(p, open(OUT_PRO, "w"), indent=2)


def load_fp(lib, name):
    path = V4LIB if lib == "V4" else os.path.join(KLIB, lib + ".pretty")
    f = pcbnew.FootprintLoad(path, name)
    assert f is not None, (lib, name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def main():
    os.makedirs(WORK, exist_ok=True)
    write_project()
    with open(V3_PCB) as f:
        txt = strip_copper(f.read())
    with open(OUT_PCB, "w") as f:
        f.write(txt)
    b = pcbnew.LoadBoard(OUT_PCB)
    print("after strip: tracks", len(b.GetTracks()), "zones", b.GetAreaCount())
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetLeft()) + PLANE_INSET, pcbnew.ToMM(bb.GetTop()) + PLANE_INSET
    x1, y1 = pcbnew.ToMM(bb.GetRight()) - PLANE_INSET, pcbnew.ToMM(bb.GetBottom()) - PLANE_INSET

    def net(name):
        n = b.FindNet(name)
        assert n is not None, name
        return n

    # v3 的 (ref, pad) → 網路名稱
    old = {}
    for fp in b.GetFootprints():
        old[fp.GetReference()] = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}

    NEW = {}

    def padxy(f, num):
        p = next(p for p in f.Pads() if p.GetNumber() == num)
        return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)

    def replace(ref, padnets, new_ref=None, keep=True):
        lib, name, val = SMD[new_ref or ref]
        f = load_fp(lib, name)
        b.Add(f)
        o = b.FindFootprintByReference(ref) if keep else None
        f.SetReference(new_ref or ref)
        f.SetValue(val if val else o.GetValue())
        if o is not None and not new_ref:
            f.SetPath(o.GetPath())
        x, y, r = PLACE.get(new_ref or ref, (0, 0, 0))     # 去耦電容稍後依晶片位置擺
        f.SetPosition(pt(x, y))
        f.SetOrientationDegrees(r)
        for p in f.Pads():
            nn = padnets.get(p.GetNumber())
            if nn:
                p.SetNet(net(nn))
        NEW[new_ref or ref] = f
        return f

    # 1. 同腳號的零件（SOIC = DIP 腳號；SRAM 控制/資料腳同號、位址腳可互換；2 腳被動件）
    same = ["U1", "U2", "U4", "U6", "D1", "D2", "D3", "D4", "D5", "D6"] + \
           ["C%d" % i for i in range(1, 13)] + ["R%d" % i for i in range(1, 8)]
    for ref in same:
        replace(ref, old[ref])

    # 2. ROM：AT28C256 DIP-28 → SST39SF010A PLCC-32（照功能；A15/A16 接地、WE# 接 VCC）
    for ref in ("U5", "U7"):
        func = {AT28C256_DIP28[int(k)]: v for k, v in old[ref].items()}
        assert func["WE"] == "VCC"
        func.update({"A15": "GND", "A16": "GND"})
        replace(ref, {str(k): func[f] for k, f in SST39SF010A_PLCC32.items() if f != "NC"})

    # 3. UART：DIP-40 → LQFP-48（照功能）
    func = {TL16C550_DIP40[int(k)]: v for k, v in old["U8"].items()}
    replace("U8", {str(TL16C550D_PT48[f]): n for f, n in func.items() if f not in UART_UNUSED})

    # 4. 振盪器：DIP-14 → SMD 4 腳；OE 接 VCC；刪 X2（同網路的替代封裝）
    func = {OSC_DIP14[int(k)]: v for k, v in old["X1"].items()}
    func["EN"] = "VCC"
    replace("X1", {str(k): func[f] for k, f in OSC_SMD4.items()})

    # 5. RN1（SIP-7 共腳 10k）→ R8–R13（0805 10k，pad1 = VCC）
    rn = old["RN1"]
    assert rn["1"] == "VCC"
    for i, pin in enumerate(["2", "3", "4", "5", "6", "7"]):
        SMD["R%d" % (8 + i)] = ("Resistor_SMD", "R_0805_2012Metric", "10k")
        replace("RN1", {"1": "VCC", "2": rn[pin]}, new_ref="R%d" % (8 + i), keep=False)

    # 6b. 去耦電容：pad1(VCC) 對齊晶片的 VCC 腳、放在晶片外框上方 1.5mm
    MM = pcbnew.ToMM
    for cap, (ic, pin) in DECAP.items():
        f, c = NEW[ic], NEW[cap]
        px = padxy(f, pin)[0]
        top = MM(f.GetBoundingBox(False, False).GetTop())
        c.SetOrientationDegrees(0)
        c.SetPosition(pt(px + 0.95, top - 1.5))
    #     CPU：放在 PGA 中間無腳區，靠近 VCC 腳（往中心推兩格 = 5.08mm）
    cpu = next(f for f in b.GetFootprints() if f.GetReference() == "U3")
    cx, cy = MM(cpu.GetPosition().x), MM(cpu.GetPosition().y)
    for cap, pin in (("C4", "14"), ("C5", "49")):
        qx, qy = padxy(cpu, pin)
        dx, dy = cx - qx, cy - qy
        if abs(dx) > abs(dy):           # 腳在左/右排 → 往水平方向推，電容直放
            x, y, r = qx + 5.08 * (1 if dx > 0 else -1), qy, 90
        else:
            x, y, r = qx, qy + 5.08 * (1 if dy > 0 else -1), 0
        c = NEW[cap]
        c.SetOrientationDegrees(r)
        c.SetPosition(pt(x, y))
        print(cap, "near U3 pin", pin, (round(qx, 2), round(qy, 2)), "->", (round(x, 2), round(y, 2)), r)

    # 6. 刪掉被換掉的舊 footprint（換掉的 ref 現在各有兩個：舊的先出現）
    replaced = set(same) | {"U5", "U7", "U8", "X1"}
    seen = set()
    new_ids = {f.m_Uuid.AsString() for f in NEW.values()}
    for fp in list(b.GetFootprints()):
        r = fp.GetReference()
        if r in ("X2", "RN1"):
            b.Remove(fp)
        elif r in replaced:
            if fp.m_Uuid.AsString() not in new_ids:
                b.Remove(fp)
            else:
                seen.add(r)
    assert seen == replaced, replaced - seen

    # SWIG：Remove 之後同一行程內的 pcbnew 物件會變成未轉型 → 存檔，後段換新行程做
    pcbnew.SaveBoard(OUT_PCB, b)
    subprocess.run([sys.executable, os.path.abspath(__file__), "phase2"], check=True)


def phase2():
    b = pcbnew.LoadBoard(OUT_PCB)
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetLeft()) + PLANE_INSET, pcbnew.ToMM(bb.GetTop()) + PLANE_INSET
    x1, y1 = pcbnew.ToMM(bb.GetRight()) - PLANE_INSET, pcbnew.ToMM(bb.GetBottom()) - PLANE_INSET

    def net(name):
        return b.FindNet(name)


    # 7. 4 層；內層 power（FreeRouting 不在上面走訊號）；PTH 去掉內層未連接焊環
    b.SetCopperLayerCount(4)
    b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                p.SetRemoveUnconnected(True)
                p.SetKeepTopBottom(True)

    # 綠漆最小橋寬：LQFP 0.5mm 間距的綠漆橋約 0.1mm（嘉立創綠色可做 0.1mm）
    b.GetDesignSettings().m_SolderMaskMinWidth = mm(0.08)

    # 8. 內層平面：In1 = GND、In2 = VCC，熱焊盤
    for layer, nn in ((pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "VCC")):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNetCode(net(nn).GetNetCode())
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.4))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(pt(x, y))
        b.Add(z)

    pcbnew.SaveBoard(OUT_PCB, b)
    p = json.load(open(OUT_PRO))
    p["board"]["design_settings"]["rules"].update(RULES)
    json.dump(p, open(OUT_PRO, "w"), indent=2)
    print("saved", OUT_PCB, "footprints", len(b.GetFootprints()))


if __name__ == "__main__":
    phase2() if sys.argv[1:] == ["phase2"] else main()
