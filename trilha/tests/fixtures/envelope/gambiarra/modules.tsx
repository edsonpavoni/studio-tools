// The bench's own modules, soldered FLAT on the base (Edson 2026-10-30 21:32: "lets solder things flat as much as we can").
// Each module lies on the base and its own through-holes are joined to the base's pads with short pin stubs.
//
// ⚠ SOURCES (trilha BACKLOG 0.3 ★, "every pin carries its source"):
//   - pin ORDER: from each module's own silkscreen (photos named below) = `silkscreen (photo)`.
//   - pad POSITIONS and OUTLINES: GUESS. Not measured yet. They are drawn here so the board can be placed and routed,
//     and they must be replaced by caliper numbers (cravado ledger) before a single hole is cut. The silkscreen says GUESS.
import type { ChipProps } from "@tscircuit/props"

const ph = (hint: string, x: number, y: number, d = 1.0, od = 1.9) => (
  <platedhole key={hint} portHints={[hint]} pcbX={`${x}mm`} pcbY={`${y}mm`} shape="circle" holeDiameter={`${d}mm`} outerDiameter={`${od}mm`} />
)
const box = (w: number, h: number) => (
  <silkscreenpath route={[{ x: -w / 2, y: h / 2 }, { x: w / 2, y: h / 2 }, { x: w / 2, y: -h / 2 }, { x: -w / 2, y: -h / 2 }, { x: -w / 2, y: h / 2 }]} />
)

// Waveshare SN65HVD230 CAN board, THROUGH-HOLE (Edson 2026-11-03: single-sided board, every part on the blank face, legs through, soldered on the copper face).
// The module's right-angle header is replaced by a STRAIGHT 4-pin strip, and the freed terminal holes get two short pins.
// MEASURED (Edson, calipers, 2026-11-02): board 27 x 10.6, 1.6 thick, CANH-CANL holes 5.1 apart. SILKSCREEN (photos dtmf-2026-11-02_15-43-04 / -08):
// header 3.3V · GND · CAN RX · CAN TX at 2.54; CANL left / CANH right seen from the front with the header at the bottom.
// MEASURED (Edson, calipers, 2026-11-03 22:39): header hole centres 3.2 mm in from their short edge, terminal holes 3.2 mm in from the other. Hole spacing across the width is still 2.54 / 5.1 (the x of the header row is assumed centred).
// SEEN FROM THE BACK (Edson 11-03 23:41: every module hangs with its flat BACK against our board, components down, nothing touching): so the front-view
// order is MIRRORED in x here: 3V3 at +x ... TX at -x, CANL at +x, CANH at -x. The straight strip's plastic sits on the BACK (long pins up into our board), the short pins are soldered on the front.
// Origin = board centre, length along y, header end at -y. 2-pin CAN header beside the terminal not used.
const canPins = { pin1: ["V3V3"], pin2: ["GND"], pin3: ["CAN_RX"], pin4: ["CAN_TX"], pin5: ["CANL"], pin6: ["CANH"] } as const
export const CanModule = (props: ChipProps<typeof canPins>) => (
  <chip
    pinLabels={canPins}
    manufacturerPartNumber="Waveshare SN65HVD230 CAN Board, terminal removed, straight header (27 x 10.6, measured; pad positions photo-scaled GUESS)"
    footprint={
      <footprint>
        {ph("pin1", 3.81, -10.3)}{ph("pin2", 1.27, -10.3)}{ph("pin3", -1.27, -10.3)}{ph("pin4", -3.81, -10.3)}
        {ph("pin5", 2.55, 10.3, 1.3, 2.4)}{ph("pin6", -2.55, 10.3, 1.3, 2.4)}
        {box(10.6, 27)}
        <silkscreentext text="CAN" pcbX="0mm" pcbY="0mm" fontSize="1.2mm" />
      </footprint>
    }
    {...props}
  />
)

// USB-C PD trigger "HW-448 / PDSink <303PDSinkC1>" set to 15 V, TERMINAL REMOVED (Edson 2026-11-02/03). MEASURED (Edson, calipers): board 28 x 11,
// 9.6 mm tall without the terminal (red DIP switch / USB-C), freed output holes 5.2 centre to centre. SILKSCREEN (back, photo dtmf-2026-11-02_16-18-41):
// GND left, VBUS right seen from the back with the USB-C at the top. The module hangs BELOW the board with its flat BACK UP against it (Edson: hang
// height measured from the flat back), so from the copper face we see the BACK, USB-C pointing down (-y): the back photo turned 180 deg, GND at +x, VBUS at -x
// (FIXED 2026-11-03 23:36: it was drawn the other way round. To verify with the meter before power.). Hole centres 4 mm from the short end opposite the USB-C (measured, Edson 2026-11-03 22:39); the x of the two holes (±2.6) is a photo-scaled GUESS. The DIP switch's pins stick out the
// BACK ~2 mm: that face lies on our board, so keep copper clear under it (OPEN, not drawn yet).
const pdPins = { pin1: ["VOUT_P"], pin2: ["VOUT_N"] } as const
export const PdModule = (props: ChipProps<typeof pdPins>) => (
  <chip
    pinLabels={pdPins}
    manufacturerPartNumber="HW-448 USB-C PD sink trigger, 15 V, terminal removed (28 x 11, 9.6 tall, measured; hole position GUESS)"
    footprint={
      <footprint>
        {ph("pin1", -2.6, 10, 1.3, 2.4)}{ph("pin2", 2.6, 10, 1.3, 2.4)}
        {box(11, 28)}
        <silkscreentext text="USB-C ↓" pcbX="0mm" pcbY="-11mm" fontSize="1mm" />
        <silkscreentext text="PD" pcbX="0mm" pcbY="0mm" fontSize="1.2mm" />
      </footprint>
    }
    {...props}
  />
)

