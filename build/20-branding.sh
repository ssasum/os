#!/usr/bin/env bash
set -euo pipefail

release=/usr/lib/os-release

set_key() {
    local key=$1 value=$2
    sed -i "/^${key}=/d" "$release"
    printf '%s="%s"\n' "$key" "$value" >>"$release"
}

# ID stays "fedora" on purpose. The bootloader paths and the disk image
# builder both look it up, and changing it early breaks installs.
set_key NAME "$OS_NAME"
set_key PRETTY_NAME "$OS_NAME $OS_VERSION (Home)"
set_key VARIANT "Home"
set_key VARIANT_ID "${OS_ID}-home"
set_key IMAGE_ID "$OS_ID"
set_key IMAGE_VERSION "$OS_VERSION"

# Make the Hearth layout the default for every new user. Fedora ships its own
# defaults in a second directory that is read before /etc/xdg, so set both.
for dir in /usr/share/kde-settings/kde-profile/default/xdg /etc/xdg; do
    if [[ -d $dir ]]; then
        kwriteconfig6 --file "$dir/kdeglobals" \
            --group KDE --key LookAndFeelPackage org.hearth.desktop
    fi
done
