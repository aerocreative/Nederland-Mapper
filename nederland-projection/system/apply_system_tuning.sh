#!/bin/bash
# System tuning for the Nederland projection Raspberry Pi (needs root).
#
#   sudo bash ~/nederland-projection/system/apply_system_tuning.sh             apply
#   sudo bash ~/nederland-projection/system/apply_system_tuning.sh --revert    undo the settings (not the package upgrades)
#        bash ~/nederland-projection/system/apply_system_tuning.sh --dry-run   show what would be done (no root needed)
#   (add --performance-governor to any of these to include the optional governor service)
#
# What it does (every item is explained in CLAUDE.md, section "System tuning"):
#   1. Installs pending package + firmware updates (apt full-upgrade, rpi-eeprom-update)
#   2. CPU governor: left on "ondemand" (this Pi has no fan; a constant 1.8 GHz would only
#      run it hotter). Add --performance-governor if you fitted a fan and want it anyway.
#   3. Faster boot / less background work: no wait-for-network at boot, no cloud-init,
#      no NFS helper daemons, no e2scrub, no automatic apt/man-db timers
#   4. Wi-Fi power saving off (steadier remote access)
#   5. Hardware watchdog: the Pi reboots itself if the operating system ever freezes
# Nothing here changes the display setup, /boot/firmware/config.txt or cmdline.txt.

MODE=apply
PERF_GOV=0
for arg in "$@"; do
  case "$arg" in
    --revert)  MODE=revert ;;
    --dry-run) MODE=dry ;;
    --performance-governor) PERF_GOV=1 ;;
    *) echo "usage: $0 [--revert|--dry-run] [--performance-governor]"; exit 2 ;;
  esac
done

if [ "$MODE" != dry ] && [ "$(id -u)" -ne 0 ]; then
  echo "Run this with sudo:  sudo bash $0 $*"
  exit 1
fi

LOG=/var/log/nederland-tuning.log
[ "$MODE" = dry ] && LOG=/dev/null
exec > >(tee -a "$LOG") 2>&1
echo
echo "===== $(date '+%F %T')  nederland system tuning: $MODE ====="

run() {
  if [ "$MODE" = dry ]; then echo "  [dry-run] $*"; else echo "  \$ $*"; "$@"; fi
}

# write_file PATH  (content on stdin)
write_file() {
  local path="$1"
  if [ "$MODE" = dry ]; then
    echo "  [dry-run] would write $path:"; sed 's/^/      | /'
  else
    echo "  writing $path"; mkdir -p "$(dirname "$path")"; cat > "$path"
  fi
}

unit_exists() { systemctl list-unit-files --no-legend "$1" 2>/dev/null | grep -q "^$1"; }

disable_unit() {   # disable_unit UNIT...  (skips units that do not exist)
  for u in "$@"; do
    if unit_exists "$u"; then run systemctl disable --now "$u" 2>&1 | sed 's/^/    /'; else echo "  (no $u on this system)"; fi
  done
}

enable_unit() {
  for u in "$@"; do
    if unit_exists "$u"; then run systemctl enable "$u" 2>&1 | sed 's/^/    /'; fi
  done
}

# ---------------------------------------------------------------------------
if [ "$MODE" = revert ]; then
  echo "--- reverting settings"
  run systemctl disable --now nederland-governor.service
  run rm -f /etc/systemd/system/nederland-governor.service
  for f in /sys/devices/system/cpu/cpufreq/policy*/scaling_governor; do [ -w "$f" ] && echo ondemand > "$f"; done
  run rm -f /etc/NetworkManager/conf.d/99-nederland-wifi-powersave.conf
  run rm -f /etc/systemd/system.conf.d/nederland-watchdog.conf
  run rm -f /etc/cloud/cloud-init.disabled
  enable_unit NetworkManager-wait-online.service rpcbind.service rpcbind.socket nfs-blkmap.service \
              apt-daily.timer apt-daily-upgrade.timer man-db.timer e2scrub_reap.service e2scrub_all.timer
  run systemctl daemon-reload
  run systemctl daemon-reexec
  echo "Reverted. Reboot to be sure everything is back to the defaults."
  exit 0
fi

# ---------------------------------------------------------------------------
echo
echo "--- 1. software and firmware updates"
if [ "$MODE" = dry ]; then
  echo "  [dry-run] apt-get update; apt-get -y full-upgrade (keeping existing config files); rpi-eeprom-update -a"
