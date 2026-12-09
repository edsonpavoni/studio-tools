// Sunrise/Sunset · the GAMBIARRA board (trilha, 2026-10-30): the bench's own modules on one round base cut on the B6.
// Edson, 2026-10-30: "one official version of the gambiarra electronics, that uses the boards we have + a base board cut on the B6".
//
// DECIDED (the interview, Oct 30 21:19-22:02):
//   - Board: a circle Ø95, FR4 1.6 single-sided, 20 mm overall with parts (cravado v5.20), "inside the sculpture, behind disk and
//     ribbons, on top of the base"; 4 x M3 Ø3.2 at (±38, ±18) from the centre, onto printed bosses with heat-set inserts (base v5.11).
//   - Everything soldered FLAT: the XIAO by its castellated edge (xiao.tsx), the modules lying on the base with pin stubs (parts/modules.tsx).
//   - Cables soldered to pads under cravado's wire-cone caps (BOARD-GUIDE): per motor 2-core power, 3-core CAN in the driver's
//     own order (GDJ4 manual p.5: CAN_H · GND · CAN_L), 3-core end switches (GND · end 1 · end 2, NC contacts: fail-safe).
//   - USB-C of the PD trigger and of the XIAO at the bottom edge (6 o'clock): the only way in with the disc on (cravado).
//   - One home switch per drum, soldered STANDING at the board's side edge, lever up (Edson 11-02 12:08): SW_L (-41, 0), SW_R (41, 0).
//     The drum's finger passes over the edge at z 19-25 and presses the lever; the hard stop is on the base.
// ADDED by trilha (the board does not work without it): a 15 -> 5 V buck (MP1584EN module, in the drawer) for the XIAO's 5V pad.
//   D_5V (1N5819) between the buck and the XIAO's 5V pad: a USB plug-in for rescue cannot back-feed the buck or the PD (Edson 11-01 05:35:
//   one cable at the sculpture, the 15 V PD only). Set the buck to 5.3 V (the diode drops ~0.35 V).
// GUESS: every module footprint's pad positions (parts/modules.tsx) until measured (cravado). Pin ORDERS are from the silkscreens.
//
// Pins (the rev 3h assignment, by side): CAN TX D6 GPIO43, RX D7 GPIO44 · switches left D3 GPIO4 / D4 GPIO5, right D10 GPIO9 / D5 GPIO6
// (internal pull-ups, LOW = in the run, HIGH = at the end or a broken wire) · free: D0, D1, D2 (strapping), D8, D9.
// Switch 1 = the −90 pay-out end (wound in), switch 2 = the +110 pay-out end, on both drums (trilha 22:07, same as rev 3h).
// No RC filter here (rev 3h has 1k + 100 nF): this board keeps to the drawer's parts; add one if cable noise near the motors shows.
import { XiaoEsp32S3Smd, XiaoEsp32S3Dip } from "./xiao"
import { WireCone2 } from "./parts/wirecone2"
import { WireCone3 } from "./parts/wirecone3"
import { HubLeft, HubRight } from "./parts/hubcap"
import { CanModule, PdModule, BuckModule, BulkCap, Schottky, MicroSwitch } from "./parts/modules"

