# 68k nano — PGA-68 / 4-layer edition

A hardware fork of **[68k nano](https://github.com/74hc595/68k-nano)**, Matt
Sarnoff's minimal single-board Motorola 68000 computer, **adapted to use a
PGA-68 packaged CPU (MC68HC000RC) instead of the original DIP-64**, and
re-laid-out on a **4-layer** board.

The electrical design — the memory map, glue logic, RAM/ROM/UART, the ROM
firmware, and all software — is Matt Sarnoff's original work, used here under the
BSD-3-Clause license (see below). **This fork only changes the CPU package and the
physical board layout; the schematic netlist is unchanged.**

> ⚠️ This is an unofficial derivative and is **not affiliated with, nor endorsed
> by, the original author.**

![v3 board — all four copper layers, x-ray view](PGA68/showcase/68k-nano_v3_xray.png)

▶ **Promo video: [Mandarin (4:11)](PGA68/showcase/68k-nano_promo.mp4) · [English (4:34)](PGA68/showcase/68k-nano_promo_en.mp4)**: 68000 history → Claude's role → v3 layout → v2 vs v3 → parts check → v4 SMD re-layout → v5 (HDMI + USB keyboard + microSD, RP2350A) layout → 3D orbit → mock-up of the finished computer → v3 → v4 → v5
· [layer-by-layer view](PGA68/showcase/68k-nano_v3_layers.png)
· [3D render (v3 bare board)](PGA68/showcase/68k-nano_v3_3d.png)
· [3D render (v4, assembled)](PGA68/showcase/68k-nano_v4_3d.png)

---

## What this fork changes

- **CPU package: DIP-64 → PGA-68.** New footprint `PadRows:MC68HC000_PGA68` whose
  **pad numbers equal the DIP-64 pin numbers**, so the existing `CPU_NXP_68000`
  schematic symbol and the entire netlist are reused unchanged.
- **4-layer stackup.** `F.Cu` / `B.Cu` carry all signals; **`In1.Cu` is a solid GND
  plane and `In2.Cu` a solid VCC plane — no signal track crosses either.** Power
  pins use thermal reliefs so the board stays hand-solderable.
- **v3 layout, rebuilt from the original upstream board.** The original 68k nano
  outline (127.0 × 90.8 mm) and part placement are kept; only the CPU changes —
  the PGA sits mid-height in the old DIP-64 column, rotated 180° (shortest
  ratsnest), with its decoupling caps beside it. All signals are auto-routed on the
  two outer layers (FreeRouting headless). Result, with JLCPCB-standard rules
  (0.254 mm signal / 0.6 mm power trace, 0.2 mm clearance, 0.6/0.3 mm via,
  0.3 mm copper-to-edge): **0 unconnected, 0 copper/clearance/edge DRC violations.**
- **Fixed v2 problems:** expansion-header silkscreen labels re-aligned with their
  pads (v2 had all 50 shifted by four pins), stale DIP-64 pin labels removed, the
  PGA's A1 orientation dot moved off its pad (it would have been clipped by the
  solder mask), and mounting holes changed to plain NPTH (the plated rings were
  0.19 mm from the board edge).
- **Verified pin-by-pin.** Every pad was checked two ways — (1) it carries the
  same net as the original DIP board, and (2) its physical grid location matches
  the Motorola M68000 datasheet PGA pinout (Fig 11-2). See `PGA68/verify_pins.py`.

## v4 — SMD version, assembled by JLCPCB — see [`v4_smd/`](v4_smd/)

Same circuit as v3, rebuilt with parts JLCPCB actually stocks so the whole board
can be assembled by JLCPCB; you only insert the CPU and two programmed ROMs.

