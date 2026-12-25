#!/usr/bin/env python3
"""產生 CONNFLY DS1032-32SSKT1LA（PLCC-32 SMD 插座，LCSC C72280）footprint。
尺寸取自原廠圖 C-DS1032-XSSXXXX-C 的 Recommend PCB layout（32 腳列）：
  焊盤 0.76 × 1.92 mm、間距 1.27；側排中心 x = ±(7.62/2 + 1.75) = ±5.56
  上下排中心 y = ±(10.16/2 + 1.75) = ±6.83；本體 A × B = 17.78 × 20.32
腳號同 PLCC-32：上排 4 3 2 1 32 31 30（1 在正中）、左 5–13、下 14–20、右 21–29。"""
P, W, L = 1.27, 0.76, 1.92
SX, SY = 7.62 / 2 + 1.75, 10.16 / 2 + 1.75
BW, BH = 17.78, 20.32
pads = []
for i, n in enumerate([4, 3, 2, 1, 32, 31, 30]):           # 上排（左→右）
    pads.append((n, -3 * P + i * P, -SY, W, L))
for i, n in enumerate(range(5, 14)):                        # 左排（上→下）
    pads.append((n, -SX, -4 * P + i * P, L, W))
for i, n in enumerate(range(14, 21)):                       # 下排（左→右）
    pads.append((n, -3 * P + i * P, SY, W, L))
for i, n in enumerate(range(21, 30)):                       # 右排（下→上）
    pads.append((n, SX, 4 * P - i * P, L, W))
assert sorted(p[0] for p in pads) == list(range(1, 33))
hx, hy = BW / 2, BH / 2
o = ['(footprint "PLCC-32_Socket_SMD_CONNFLY_DS1032-32SS" (version 20240108) (generator "v4")',
     '  (layer "F.Cu")',
     '  (descr "PLCC-32 SMD socket, CONNFLY DS1032-32SSKT1LA (LCSC C72280), land pattern per vendor drawing")',
     '  (attr smd)',
     '  (property "Reference" "REF**" (at 0 %.2f 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))' % (-hy - 1.2),
     '  (property "Value" "PLCC-32_Socket" (at 0 %.2f 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))' % (hy + 1.2)]
c = 1.6   # 左上切角（插座本體的方向角）
silk = [(-hx + c, -hy), (hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy + c), (-hx + c, -hy)]
for (x0, y0), (x1, y1) in zip(silk, silk[1:]):
    o.append('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))' % (x0, y0, x1, y1))
    o.append('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.1) (type solid)) (layer "F.Fab"))' % (x0, y0, x1, y1))
o.append('  (fp_circle (center 0 %.3f) (end 0.35 %.3f) (stroke (width 0.12) (type solid)) (fill solid) (layer "F.SilkS"))' % (-hy + 1.1, -hy + 1.1))  # 腳 1 標記（上排正中外側）
cy = 0.25
o.append('  (fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))' % (-hx - cy, -hy - cy, hx + cy, hy + cy))
for n, x, y, w, h in pads:
    o.append('  (pad "%d" smd rect (at %.3f %.3f) (size %.2f %.2f) (layers "F.Cu" "F.Paste" "F.Mask"))' % (n, x, y, w, h))
o.append('  (fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))')
o.append(')')
open("V4.pretty/PLCC-32_Socket_SMD_CONNFLY_DS1032-32SS.kicad_mod", "w").write("\n".join(o) + "\n")
print("ok", len(pads), "pads")