const outline = [   // FINAL outline, reviewed against the base (cravado, Edson 15:09): band 139.6 x 36, ends r 31 around the motor axes, the stop posts come through NOTCHES at the curved ends, wall-screw notches r 6
    { x: -69.760, y: -18.000 },
    { x: -68.030, y: -15.290 },
    { x: -66.970, y: -13.250 },
    { x: -65.940, y: -10.810 },
    { x: -65.220, y: -8.630 },
    { x: -64.670, y: -6.430 },
    { x: -64.280, y: -4.180 },
    { x: -64.080, y: -2.290 },
    { x: -64.000, y: 0.390 },
    { x: -64.110, y: 2.670 },
    { x: -64.390, y: 4.930 },
    { x: -64.930, y: 7.540 },
    { x: -65.560, y: 9.720 },
    { x: -66.210, y: 11.510 },
    { x: -67.310, y: 13.940 },
    { x: -68.600, y: 16.260 },
    { x: -69.760, y: 18.000 },
    { x: -59.900, y: 18.000 },
    { x: -63.660, y: 16.230 },
    { x: -64.090, y: 15.790 },
    { x: -64.240, y: 15.480 },
    { x: -64.320, y: 15.050 },
    { x: -64.230, y: 14.470 },
    { x: -63.290, y: 12.280 },
    { x: -62.370, y: 9.570 },
    { x: -61.840, y: 7.520 },
    { x: -61.360, y: 5.060 },
    { x: -61.190, y: 4.710 },
    { x: -60.890, y: 4.380 },
    { x: -60.520, y: 4.150 },
    { x: -60.090, y: 4.040 },
    { x: -54.520, y: 4.890 },
    { x: -53.890, y: 5.300 },
    { x: -53.540, y: 5.940 },
    { x: -53.500, y: 6.460 },
    { x: -53.840, y: 8.380 },
    { x: -54.690, y: 11.810 },
    { x: -55.760, y: 14.980 },
    { x: -56.390, y: 16.540 },
    { x: -57.090, y: 18.000 },
    { x: -3.970, y: 18.000 },
    { x: -3.200, y: 17.420 },
    { x: -2.310, y: 16.960 },
    { x: -1.160, y: 16.610 },
    { x: -0.160, y: 16.500 },
    { x: 1.160, y: 16.610 },
    { x: 2.150, y: 16.900 },
    { x: 3.200, y: 17.420 },
    { x: 3.970, y: 18.000 },
    { x: 57.090, y: 18.000 },
    { x: 56.540, y: 16.890 },
    { x: 55.830, y: 15.170 },
    { x: 54.800, y: 12.180 },
    { x: 53.880, y: 8.570 },
    { x: 53.510, y: 6.540 },
    { x: 53.510, y: 6.090 },
    { x: 53.650, y: 5.640 },
    { x: 53.890, y: 5.300 },
    { x: 54.520, y: 4.890 },
    { x: 59.800, y: 4.040 },
    { x: 60.310, y: 4.080 },
    { x: 60.710, y: 4.250 },
    { x: 61.070, y: 4.550 },
    { x: 61.360, y: 5.060 },
    { x: 61.740, y: 7.080 },
    { x: 62.410, y: 9.710 },
    { x: 63.180, y: 11.990 },
    { x: 64.230, y: 14.470 },
    { x: 64.320, y: 14.900 },
    { x: 64.180, y: 15.620 },
    { x: 63.990, y: 15.930 },
    { x: 63.660, y: 16.230 },
    { x: 59.900, y: 18.000 },
    { x: 69.760, y: 18.000 },
    { x: 68.600, y: 16.260 },
    { x: 67.310, y: 13.940 },
    { x: 66.210, y: 11.510 },
    { x: 65.560, y: 9.720 },
    { x: 64.930, y: 7.540 },
    { x: 64.390, y: 4.930 },
    { x: 64.110, y: 2.670 },
    { x: 64.000, y: 0.390 },
    { x: 64.080, y: -2.290 },
    { x: 64.330, y: -4.540 },
    { x: 64.750, y: -6.800 },
    { x: 65.330, y: -8.990 },
    { x: 66.210, y: -11.510 },
    { x: 67.140, y: -13.600 },
    { x: 68.600, y: -16.260 },
    { x: 69.760, y: -18.000 },
    { x: 67.870, y: -18.000 },
    { x: 66.930, y: -16.960 },
    { x: 65.840, y: -16.210 },
    { x: 64.590, y: -15.710 },
    { x: 63.160, y: -15.500 },
    { x: 61.840, y: -15.610 },
    { x: 60.420, y: -16.080 },
    { x: 59.200, y: -16.850 },
    { x: 58.660, y: -17.350 },
    { x: 58.130, y: -18.000 },
    { x: -58.130, y: -18.000 },
    { x: -59.070, y: -16.960 },
    { x: -60.160, y: -16.210 },
    { x: -61.410, y: -15.710 },
    { x: -62.840, y: -15.500 },
    { x: -64.160, y: -15.610 },
    { x: -65.580, y: -16.080 },
    { x: -66.800, y: -16.850 },
    { x: -67.340, y: -17.350 },
    { x: -67.870, y: -18.000 },
]

