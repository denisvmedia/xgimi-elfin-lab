# Why the network drops every 30 minutes

The projector lost its connection twice an hour. The cause is a router announcement plus the way Android 10 reacts to it. The Wi-Fi chip and its driver are not involved.

## What happens

1. The router sends IPv6 router advertisements. Most of them say `router lifetime 1800s`. Once every 30 minutes one says `router lifetime 0s`, which means "stop using me as an IPv6 router". About a second later a normal one follows.
2. Android 10 treats the loss of the IPv6 default route as the loss of the whole network, even though IPv4 still works. The check is in `IpClient.compareProvisioning()` in the `android10-release` branch of `packages/modules/NetworkStack`.
3. Android tears the connection down and builds it again. Open connections of all apps are lost.

## Evidence

Times are from one evening. The capture ran on a computer on the same network, whose clock was under a second ahead of the projector.

| | Ethernet | Wi-Fi |
|---|---|---|
| Announcement with lifetime 0 | 19:56:18.59 | 20:26:18.72 |
| Android reports the loss | 19:56:17.87 | 20:26:18.01 |
| Connection is back | 19:56:18.08 | 20:26:24.78 |
| Outage | 0.2 s | 6.8 s |

A Linux laptop on the same network recorded 302 losses of the same route in three days. 300 of them were in minute 26 or 56 of the hour. Linux keeps IPv4 running, so nobody noticed there.

## Why it takes 6.8 seconds on Wi-Fi

On Ethernet Android only restarts the IP layer. On Wi-Fi it also leaves the access point and starts from the beginning:

| Step | Time |
|---|---|
| Leave the access point | 0.1 s |
| Scan all channels | 3.7 s |
| Join the same access point again | 2.1 s |
| DHCP | 0.8 s |

## Fixes

There is no setting on the projector for this. The exception in the Android code only applies when bad Wi-Fi avoidance is restricted, and this firmware reports `Bad Wi-Fi avoidance: unrestricted`. So the fix belongs in the network:

- Turn IPv6 off on the LAN side of the router, or put the projector in a network without IPv6. Try this for a day first: other devices lose IPv6 too.
- Update the router firmware, or report the announcement with lifetime 0 to the provider.

Android 11 has a second way to keep IPv4 in this case (`mHasDisabledIPv6OnProvLoss`). The projector was updated to Android 11 on 2026-12-28 ([details](android11-update.md)). The test has not been repeated since then, so it is unknown whether the drops are gone. Everything above was measured on Android 10.

## Repeat the test

`tools/nettest.sh LABEL IP MINUTES` records the router announcements, a ping every second, the projector log and its Wi-Fi state. It only reads. `tools/analyze.py` then compares each drop with the announcements and prints PASS or FAIL. Run it before and after every change, and make sure the test covers a full router cycle.

The recordings contain network names and MAC addresses. Do not publish them.
