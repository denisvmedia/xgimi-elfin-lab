#!/usr/bin/env python3
"""Per-module CRC report of a built kernel against the stock modules and stock kernel.

usage: compat_report.py MODULE_DIR BUILT_SYMVERS STOCK_SYMVERS OUT.md
"""
import contextlib, io, os, runpy, sys
mods_dir, built, stock, out = sys.argv[1:5]
def load(path):
    sys.argv = ["modversions.py", mods_dir, path]
    with contextlib.redirect_stdout(io.StringIO()):
        return runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modversions.py"))
g = load(built); ref = load(stock)["sym"]; sym = g["sym"]
L = ["# Symbol checksums, module by module", ""]
used = {s: c for s, c in ((s, next(iter(c))) for s, c in g["need"].items()) if not g["owner"][s]}
ok = [s for s in used if sym.get(s) == used[s]]; ab = [s for s in used if s not in sym]
L += [f"Kernel symbols that the stock modules need: **{len(used)}**. Equal: **{len(ok)}** ({100*len(ok)/len(used):.1f} %), "
      f"different: {len(used)-len(ok)-len(ab)}, missing: {len(ab)}.", ""]
common = ref.keys() & sym.keys()
L += [f"All exports: stock {len(ref)}, built {len(sym)}, common {len(common)}, "
      f"equal {sum(ref[s]==sym[s] for s in common)} ({100*sum(ref[s]==sym[s] for s in common)/len(common):.1f} % of common).", "",
      "| Module | Needs | Equal | Different | Missing | % | All equal |", "|---|---|---|---|---|---|---|"]
for m, k in g["mods"].items():
    v = {s: c for s, c in g["versions"](k).items() if not (g["owner"][s] - {m}) and s not in g["exp"][m]}
    o = sum(sym.get(s) == c for s, c in v.items()); a = sum(s not in sym for s in v)
    L.append(f"| `{m}` | {len(v)} | {o} | {len(v)-o-a} | {a} | {100*o/max(1,len(v)):.0f} | {'yes' if o==len(v) else 'no'} |")
L += ["", "## Not equal", ""] if len(ok) != len(used) else []
for s in sorted(used):
    if sym.get(s) != used[s]:
        L.append(f"- `{s}`: stock `{used[s]:08x}`, " + (f"built `{sym[s]:08x}`" if s in sym else "missing"))
open(out, "w").write("\n".join(L) + "\n"); print("\n".join(L[2:5])); print("\n".join(L[5:36]))