export default () => (
  <board outline={outline} layers={1} routingDisabled>
    <XiaoEsp32S3Dip name="U1" pcbX={20} pcbY={-4} pcbRotation={180} />
    <PdModule name="U_PD" pcbX={0} pcbY={-3.2} />
    <CanModule name="U_CAN" pcbX={-15} pcbY={3} pcbRotation={180} />
    <Schottky name="D_5V_R" pcbX={13} pcbY={9} pcbRotation={180} />
    <BulkCap name="C_BULK" pcbX={-27} pcbY={0} pcbRotation={0} />
    <MicroSwitch name="SW_L" pcbX={-51} pcbY={0} pcbRotation={180} />
    <MicroSwitch name="SW_R" pcbX={51} pcbY={0} pcbRotation={180} />
    <HubLeft name="HL" pcbX={0} pcbY={0} />
    <HubRight name="HR" pcbX={0} pcbY={0} />
    <hole name="H1" diameter="3.2mm" pcbX={-38} pcbY={-11} />
    <hole name="H2" diameter="3.2mm" pcbX={38} pcbY={-11} />
    <hole name="H3" diameter="3.2mm" pcbX={38} pcbY={11} />
    <hole name="H4" diameter="3.2mm" pcbX={-38} pcbY={11} />
    <trace from=".U_PD > .VOUT_P" to="net.VMOT" />
    <trace from=".C_BULK > .POS" to="net.VMOT" />
    <trace from=".HL > .VMOT" to="net.VMOT" />
    <trace from=".HL > .I6" to="net.VMOT" />
    <trace from=".HR > .VMOT" to="net.VMOT_R" />
    <trace from=".HR > .I6" to="net.VMOT_R" />
    <trace from=".HL > .GND_P" to="net.GND_L" />
    <trace from=".HR > .GND_P" to="net.GND_R" />
    <trace from=".HL > .GND_C" to="net.GND_L" />
    <trace from=".HR > .GND_C" to="net.GND_R" />
    <trace from=".U_PD > .VOUT_N" to="net.GND_L" />
    <trace from=".C_BULK > .NEG" to="net.GND_L" />
    <trace from=".U_CAN > .GND" to="net.GND_L" />
    <trace from=".SW_L > .C" to="net.GND_L" />
    <trace from=".HL > .I3" to="net.GND_L" />
    <trace from=".U1 > .GND" to="net.GND_R" />
    <trace from=".SW_R > .C" to="net.GND_R" />
    <trace from=".HR > .I3" to="net.GND_R" />
    <trace from=".HL > .CANH_M" to="net.CANH_L" />
    <trace from=".U_CAN > .CANH" to="net.CANH_L" />
    <trace from=".HL > .I4" to="net.CANH_L" />
    <trace from=".HR > .CANH_M" to="net.CANH_R" />
    <trace from=".HR > .I4" to="net.CANH_R" />
    <trace from=".HL > .CANL_M" to="net.CANL_L" />
    <trace from=".U_CAN > .CANL" to="net.CANL_L" />
    <trace from=".HL > .I2" to="net.CANL_L" />
    <trace from=".HR > .CANL_M" to="net.CANL_R" />
    <trace from=".HR > .I2" to="net.CANL_R" />
    <trace from=".U_CAN > .V3V3" to="net.V3V3_C" />
    <trace from=".HL > .I7" to="net.V3V3_C" />
    <trace from=".U1 > .V3V3_OUT" to="net.V3V3_X" />
    <trace from=".HR > .I7" to="net.V3V3_X" />
    <trace from=".U_CAN > .CAN_TX" to="net.TX_L" />
    <trace from=".HL > .I8" to="net.TX_L" />
    <trace from=".U1 > .D1" to="net.TX_R" />
    <trace from=".HR > .I8" to="net.TX_R" />
    <trace from=".U_CAN > .CAN_RX" to="net.RX_L" />
    <trace from=".HL > .I5" to="net.RX_L" />
    <trace from=".U1 > .D7" to="net.RX_R" />
    <trace from=".HR > .I5" to="net.RX_R" />
    <trace from=".SW_L > .NC" to="net.SWL_L" />
    <trace from=".HL > .I1" to="net.SWL_L" />
    <trace from=".U1 > .D10" to="net.SWL_R" />
    <trace from=".HR > .I1" to="net.SWL_R" />
    <trace from=".U1 > .D4" to=".SW_R > .NC" />
    <trace from=".HR > .V5_M" to=".D_5V_R > .A" />
    <trace from=".D_5V_R > .K" to=".U1 > .VBUS_5V" />
  </board>
)