else
  export DEBIAN_FRONTEND=noninteractive
  apt-get update 2>&1 | tail -n 3
  # Safety: never let an upgrade remove packages unattended.
  removals="$(apt-get -s full-upgrade 2>/dev/null | grep '^Remv' | awk '{print $2}' | tr '\n' ' ')"
  if [ -n "$removals" ]; then
    echo "  NOT upgrading: the upgrade would REMOVE: $removals"
    echo "  (look at it by hand with: apt-get -s full-upgrade)"
  else
    echo "  upgrading (this can take several minutes)..."
    apt-get -y -o Dpkg::Options::=--force-confold -o Dpkg::Options::=--force-confdef full-upgrade 2>&1 | tail -n 15
  fi
  if command -v rpi-eeprom-update >/dev/null; then
    echo "  bootloader (EEPROM) status:"; rpi-eeprom-update 2>&1 | sed 's/^/    /'
    rpi-eeprom-update -a 2>&1 | sed 's/^/    /'
  fi
fi

# ---------------------------------------------------------------------------
echo
echo "--- 2. CPU governor"
if [ "$PERF_GOV" = 1 ]; then
  # A small boot-time service (more dependable than tmpfiles.d, which can run
  # before the cpufreq driver has registered).
  write_file /etc/systemd/system/nederland-governor.service <<'EOF'
[Unit]
Description=Nederland projection: CPU governor performance

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh -c 'for f in /sys/devices/system/cpu/cpufreq/policy*/scaling_governor; do echo performance > "$f"; done'
ExecStop=/bin/sh -c 'for f in /sys/devices/system/cpu/cpufreq/policy*/scaling_governor; do echo ondemand > "$f"; done'

[Install]
WantedBy=multi-user.target
EOF
  run systemctl daemon-reload
  run systemctl enable --now nederland-governor.service
else
  echo "  leaving the governor as it is (ondemand): the Pi has no fan, so a constant 1.8 GHz would only add heat"
fi

# ---------------------------------------------------------------------------
echo
echo "--- 3. faster boot, less background work"
disable_unit NetworkManager-wait-online.service
if [ -d /etc/cloud ]; then run touch /etc/cloud/cloud-init.disabled; fi
disable_unit rpcbind.service rpcbind.socket nfs-blkmap.service
disable_unit e2scrub_reap.service e2scrub_all.timer
disable_unit apt-daily.timer apt-daily-upgrade.timer man-db.timer

# ---------------------------------------------------------------------------
echo
echo "--- 4. Wi-Fi power saving off"
write_file /etc/NetworkManager/conf.d/99-nederland-wifi-powersave.conf <<'EOF'
[connection]
wifi.powersave = 2
EOF
if [ "$MODE" != dry ]; then
  command -v iw >/dev/null && for d in /sys/class/net/wl*; do [ -e "$d" ] && iw dev "$(basename "$d")" set power_save off 2>&1 | sed 's/^/    /'; done
  nmcli general reload conf 2>&1 | sed 's/^/    /'
fi

# ---------------------------------------------------------------------------
echo
echo "--- 5. hardware watchdog (reboots the Pi if the system freezes)"
write_file /etc/systemd/system.conf.d/nederland-watchdog.conf <<'EOF'
[Manager]
RuntimeWatchdogSec=15
RebootWatchdogSec=2min
EOF
run systemctl daemon-reexec

# ---------------------------------------------------------------------------
echo
echo "--- result"
if [ "$MODE" != dry ]; then
  echo "  governor:        $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)"
  echo "  CPU clock:       $(( $(vcgencmd measure_clock arm 2>/dev/null | cut -d= -f2 || echo 0) / 1000000 )) MHz"
  echo "  temperature:     $(vcgencmd measure_temp 2>/dev/null)"
  echo "  watchdog:        $(systemctl show -p RuntimeWatchdogUSec --value 2>/dev/null)"
  echo "  wait-online:     $(systemctl is-enabled NetworkManager-wait-online.service 2>&1)"
  echo "  apt timers:      $(systemctl is-enabled apt-daily.timer 2>&1) / $(systemctl is-enabled apt-daily-upgrade.timer 2>&1)"
  echo "  upgradable left: $(apt list --upgradable 2>/dev/null | grep -c upgradable)"
  if [ -e /var/run/reboot-required ]; then echo "  *** a reboot is needed to finish the updates ***"; fi
  echo "Done. Reboot when convenient:  sudo reboot"
fi