// AITRIP MP1584EN buck (drawer: 8 bought May 2025), set to 5.0 V for the XIAO's 5V pad (the XIAO needs 5 V; the PD gives 15).
// Pads at the four corners: IN+ IN− on one end, OUT+ OUT− on the other (to be read off the module). Positions: GUESS (~22 x 17).
const buckPins = { pin1: ["IN_P"], pin2: ["IN_N"], pin3: ["OUT_P"], pin4: ["OUT_N"] } as const
export const BuckModule = (props: ChipProps<typeof buckPins>) => (
  <chip
    pinLabels={buckPins}
    manufacturerPartNumber="MP1584EN buck module set to 5.0 V (GUESS footprint)"
    footprint={
      <footprint>
        {ph("pin1", -9.5, 6.5, 1.0, 2.0)}{ph("pin2", -9.5, -6.5, 1.0, 2.0)}{ph("pin3", 9.5, 6.5, 1.0, 2.0)}{ph("pin4", 9.5, -6.5, 1.0, 2.0)}
        {box(22, 17)}
        <silkscreentext text="5V BUCK GUESS" pcbX="0mm" pcbY="0mm" fontSize="1.1mm" />
      </footprint>
    }
    {...props}
  />
)

// Bulk electrolytic, 470 uF 25 V radial, Tnisesm 8x12 (Edson's calipers 2026-11-03: body Ø8.1 x 12.9, lead pitch 3.5).
// LYING UNDER the board along -y (Edson 2026-11-04 01:22: "lie it down on the bottom of the board, just make the legs longer"): legs bent 90° with a LONG leg run
// (the body floats ~1.5 mm under the board, not touching it), through the holes, soldered on the top copper. Hang: 1.5 + Ø8.1 = 9.6 under the underside (room 11).
// ORIGIN = BODY CENTRE (Nov 4, so the 3D box and the plan agree): holes at (±1.75, +6), body 8.1 x 14 from y -7 to +7. Pin1 POS at -x.
const capPins = { pin1: ["POS"], pin2: ["NEG"] } as const
export const BulkCap = (props: ChipProps<typeof capPins>) => (
  <chip
    pinLabels={capPins}
    manufacturerPartNumber="470uF 25V radial D8.1 x 12.9, P3.5, lying under the board, long legs (Tnisesm, ordered)"
    footprint={
      <footprint>
        {ph("pin1", -1.75, 6, 0.8, 1.8)}{ph("pin2", 1.75, 6, 0.8, 1.8)}
        <silkscreenpath route={[{ x: -4.05, y: 7 }, { x: 4.05, y: 7 }, { x: 4.05, y: -7 }, { x: -4.05, y: -7 }, { x: -4.05, y: 7 }]} />
        <silkscreentext text="+ (long leg)" pcbX="-1.75mm" pcbY="3mm" fontSize="0.9mm" />
      </footprint>
    }
    {...props}
  />
)

// Schottky diode, 1N5819 (40 V 1 A, DO-41 axial), buck OUT+ -> XIAO 5V pad: a USB plug-in for rescue can't back-feed VBUS into
// the buck or the PD (Edson 2026-11-01 05:35 via ss: one cable at the sculpture, the 15 V PD only; HARDWARE-BRIEF Oct 23 back-feed note).
// ~0.3-0.45 V drop: set the MP1584 to 5.3 V so the XIAO sees ~4.9-5.0. Leads bent flat onto the pads (copper face). Lead pitch 10.16.
const dPins = { pin1: ["A"], pin2: ["K"] } as const
export const Schottky = (props: ChipProps<typeof dPins>) => (
  <chip
    pinLabels={dPins}
    manufacturerPartNumber="1N5819 DO-41 (to buy or from the drawer)"
    footprint={
      <footprint>
        {ph("pin1", -5.08, 0, 1.0, 2.0)}{ph("pin2", 5.08, 0, 1.0, 2.0)}
        {box(5, 2.4)}
        <silkscreenpath route={[{ x: 1.8, y: 1.35 }, { x: 1.8, y: -1.35 }]} />
      </footprint>
    }
    {...props}
  />
)

// End/home microswitch, soldered STANDING on the board's edge, lever up (Edson 2026-11-02 12:08 via cravado: "let's put the sensor
// on top of the board not on side of it"). Studio part microswitch-sub-lever (cravado; Edson's calipers Oct 30): body 12.9 x 5.8 x 6,
// 3 pins at 5.0 pitch, 3 long. Pin ORDER from the switch body's own print: C (lever-hinge end) · NO (middle) · NC (far end).
// Only C and NC are wired (NC to the GPIO with the internal pull-up: fail-safe); NO is soldered for strength. Held by its 3 pins only
// (its two Ø2 holes are horizontal when it stands): the drum's finger only brushes the lever, the hard stop is on the base.
const swPins = { pin1: ["C"], pin2: ["NO"], pin3: ["NC"] } as const
export const MicroSwitch = (props: ChipProps<typeof swPins>) => (
  <chip
    pinLabels={swPins}
    manufacturerPartNumber="microswitch-sub-lever (studio part, cravado)"
    footprint={
      <footprint>
        {ph("pin1", 0, 5, 1.0, 2.0)}{ph("pin2", 0, 0, 1.0, 2.0)}{ph("pin3", 0, -5, 1.0, 2.0)}
        {box(5.8, 12.9)}
        <silkscreentext text="C" pcbX="-2mm" pcbY="5mm" fontSize="0.9mm" />
        <silkscreentext text="NC" pcbX="-2mm" pcbY="-5mm" fontSize="0.9mm" />
      </footprint>
    }
    {...props}
  />
)
