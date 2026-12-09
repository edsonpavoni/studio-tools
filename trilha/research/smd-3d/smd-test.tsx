export default () => (
  <board width="40mm" height="30mm">
    <resistor name="R1" resistance="10k" footprint="0603" pcbX={-12} pcbY={8} />
    <resistor name="R2" resistance="10k" footprint="0805" pcbX={-12} pcbY={3} />
    <capacitor name="C1" capacitance="100nF" footprint="0402" pcbX={-12} pcbY={-2} />
    <chip name="U1" footprint="soic8" pcbX={0} pcbY={8} />
    <chip name="U2" footprint="sot23" pcbX={0} pcbY={-2} />
    <chip name="U3" footprint="qfn16_w3_h3_p0.5mm" pcbX={10} pcbY={8} />
    <chip name="U4" footprint="tssop14" pcbX={10} pcbY={-4} />
    <led name="D1" footprint="0603" pcbX={-12} pcbY={-8} />
    <chip name="J1" footprint="pinrow4_p2.54" pcbX={0} pcbY={-11} />
    <chip name="U5" footprint="sot223" pcbX={-3} pcbY={-6} pcbRotation={90} />
  </board>
)
