#!/usr/bin/env python3
"""fits.py: cravado's own fit classes. The gap a designed seat carries, in true geometry, by material.

    python3 fits.py                         every class
    python3 fits.py PLA snug                → 0.15 mm diametral (hole Ø minus pin Ø)

Edson, 2026-10-21 15:44: "it's very important that cravado stays the CAD tool that has the truth about the part. Forno does
its magic to make it work in our studio printer. So let's maintain those numbers separately." So:
- cravado owns the design classes below. CAD draws the measured size of the bought part plus this gap, nothing else.
  A snug pin for a 6701ZZ bore = 12.00 − CLASSES["PLA"]["snug"] = 11.85. No printer fudge, no spool, no preset here.
- forno (the 3dprinter session, studio/equipment/tools/p2s/dfm/fits.json) owns the printer's corrections per spool and
  preset, and reads the CLASSES attribute of this file only to judge its feel test. Nothing is read in the other direction.
- A retest of a spool moves forno's offset, never a CAD size. A change here is a design decision and changes every seat.

Gaps are diametral, in mm, true geometry. Sources for the starting numbers: published PLA fit guides (Sovol, Bambu A1
notes), PETG and ASA +0.10. They are a design convention until Edson's own coupons say otherwise (protocol rule 17).
"""
import sys

CLASSES = {
    "PLA":  {"press": 0.05, "snug": 0.15, "slide": 0.30},
    "PETG": {"press": 0.10, "snug": 0.25, "slide": 0.40},
    "ASA":  {"press": 0.10, "snug": 0.25, "slide": 0.40},
}
FEELS = ("press", "snug", "slide")
NOTE = "diametral gap in mm, true geometry: hole Ø minus pin Ø; CAD = measured size of the bought part + gap"


def gap(material, feel):
    """The design gap for a fit class. material 'PLA' | 'PETG' | 'ASA'; feel 'press' | 'snug' | 'slide'."""
    return CLASSES[material.upper()][feel.lower()]


def seat(measured, material, feel, kind="pin"):
    """The CAD size of a printed seat for a bought part: a pin that goes into a bought bore (kind='pin': measured − gap)
    or a hole that receives a bought pin/ring (kind='hole': measured + gap)."""
    g = gap(material, feel)
    return round(measured - g if kind == "pin" else measured + g, 3)


def main():
    if len(sys.argv) >= 3:
        print("%.2f mm · %s %s · %s" % (gap(sys.argv[1], sys.argv[2]), sys.argv[1].upper(), sys.argv[2].lower(), NOTE)); return 0
    print(NOTE)
    for m, d in CLASSES.items():
        print("  %-5s press %.2f · snug %.2f · slide %.2f" % (m, d["press"], d["snug"], d["slide"]))
    print("  example: a snug PLA pin for a 6701ZZ bore (Ø12.00) = Ø%.2f" % seat(12.0, "PLA", "snug"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
