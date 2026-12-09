// HUB cap, one at each end of the board (Edson 2026-11-03 23:21; footprint from cravado's table 23:24). It lies on the UNDERSIDE of the +7 board;
// the cable ends rise through unplated 0.9 holes (ring 2.0) and are soldered on the TOP copper. TWO STAGGERED ROWS, 2.2 apart in x, offset 1.27 in y:
//   OUTER row (toward the motor, wires exit outward): 7 pads at |x| 46.70, y -7.62 .. +7.62 step 2.54: +15V, GND(power), CAN_H, GND(CAN), CAN_L, +5V (S plug pin 2), GND(S plug pin 1)
//   INNER row (toward the centre, wires exit inward, the links to the other hub): 8 pads at |x| 44.50, y -8.89 .. +8.89 step 2.54 (I1..I8)
//   2 peg holes Ø1.7 unplated at |x| 45.60, y ±11.50; cap body |x| 42.50..48.70, y ±13.55, 2.8 high. Untested shape: tie the cable bundles too.
// The RIGHT hub is as listed; the LEFT hub is the same with x mirrored (same y order). Origin = the board centre; no rotation.
import type { ChipProps } from "@tscircuit/props"

const labels = {
  pin1: ["VMOT"], pin2: ["GND_P"], pin3: ["CANH_M"], pin4: ["GND_C"], pin5: ["CANL_M"], pin6: ["V5_M"], pin7: ["GND_S"],
  pin8: ["I1"], pin9: ["I2"], pin10: ["I3"], pin11: ["I4"], pin12: ["I5"], pin13: ["I6"], pin14: ["I7"], pin15: ["I8"],
} as const
// PITCH 3.2 along y, rows 3.0 apart in x, staggered 1.6 (trilha 11-03 23:40): at 2.54 / 2.2 the copper gap between two rings is only 0.54, and a trace needs 0.3 + 2 x 0.3 = 0.9 to pass, so no trace could leave the OUTER pads. Now every neighbouring ring is 1.4 apart.
const outerY = [-9.6, -6.4, -3.2, 0, 3.2, 6.4, 9.6]
const innerY = [-11.2, -8, -4.8, -1.6, 1.6, 4.8, 8, 11.2]

const make = (s: 1 | -1, mpn: string) => (props: ChipProps<typeof labels>) => (
  <chip
    pinLabels={labels}
    manufacturerPartNumber={mpn}
    footprint={
      <footprint>
        {outerY.map((y, i) => i === 6 || (s === -1 && i === 5) ? null : (
          <platedhole key={`o${i}`} portHints={[`pin${i + 1}`]} pcbX={`${s * 46.7}mm`} pcbY={`${y}mm`} shape="circle" holeDiameter="0.9mm" outerDiameter="2.0mm" />
        ))}
        {innerY.map((y, i) => (
          <platedhole key={`i${i}`} portHints={[`pin${i + 8}`]} pcbX={`${s * 43.7}mm`} pcbY={`${y}mm`} shape="circle" holeDiameter="0.9mm" outerDiameter="2.0mm" />
        ))}
        <hole pcbX={`${s * 45.2}mm`} pcbY="-13.9mm" diameter="1.7mm" />
        <hole pcbX={`${s * 45.2}mm`} pcbY="13.9mm" diameter="1.7mm" />
        <silkscreenpath route={[{ x: s * 42.5, y: 15.6 }, { x: s * 48.7, y: 15.6 }, { x: s * 48.7, y: -15.6 }, { x: s * 42.5, y: -15.6 }, { x: s * 42.5, y: 15.6 }]} />
      </footprint>
    }
    {...props}
  />
)
export const HubRight = make(1, "wire-cone HUB cap, right (printed, cravado)")
export const HubLeft = make(-1, "wire-cone HUB cap, left (printed, cravado)")
