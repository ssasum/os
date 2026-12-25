#!/usr/bin/env bash
set -euo pipefail

chmod 0755 /usr/libexec/hearth-install-apps

# The stock bootc timer reboots the PC by itself once an update is ready. Ours
# only downloads; the update takes effect the next time the user restarts.
systemctl mask bootc-fetch-apply-updates.timer
systemctl enable hearth-update.timer hearth-apps.timer fwupd-refresh.timer