- **Part swaps:** SRAM → CY62148ELL (TSOP-II-32), UART → TL16C550DPTR (LQFP-48),
  ROMs → SMD PLCC-32 sockets for user-programmed **SST39SF010A**, logic → SOIC,
  passives → 0805, oscillator → **10 MHz** 5032 SMD (the RC10's rated speed),
  CPU socket → 12 round-hole header strips forming the 10×10 grid (PGA-68 sockets
  are out of stock at JLCPCB).
- **Verified:** every pin that is wired on v3 maps to the same net on v4 by pin
  function (0 differences); DRC with JLCPCB rules (0.2/0.15 mm, 0.7/0.3 mm via,
  ≥0.5 mm hole spacing): 0 unconnected, 0 shorts/clearance/hole-spacing; inner
  layers carry no signal tracks.
- **Firmware must be built for 10 MHz** (`F_CPU=10000000`); prebuilt images are in
  `v4_smd/firmware_10MHz/` (U5 = odd/D0–D7, U7 = even/D8–D15).
- **Upload to JLCPCB:** `v4_smd/jlcpcb/` (Gerber zip, BOM, CPL). Check the
  placement preview for pin-1 / polarity before ordering.
- Report (中文): [`v4_smd/v4_佈局報告.md`](v4_smd/v4_佈局報告.md). The schematic is
  not updated for v4; the report has the pin mapping.

![v4 board — front copper, back copper, GND plane, silkscreen](v4_smd/v4_layers.png)

## This fork's additions — see [`PGA68/`](PGA68/)

> The notes in `PGA68/` are written in 中文 (Traditional Chinese).

| File | What it is |
|------|------------|
| `pin_mapping_DIP64_to_PGA68.md` | DIP-64 ↔ PGA-68 pin map + datasheet bottom-view chart |
| `verify_pins.py` | Pin-by-pin verification (netlist + datasheet placement) |
| `v3_佈局報告.md` | **v3** layout report — why it was redone, what changed, verification, JLCPCB order settings |
| `4層佈線完成報告.md` | v1/v2 routing report (superseded by v3) |
| `showcase/` | v3 board images (x-ray, per-layer, 3D render), the assembled v4 3D render, and the promo videos (Mandarin and English) |
| `convert_4layer.py`, `import_ses_4l.py`, `add_pours.py`, `maze_route_6.py`, `rebuild_pga_pcb.py` | The conversion / routing scripts |
| `顯示器擴充指南.md` | Adding a display (ESP32/FabGL serial terminal, or a bus video card) |
| `設計隨筆.md` | Design notes (compute-power irony, "smart peripheral" philosophy) |

Board files:

- **`68000sbc.kicad_pcb`** — the **v3** board, opens by default with the
  `68000sbc.kicad_pro` project. DRC-clean with JLCPCB rules; solid inner planes.
- **`v4_smd/68000sbc_v4.kicad_pcb`** — the **v4** SMD board (open
  `v4_smd/68000sbc_v4.kicad_pro`), for JLCPCB assembly.
- `68000sbc_v2.kicad_pcb`, `68000sbc_v1.kicad_pcb` — earlier layouts, kept for
  reference only (signals routed through the inner planes; v2 has misaligned
  expansion labels). Don't fab these.
- `68000sbc.sch` (schematic, shared), and the footprint
  `PadRows.pretty/MC68HC000_PGA68.kicad_mod`.

A reusable, board-agnostic version of the headless routing workflow also exists as
a Claude Code skill (`kicad-autoroute`); it is not part of this repo.

---

## The original design & full documentation

**Everything about how the computer actually works** — features, the memory map,
the bill of materials, how to build it, and the ROM firmware (boot process,
interactive command shell, serial loader, debugger, system-call API) — is from the
original project and is preserved unchanged here as
**[`README.original.md`](README.original.md)** (and `API.md`, `bom.txt`, `code/`).

- **Original project:** *68k nano* by **Matt Sarnoff** — <https://github.com/74hc595/68k-nano>
- <https://msarnoff.org> · [@txsector](https://twitter.com/txsector)

If you want to actually build and run this, **read `README.original.md` first** —
the part counts, firmware, and usage are all there. This PGA-68 board needs the
same BOM, just with a PGA-socketed `MC68HC000RC` (10 × 10-grid PGA-68 socket) in place of the DIP-64 CPU. A full
English purchasing list for *this* board — generated from the actual footprints,
with sockets, the 4-layer PCB spec, and build notes — is in **[`BOM.md`](BOM.md)**.

## License

BSD 3-Clause License — Copyright (c) 2020 Matt Sarnoff. See [`LICENSE`](LICENSE).

The PGA-68 conversion work added in this fork (the footprint, the `PGA68/` scripts
and notes, and the board re-layout) is contributed under the same BSD-3-Clause
terms.
