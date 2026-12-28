#!/usr/bin/env python3
"""Read-only check of the XGIMI Elfin XL03A 2.6.139 MBOOT transport evidence.

Run it on the extracted MBOOT (0x462FB7-byte payload) or on a local copy that
has the 0x36000 eMMC boot area in front of the payload. It only reads the file
and compares bytes at fixed offsets. It does not run any code from the image.

Usage: python3 verify_mboot.py <mboot.bin>
"""
import hashlib
import struct
import sys

PAYLOAD_SHA = "96d642f4cfabebdf55ca3008afac073cb400ce41782b66b9f0fce0bff846f30c"
PAYLOAD_SIZE = 0x462FB7
HEAD = 0x36000  # eMMC boot area that sits before the payload in some copies

STRINGS = {
    0x3AA8EB: b"mstar_usb",
    0x33BEC9: b"boot-bootloader",
    0x3DA787: b"Enter into the fastboot mode",
}
# USB-Ethernet whitelist: five 8-byte entries, each VID and PID as little-endian u16.
WHITELIST_OFF = 0x43F50C
WHITELIST = [
    (0x0BDA, 0x8150, "Realtek RTL8150"),
    (0x07A6, 0x8515, "ADMtek ADM8515 Pegasus II"),
    (0x0B95, 0x772A, "ASIX AX88772A"),
    (0x0B95, 0x772B, "ASIX AX88772B/772C"),
    (0x0B95, 0x7720, "ASIX AX88772"),
]
GADGET_OFF = 0x43F534          # USB device descriptor of the fastboot gadget
GADGET_VIDPID = (0x0BB4, 0x0FFF)
PORT_OFF = 0x3EE9A0            # fastboot_port default, u32
PORT_VALUE = 5554


def load_payload(path):
    raw = open(path, "rb").read()
    if len(raw) == PAYLOAD_SIZE:
        pay = raw
    elif len(raw) == HEAD + PAYLOAD_SIZE:
        pay = raw[HEAD:HEAD + PAYLOAD_SIZE]
    else:
        sys.exit("unexpected size 0x%X; expected 0x%X or 0x%X"
                 % (len(raw), PAYLOAD_SIZE, HEAD + PAYLOAD_SIZE))
    got = hashlib.sha256(pay).hexdigest()
    ok = got == PAYLOAD_SHA
    print("payload SHA-256 %s %s" % (got, "OK" if ok else "MISMATCH"))
    if not ok:
        sys.exit("payload hash does not match 2.6.139 MBOOT")
    return pay


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    pay = load_payload(sys.argv[1])
    ok = True

    for off, exp in STRINGS.items():
        got = pay[off:off + len(exp)]
        hit = got == exp
        ok &= hit
        print("  0x%06X %-30r %s" % (off, exp.decode(), "OK" if hit else "FAIL %r" % got))

    print("USB-Ethernet whitelist @0x%06X:" % WHITELIST_OFF)
    for i, (vid, pid, name) in enumerate(WHITELIST):
        off = WHITELIST_OFF + i * 8
        gv, gp = struct.unpack_from("<HH", pay, off)
        hit = (gv, gp) == (vid, pid)
        ok &= hit
        print("  0x%06X %04x:%04x %-22s %s" % (off, gv, gp, name, "OK" if hit else "FAIL"))

    gv, gp = struct.unpack_from("<HH", pay, GADGET_OFF + 8)
    hit = (gv, gp) == GADGET_VIDPID
    ok &= hit
    print("fastboot gadget @0x%06X %04x:%04x %s" % (GADGET_OFF, gv, gp, "OK" if hit else "FAIL"))

    port = struct.unpack_from("<I", pay, PORT_OFF)[0]
    hit = port == PORT_VALUE
    ok &= hit
    print("fastboot_port default @0x%06X = %d %s" % (PORT_OFF, port, "OK" if hit else "FAIL"))

    print("\nALL CHECKS PASS" if ok else "\nSOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
