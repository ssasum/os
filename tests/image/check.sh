#!/usr/bin/env bash
# Runs inside the built image. Reports every failure, not only the first.
set -uo pipefail

failed=0
check() {
    local name=$1
    shift
    if "$@" >/dev/null 2>&1; then
        echo "PASS  $name"
    else
        echo "FAIL  $name"
        failed=1
    fi
}
# shellcheck disable=SC2329  # called through check()
not() { ! "$@"; }
# shellcheck disable=SC2329
enabled() { [[ $(systemctl is-enabled "$1" 2>/dev/null) == enabled ]]; }
# shellcheck disable=SC2329
masked() { [[ $(systemctl is-enabled "$1" 2>/dev/null) == masked ]]; }

theme=/usr/share/plasma/look-and-feel/org.hearth.desktop

check "OS name is set"               grep -qF "NAME=\"$OS_NAME\"" /usr/lib/os-release
check "exactly one kernel"           test "$(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d | wc -l)" = 1
check "SELinux enforcing"            grep -q '^SELINUX=enforcing' /etc/selinux/config
check "firewall enabled"             enabled firewalld.service
check "firewall zone is default"     grep -q '^DefaultZone=hearth' /etc/firewalld/firewalld.conf
check "remote login off"             not enabled sshd.service
check "no surprise reboots"          masked bootc-fetch-apply-updates.timer
check "daily update check on"        enabled hearth-update.timer
check "app installer on"             enabled hearth-apps.timer
check "app installer executable"     test -x /usr/libexec/hearth-install-apps
check "no private signing key"       not grep -rlq "PRIVATE KEY" /etc/pki/containers
check "desktop theme present"        test -f "$theme/contents/layouts/org.kde.plasma.desktop-layout.js"
check "desktop theme is default"     grep -rq 'LookAndFeelPackage=org.hearth.desktop' /etc/xdg/kdeglobals
check "NTFS support"                 command -v ntfs-3g

for widget in kickoff icontasks panelspacer systemtray digitalclock showdesktop; do
    # Newer Plasma builds some widgets into plugins, so look in both places.
    check "widget $widget available" bash -c \
        "ls -d /usr/share/plasma/plasmoids/org.kde.plasma.$widget /usr/lib64/qt6/plugins/plasma/applets/org.kde.plasma.$widget.so 2>/dev/null | grep -q ."
done

if [[ -f /etc/pki/containers/$OS_ID.pub ]]; then
    check "updates must be signed"   grep -q sigstoreSigned /etc/containers/policy.json
else
    echo "WARN  no signing key in this image: updates are not verified"
fi

exit "$failed"
