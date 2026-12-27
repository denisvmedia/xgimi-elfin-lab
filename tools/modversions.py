#!/usr/bin/env python3
"""Compare the CRCs that stock modules require with a Module.symvers file.

usage: modversions.py MODULE_DIR SYMVERS [-v]
"""
import collections, pathlib, struct, sys

def section(ko, name):
    d = pathlib.Path(ko).read_bytes()
    assert d[:6] == b"\x7fELF\x01\x01", "expected 32-bit little-endian ELF"
    shoff, = struct.unpack_from("<I", d, 32)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", d, 46)
    sh = [struct.unpack_from("<10I", d, shoff + i * shentsize) for i in range(shnum)]
    names = d[sh[shstrndx][4]:sh[shstrndx][4] + sh[shstrndx][5]]
    for h in sh:
        if names[h[0]:names.index(b"\0", h[0])].decode() == name:
            return d[h[4]:h[4] + h[5]]
    return b""

def versions(ko):
    # struct modversion_info on 32-bit ARM: u32 crc, char name[60]
    d = section(ko, "__versions")
    return {d[i+4:i+64].split(b"\0")[0].decode(): struct.unpack_from("<I", d, i)[0]
            for i in range(0, len(d) - 63, 64)}

def exports(ko):
    # Stock modules have no __ksymtab_* symbols left, but the name strings must stay.
    return {x.decode() for x in section(ko, "__ksymtab_strings").split(b"\0") if x}

mods = {k.stem: k for k in sorted(pathlib.Path(sys.argv[1]).glob("*.ko"))}
sym = {}
for line in open(sys.argv[2]):
    f = line.split()
    if len(f) >= 2:
        sym[f[1]] = int(f[0], 16) & 0xffffffff
exp = {m: exports(k) for m, k in mods.items()}
owner = collections.defaultdict(set)
for m, s in exp.items():
    for x in s:
        owner[x].add(m)
need, tot = {}, collections.Counter()
print(f"{'module':26}{'need':>6}{'match':>7}{'differ':>8}{'absent':>8}{'other-ko':>10}")
for m, k in mods.items():
    c = collections.Counter()
    for s, crc in versions(k).items():
        need.setdefault(s, {}).setdefault(crc, []).append(m)
        st = ("match" if sym[s] == crc else "differ") if s in sym else ("ko" if owner[s] - {m} else "absent")
        c[st] += 1
    print(f"{m:26}{sum(c.values()):6}{c['match']:7}{c['differ']:8}{c['absent']:8}{c['ko']:10}")
for s, crcs in need.items():
    for crc in crcs:
        tot[("match" if sym[s] == crc else "differ") if s in sym else ("ko" if owner[s] else "absent")] += 1
print("UNIQUE", dict(tot))
if "-v" in sys.argv:
    for s in sorted(need):
        for crc, ms in need[s].items():
            if s not in sym and not owner[s]: print("ABSENT", s, ",".join(ms))
            elif s in sym and sym[s] != crc: print("DIFFER", s, f"{crc:08x} {sym[s]:08x}", ",".join(ms))
