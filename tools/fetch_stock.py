#!/usr/bin/env python3
"""Get the stock boot image and kernel modules out of the official firmware.

usage: tools/fetch_stock.py [OUT_DIR]      default: work/stock
XGIMI links the file on https://us.xgimi.com/pages/elfin-support. It is 3 GB,
so only the needed parts are read with HTTP range requests. The results are
checked against config/stock-files.sha256. Needs debugfs from e2fsprogs.
"""
import concurrent.futures, hashlib, pathlib, re, struct, subprocess, sys, tempfile, time, urllib.request

TOP = pathlib.Path(__file__).resolve().parent.parent
URL = "http://support.xgimi.net/the_top_secret/MT9612_WWZL01/V2.6.139/XGIMI_XGIMIGALILEO_XL03A.bin"
SECTOR = 512

def get(off, size):
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL, headers={"Range": f"bytes={off}-{off+size-1}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                assert r.status == 206, "the server ignored the range"
                d = r.read()
            assert len(d) == size, "short read"
            return d
        except (OSError, AssertionError):
            if attempt == 4: raise
            time.sleep(2 ** attempt)

def script_parts(text):
    """Return {partition: [(offset, size)]} from the update script at the start of the file."""
    parts, name = {}, None
    for line in text.splitlines():
        if m := re.match(r"# File Partition: (\S+)", line): name = m[1]
        elif m := re.match(r"filepartload \S+ \$\(UpgradeImage\) (0x\w+) (0x\w+)", line):
            parts.setdefault(name, []).append((int(m[1], 16), int(m[2], 16)))
    return parts

class Super:
    """Random access to the partition that is stored as Android sparse images.

    Every file describes the whole partition and skips the blocks of the others,
    so the first skip tells where its data starts. Files are read when needed.
    """
    def __init__(self, files):
        self.files, self.ext = [], {}
        for off, size in files:
            h = struct.unpack("<IHHHHIIII", get(off, 28))
            assert h[0] == 0xED26FF3A, "not a sparse image"
            kind, _, n, _ = struct.unpack("<HHII", get(off + h[3], 12))
            self.files.append((n * h[5] if kind == 0xCAC3 else 0, off, size))
        self.files.sort()
    def load(self, i):
        """Return [(start, end, data or 4 fill bytes)] of one file."""
        if i not in self.ext:
            _, off, size = self.files[i]
            step = 8 << 20
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                d = b"".join(pool.map(lambda q: get(off + q, min(step, size - q)), range(0, size, step)))
            _, _, _, fh, ch, blk, _, chunks, _ = struct.unpack_from("<IHHHHIIII", d)
            p, out, ext = fh, 0, []
            for _ in range(chunks):
                kind, _, n, total = struct.unpack_from("<HHII", d, p)
                if kind == 0xCAC1: ext.append((out, out + n * blk, d[p+ch:p+total]))
                elif kind == 0xCAC2: ext.append((out, out + n * blk, d[p+ch:p+ch+4]))
                if kind != 0xCAC4: out += n * blk
                p += total
            self.ext[i] = ext
        return self.ext[i]
    def read(self, off, size):
        buf = bytearray(size)
        for i, (start, _, _) in enumerate(self.files):
            end = self.files[i+1][0] if i + 1 < len(self.files) else 1 << 62
            if start >= off + size or end <= off: continue
            for a, b, d in self.load(i):
                s, e = max(a, off), min(b, off + size)
                if s < e: buf[s-off:e-off] = d[s-a:e-a] if len(d) == b - a else d * ((e - s) // 4)
        return bytes(buf)

def lp_extents(sup, name):
    """Extents of a logical partition: [(sector in super, sectors)]."""
    geo = sup.read(4096, 4096)
    magic, _, _, meta_max, _, _ = struct.unpack_from("<II32sIII", geo)
    assert magic == 0x616C4467, "no LP geometry"
    m = sup.read(4096 * 3, meta_max)
    hsize, = struct.unpack_from("<I", m, 8)
    tables = [struct.unpack_from("<III", m, 80 + 12 * i) for i in range(4)]
    entry = lambda t, i: m[hsize + t[0] + i * t[2]:hsize + t[0] + (i + 1) * t[2]]
    for i in range(tables[0][1]):
        n, _, first, count, _ = struct.unpack_from("<36sIIII", entry(tables[0], i))
        if n.rstrip(b"\0").decode() == name:
            r = []
            for j in range(first, first + count):
                sectors, kind, data, _ = struct.unpack_from("<QIQI", entry(tables[1], j))
                assert kind == 0, "unexpected extent type"
                r.append((data, sectors))
            return r
    raise SystemExit(f"no partition {name}")

def main():
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else TOP / "work/stock"
    (out / "modules").mkdir(parents=True, exist_ok=True)
    head = get(0, 0x4000)
    parts = script_parts(head.split(b"% <- this is end of script symbol")[0].decode("latin1"))
    (out / "boot.img").write_bytes(get(*parts["boot"][0]))
    sup = Super(parts["super"])
    with tempfile.NamedTemporaryFile(suffix=".img") as img:
        for sector, count in lp_extents(sup, "vendor"):
            img.write(sup.read(sector * SECTOR, count * SECTOR))
        img.flush()
        print(f"vendor partition: read {len(sup.ext)} of {len(sup.files)} parts")
        subprocess.run(["debugfs", "-R", f"rdump /lib/modules {out / 'modules'}", img.name],
                       check=True, stderr=subprocess.DEVNULL)
    for f in (out / "modules/modules").glob("*.ko"): f.replace(out / "modules" / f.name)
    want = dict(reversed(l.split()) for l in (TOP / "config/stock-files.sha256").read_text().splitlines())
    have = {str(f.relative_to(out)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in [out / "boot.img", *(out / "modules").glob("*.ko")]}
    if want != have:
        raise SystemExit("checksum mismatch: " + ", ".join(sorted(k for k in want.keys() | have.keys() if want.get(k) != have.get(k))))
    print(f"ok: boot.img and {len(have) - 1} modules match config/stock-files.sha256")

main()
