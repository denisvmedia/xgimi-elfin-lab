#!/usr/bin/env python3
"""Summarize one nettest run and give a verdict. usage: analyze.py RUN_DIR"""
import datetime as dt, pathlib, re, statistics as st, sys
d = pathlib.Path(sys.argv[1])
def rd(*n):
    for x in n:
        if (d / x).exists(): return (d / x).read_text(errors="replace")
    return ""
ping, log = rd("ping.txt"), rd("logcat.txt")
rtt = [(float(a), float(b)) for a, b in re.findall(r"^\[(\d+\.\d+)\] \d+ bytes.*time=([\d.]+)", ping, re.M)]
lost = [float(a) for a in re.findall(r"^\[(\d+\.\d+)\] no answer", ping, re.M)]
if not rtt: sys.exit("no ping data")
t0, t1 = rtt[0][0], rtt[-1][0]
clock = lambda t: dt.datetime.fromtimestamp(t).strftime("%H:%M:%S")
day = dt.datetime.fromtimestamp(t0).strftime("%Y-%m-%d")
inside = lambda s: t0 - 5 <= dt.datetime.fromisoformat(s[:19]).timestamp() <= t1 + 60
ra = re.findall(r"^(\S+ \S+) IP6.*?\n.*?router lifetime (\d+)s", rd("ra.txt"), re.M)
zero = [a[:19] for a, l in ra if l == "0"]
ns = rd("end-network_stack.txt", "end-network-stack.txt")
prov = sorted({m for m in re.findall(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.\d+ - INVOKE onProvisioningFailure", ns) if inside(m)})
reach = sorted({m for m in re.findall(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.\d+ - INVOKE onReachabilityLost", ns) if inside(m)})
yr = day[:4]
disc = sorted({(f"{yr}-{a}T{b}", c.strip()) for a, b, c in
               re.findall(r"^(\d\d-\d\d) (\d\d:\d\d:\d\d)\.\d+ NETWORK_DISCONNECTION_EVENT(.*)$", rd("end-wifi.txt"), re.M)
               if inside(f"{yr}-{a}T{b}")})
pat = {"USB disconnect": r"usb \d+-[\d.]+: USB disconnect|USB device detached",
       "chip reset": r"glResetTrigger|Power On Reset|btmtk_usb_toggle_rst",
       "Wi-Fi HAL or supplicant death": r"(wpa_supplicant|wificond|IWifi).{0,40}(died|has died|crash)",
       "app crash": r"FATAL EXCEPTION", "ANR": r"ANR in ", "native crash": r"Fatal signal",
       "low memory kill": r"lowmemorykiller|lmkd.*[Kk]ill"}
hits = {k: len(re.findall(p, log)) for k, p in pat.items()}
near = lambda t, l: any(abs((dt.datetime.fromisoformat(t) - dt.datetime.fromisoformat(z)).total_seconds()) <= 3 for z in l)
rssi = [int(x) for x in re.findall(r"RSSI: (-\d+)", rd("samples.txt")) if int(x) > -127]
mem = [int(x) // 1024 for x in re.findall(r"MemAvailable: (\d+)", rd("samples.txt"))]
bss = sorted(set(re.findall(r"BSSID: ([0-9a-f:]{17})", rd("samples.txt"))))
v = [b for _, b in rtt]
print(f"period            {day} {clock(t0)}-{clock(t1)}, {(t1-t0)/60:.0f} min")
print(f"ping              {len(rtt)} replies, {len(lost)} lost ({100*len(lost)/(len(rtt)+len(lost)):.2f} %), median {st.median(v):.1f} ms, p99 {sorted(v)[int(.99*len(v))-1]:.0f} ms, max {max(v):.0f} ms")
print(f"lost at           {', '.join(clock(t) for t in lost[:12]) or '-'}")
if rssi: print(f"signal            {min(rssi)}..{max(rssi)} dBm, median {st.median(rssi):.0f}; access points used {len(bss)}")
if mem: print(f"free memory       {min(mem)}..{max(mem)} MB")
print(f"router RA         {len(ra)} total, zero lifetime at {', '.join(z[11:] for z in zero) or '-'}")
print(f"IP layer failures {', '.join(p[11:] + (' (RA)' if near(p, zero) else ' (OTHER)') for p in prov) or '-'}")
print(f"gateway lost      {', '.join(r[11:] for r in reach) or '-'}")
print(f"Wi-Fi disconnects {'; '.join(a[11:] + ' ' + b[:60] + (' (RA)' if near(a, zero) else ' (OTHER)') for a, b in disc) or '-'}")
print("log events        " + ", ".join(f"{k} {n}" for k, n in hits.items() if n) if any(hits.values()) else "log events        -")
router = [p for p in prov if near(p, zero)]
other = [p for p in prov if not near(p, zero)] + reach + [a for a, _ in disc if not near(a, zero)]
other += [k for k in ("USB disconnect", "chip reset", "Wi-Fi HAL or supplicant death") if hits[k]]
print("VERDICT           " + ("FAIL: " + "; ".join(filter(None, [f"{len(router)} router RA drop(s)" if router else "", f"{len(other)} other network failure(s)" if other else ""]))
      if router or other else ("PASS" if zero else "PASS, but no router cycle seen: not covered")))
