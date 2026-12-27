#!/bin/bash
# Read-only network stability test of the projector.
# usage: nettest.sh LABEL IP MINUTES [LAN_INTERFACE]
# Needs: adb already authorized, passwordless sudo for tcpdump.
# To cover a router cycle, the test must include minute :26 or :56.
set -u
umask 077
label=$1 ip=$2 minutes=$3 lan=${4:-$(ip -4 route get "$2" | grep -oP 'dev \K\S+')}
dev=$ip:5555
here=$(cd "$(dirname "$0")" && pwd)
out=$here/../runs/$(date +%Y%m%d-%H%M)-$label
mkdir -p "$out" && cd "$out" || exit 1
timeout 8 adb connect "$dev"
[ "$(adb -s "$dev" get-state 2>/dev/null)" = device ] || { echo "no adb access to $dev"; exit 2; }
end=$(( $(date +%s) + minutes * 60 ))
left() { local l=$(( end - $(date +%s) )); echo $(( l > 0 ? l : 1 )); }
printf 'label=%s\nip=%s\nstart=%s\nend=%s\n' "$label" "$ip" "$(date +%s)" "$end" > meta.txt
sudo -n timeout "$(left)" tcpdump -l -i "$lan" -nn -tttt -v 'icmp6 and ip6[40]==134' > ra.txt 2>&1 &
timeout "$(left)" ping -D -O -i 1 "$ip" > ping.txt 2>&1 &
( while [ "$(date +%s)" -lt "$end" ]; do
    echo "##### $(date '+%F %T') logcat start"
    timeout "$(left)" adb -s "$dev" logcat -b all -v threadtime -T 1 < /dev/null
    echo "##### $(date '+%F %T') logcat ended"; sleep 1
    [ "$(adb -s "$dev" get-state 2>/dev/null)" = device ] || timeout 8 adb connect "$dev"
  done ) > logcat.txt 2>&1 &
( while [ "$(date +%s)" -lt "$end" ]; do
    # shellcheck disable=SC2016  # expands on the projector
    timeout 12 adb -s "$dev" shell 'echo "@ $(date +%T) $(grep -E "MemAvail|SwapFree" /proc/meminfo | tr -s " " | tr "\n" " ") $(dumpsys wifi | grep -m1 "^mWifiInfo" | grep -oE "(BSSID|state|RSSI|Link speed|Frequency): [^,]+" | tr "\n" " ") $(ip -6 route show table all | grep "default via" | grep -oE "expires [0-9]+sec")"' \
      < /dev/null 2>/dev/null || echo "@ $(date +%T) NO ADB"
    sleep 15
  done ) > samples.txt &
wait
for s in network_stack wifi connmetrics connectivity meminfo; do
  timeout 40 adb -s "$dev" shell dumpsys $s < /dev/null > "end-$s.txt" 2>&1
done
python3 "$here/analyze.py" "$out" | tee result.txt
