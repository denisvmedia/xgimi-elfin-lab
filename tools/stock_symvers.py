#!/usr/bin/env python3
"""Extract Module.symvers from a stock ARM32 Android boot image.

usage: stock_symvers.py boot.img OUT_DIR
Writes Image (raw kernel) and Module.symvers.
"""
import lzma, pathlib, re, struct, sys, zlib
img = pathlib.Path(sys.argv[1]).read_bytes(); out = pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True)
ksize, _, _, _, _, _, _, page = struct.unpack_from("<8I", img, 8)
k = img[page:page + ksize]
raw = None
if b"Linux version " in k:
    raw = k
else:
    for magic, f in ((b"\x1f\x8b\x08", lambda d: zlib.decompressobj(31).decompress(d)),
                     (b"\xfd7zXZ\0", lambda d: lzma.LZMADecompressor().decompress(d)),
                     (b"\x5d\0\0", lambda d: lzma.LZMADecompressor(lzma.FORMAT_ALONE).decompress(d))):
        for m in re.finditer(re.escape(magic), k):
            try: d = f(k[m.start():])
            except Exception: continue
            if b"Linux version " in d: raw = d; print("payload", magic.hex(), "at", hex(m.start())); break
        if raw: break
assert raw, "no kernel payload, head " + k[:16].hex()
(out / "Image").write_bytes(raw)
print("size", len(raw), re.search(rb"Linux version [^\n]{0,200}", raw)[0].decode())
# struct kernel_symbol { unsigned long value; const char *name; }, sorted by name
w = struct.unpack_from(f"<{len(raw)//4}I", raw)
for base in (0xC0008000, 0xC0208000, 0xC0108000, 0xC0100000, 0xC0200000, 0xC0000000, 0x80008000):
    def name(a):
        o = a - base
        if not 0 < o < len(raw) or raw[o-1] != 0: return None
        e = raw.find(b"\0", o, o + 80); s = raw[o:e]
        return s.decode() if re.fullmatch(rb"[A-Za-z_]\w+", s) else None
    runs, i = [], 0
    while i < len(w) - 1:
        j = i
        while j < len(w) - 1 and base <= w[j] < base + 0x4000000 and name(w[j+1]): j += 2
        if j - i > 200: runs.append((i, (j - i)//2)); i = j
        else: i += 1
    if runs: break
else: sys.exit("ksymtab not found")
print("base", hex(base), "ksymtab runs", [(hex(i*4), n) for i, n in runs])
# Entries that the name filter skipped still take a slot, so keep the whole span.
first, last = runs[0][0], runs[-1][0] + 2 * runs[-1][1]
names, vals = [], []
for x in range(first, last, 2):
    vals.append(w[x]); o = w[x+1] - base
    names.append(raw[o:raw.find(b"\0", o)].decode(errors="replace") if 0 < o < len(raw) else "?")
total = len(names)
end = last
crc = w[end:end+total]
with open(out / "Module.symvers", "w") as f:
    for a, c in zip(names, crc): f.write(f"0x{c:08x}\t{a}\tvmlinux\tEXPORT_SYMBOL\n")
with open(out / "symbols.txt", "w") as f:
    for a, v in zip(names, vals): f.write(f"{v:08x} {a}\n")
print("symbols", total)
