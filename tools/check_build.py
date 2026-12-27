#!/usr/bin/env python3
"""Check work/out against the stock firmware without the stock modules.

usage: tools/check_build.py [REPORT.md]     exit status 1 if a check fails
Checks the release string, the module version string, the config differences
and the checksums of all kernel symbols that the stock modules use.
"""
import collections, pathlib, re, sys

TOP = pathlib.Path(__file__).resolve().parent.parent
OUT = TOP / "work/out"
RELEASE = "4.19.79+"
VERMAGIC = b"4.19.79+ SMP preempt mod_unload modversions ARMv7 "
text = lambda p: p.read_text(errors="replace")

def options(p):
    return dict(re.findall(r"^(?:# )?(CONFIG_\w+)(?:=| is )(.*)$", text(p), re.M))

checks = []
release = text(OUT / "include/config/kernel.release").strip()
checks.append(("Kernel release", release == RELEASE, release))
checks.append(("Module version string", VERMAGIC in (OUT / "vmlinux").read_bytes(), VERMAGIC.decode().strip()))

stock, built = options(TOP / "config/elfin-2.6.139.config"), options(OUT / ".config")
# A few options are decided by the build host's compiler, not by the kernel, and
# olddefconfig fills them from whatever machine runs the build. They change no
# symbol checksum, so they are left out of the config comparison. GCC_PLUGIN* and
# PLUGIN_HOSTCC probe the host C/C++ compiler for plugin support; KCOV* is gated
# by a host-compiler capability test.
HOST_OPT = ("CONFIG_GCC_PLUGIN", "CONFIG_PLUGIN_HOSTCC", "CONFIG_KCOV")
is_host = lambda o: o.startswith(HOST_OPT)
drift = sorted(f"{o}: stock {stock.get(o, 'absent')}, built {built.get(o, 'absent')}"
               for o in stock.keys() | built.keys()
               if stock.get(o) != built.get(o) and not is_host(o))
known = [l for l in text(TOP / "config/known-config-differences.txt").splitlines() if l and l[0] != "#"]
new = sorted(set(drift) ^ set(known))
checks.append(("Config", not new, f"{len(drift)} known differences" if not new else "unexpected: " + "; ".join(new)))

have = {f[1]: int(f[0], 16) & 0xffffffff for f in map(str.split, text(OUT / "Module.symvers").splitlines())}
mods, bad = collections.defaultdict(lambda: [0, 0]), []
for line in text(TOP / "config/stock-required-crcs.tsv").splitlines():
    if line.startswith("#"): continue
    crc, sym, users = line.split("\t")
    ok = have.get(sym) == int(crc, 16)
    if not ok: bad.append(f"`{sym}`: stock `{crc}`, built `{have.get(sym, 0):08x}`" if sym in have else f"`{sym}`: missing")
    for m in users.split(","):
        mods[m][0] += 1; mods[m][1] += ok
total = sum(1 for l in text(TOP / "config/stock-required-crcs.tsv").splitlines() if l[0] != "#")
checks.append(("Symbol checksums", not bad and total == 834 and len(mods) == 28, f"{total - len(bad)} of {total}, {sum(a == b for a, b in mods.values())} of {len(mods)} modules"))

md = ["# Build check", "", "| Check | Result | Details |", "|---|---|---|"]
md += [f"| {n} | {'pass' if ok else 'FAIL'} | {d} |" for n, ok, d in checks]
md += ["", "This compares interfaces only. The kernel has not been started on hardware.", "",
       "| Module | Symbols | Equal |", "|---|---|---|"]
md += [f"| `{m}` | {a} | {b} |" for m, (a, b) in sorted(mods.items())]
if bad: md += ["", "## Not equal", ""] + ["- " + b for b in bad]
if len(sys.argv) > 1: pathlib.Path(sys.argv[1]).write_text("\n".join(md) + "\n")
print("\n".join(md[2:4 + len(checks)]))
sys.exit(not all(ok for _, ok, _ in checks))
