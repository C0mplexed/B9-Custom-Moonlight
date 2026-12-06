#!/bin/sh
# Run as root on B9. No action by default. Active modes explicitly restart Bluetooth.
set -eu
umask 077
D=/tmp/b9hfp
JOB=webos-bluetooth-service
HAL=/usr/lib/libbluetooth.default.so
EXPECTED=d4ffdd5e73f05f0ce6356e6022988b3ee2bf5ab1e5766643f673364c8dad6245
MODE=${1:---preflight}
MAC=${2:-}
# All durations are in seconds. The supervisor includes time for HAL/SLC/SCO.
WAIT=${B9_WAIT_SECONDS:-300}
STABLE=${B9_STABLE_SECONDS:-10}
CAPTURE=${B9_CAPTURE_SECONDS:-30}
fail(){ echo "REFUSED: $*" >&2; exit 1; }
preflight(){
 [ "$(id -u)" = 0 ] || fail 'root required'
 [ -d "$D" ] && [ ! -L "$D" ] || fail 'missing /tmp/b9hfp directory'
 [ -r "$D/libb9hfp.so" ] || fail 'missing shared object'
 [ -c /dev/stpbt_sco ] || fail 'SCO device absent'
 actual=$(sha256sum "$HAL" | awk '{print $1}')
 [ "$actual" = "$EXPECTED" ] || fail "unverified HAL SHA256: $actual"
 [ -r /etc/init/webos-bluetooth-service.conf ] || fail 'unexpected job configuration'
 status=$(initctl status "$JOB") || fail 'cannot query job'
 echo "$status"
 pid=$(echo "$status" | sed -n 's/.*start\/running, process \([0-9][0-9]*\).*/\1/p')
 [ -n "$pid" ] || fail 'Bluetooth job is not running normally'
 [ "$(readlink /proc/$pid/exe)" = /usr/sbin/webos-bluetooth-service ] || fail 'unexpected process executable'
 grep -q 'libbluetooth.default.so' "/proc/$pid/maps" || fail 'MediaTek HAL not mapped'
 grep -q 'libpthread' "/proc/$pid/maps" || fail 'libpthread not loaded; do not preload'
 # Preserve any existing preload setup; do not disclose the process environment.
 if tr '\000' '\n' < "/proc/$pid/environ" | grep -q '^LD_PRELOAD=.'; then fail 'existing LD_PRELOAD; manual integration needed'; fi
 # No concurrent SCO reader; file descriptor inspection only.
 if ls -l /proc/[0-9]*/fd/ 2>/dev/null | grep -q " -> /dev/stpbt_sco$"; then
   fail "SCO already in use"
 fi
 echo 'PREFLIGHT OK (no Bluetooth changes)'
}
case "$MODE" in
 --preflight) preflight; exit 0;;
 --check|--run) :;;
 *) fail 'usage: --preflight | --check MAC | --run MAC';;
esac
printf '%s\n' "$MAC" | grep -Eq '^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$' || fail 'supply MAC of your paired headset'
for value in "$WAIT" "$STABLE" "$CAPTURE"; do
 case "$value" in ''|0*|*[!0-9]*) fail 'times must be whole seconds from 1 to 3600';; esac
 [ "${#value}" -le 4 ] && [ "$value" -ge 1 ] && [ "$value" -le 3600 ] || fail 'times must be whole seconds from 1 to 3600'
done
preflight
[ "$(stat -c '%u:%a' "$D")" = '0:700' ] || fail 'directory must be root:0700'
[ ! -e "$D/lock" ] || fail 'lock exists; another test or interrupted test'
mkdir "$D/lock" || fail 'cannot lock'
restore_needed=0
restore(){
 trap - EXIT INT TERM HUP
 rm -f "$D/arm" "$D/start"
 if [ "$restore_needed" = 1 ]; then
   echo 'Restoring normal Bluetooth service (no preload)...'
   initctl stop "$JOB" >/dev/null 2>&1 || true
   if ! initctl start "$JOB"; then echo 'RESTORE FAILED: run initctl start webos-bluetooth-service manually' >&2; exit 1; fi
   status=$(initctl status "$JOB") || { echo 'RESTORE FAILED: cannot query service' >&2; exit 1; }
   echo "$status"
   pid=$(echo "$status" | sed -n 's/.*start\/running, process \([0-9][0-9]*\).*/\1/p')
   [ -n "$pid" ] && [ "$(readlink "/proc/$pid/exe")" = /usr/sbin/webos-bluetooth-service ] || { echo 'RESTORE FAILED: normal service not running' >&2; exit 1; }
   [ -r "/proc/$pid/environ" ] || { echo 'RESTORE FAILED: cannot inspect service environment' >&2; exit 1; }
   if tr '\000' '\n' < "/proc/$pid/environ" | grep -q '^LD_PRELOAD=.'; then
     echo 'RESTORE FAILED: service still has LD_PRELOAD' >&2; exit 1
   fi
 fi
 rmdir "$D/lock" 2>/dev/null || true
}
trap restore EXIT
trap 'exit 130' INT TERM HUP
if [ -e "$D/probe.log" ] || [ -e "$D/capture.raw" ]; then
 backup=$(mktemp -d "$D/previous.XXXXXX")
 for x in probe.log capture.raw done; do [ ! -e "$D/$x" ] || mv "$D/$x" "$backup/"; done
fi
rm -f "$D/stop" "$D/done" "$D/arm" "$D/start"
active=no
[ "$MODE" != --run ] || active=yes
: > "$D/arm"
echo "Starting one-shot test; Bluetooth will briefly disconnect. Active HFP: $active"
restore_needed=1
initctl stop "$JOB"
initctl start "$JOB" "LD_PRELOAD=$D/libb9hfp.so" B9_HFP_PROBE=1 "B9_HFP_MAC=$MAC" "B9_HFP_ACTIVE=$active" "B9_WAIT_SECONDS=$WAIT" "B9_STABLE_SECONDS=$STABLE" "B9_CAPTURE_SECONDS=$CAPTURE"
# One-shot arm file prevents another capture if the service respawns.
if [ "$active" = yes ]; then
 echo "Wait for the remote, connect and confirm the headset, then in another SSH session: touch $D/start"
 echo "Manual start deadline: $WAIT seconds; stop: touch $D/stop"
fi
# Covers HAL setup (30s), connection (20s), SCO (12s), and cleanup margin.
limit=$((WAIT + STABLE + CAPTURE + 90))
i=0
while [ "$i" -lt "$limit" ] && [ ! -e "$D/done" ]; do
 sleep 1
 i=$((i+1))
 if [ -e "$D/stop" ]; then break; fi
done
result=1
if [ -f "$D/done" ] && [ "$(cat "$D/done")" = ok ]; then
 result=0
else
 echo 'Probe stopped, failed or timed out; restoring service.'
fi
[ ! -f "$D/probe.log" ] || cat "$D/probe.log"
[ ! -f "$D/capture.raw" ] || wc -c "$D/capture.raw"

exit "$result"
