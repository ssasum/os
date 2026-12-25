#!/usr/bin/env bash
# Keep this list short: apps belong in Flatpak (see system/usr/share/hearth/apps.list).
# Only add things that must be part of the OS itself.
set -euo pipefail

packages=(
    ntfs-3g       # Windows disks and USB sticks
    exfatprogs    # large USB sticks and camera cards
    fwupd         # firmware updates
    mokutil       # Secure Boot status, used by the tests
    tpm2-tools    # disk unlock using the PC's TPM
)

dnf5 install -y --setopt=install_weak_deps=False "${packages[@]}"
dnf5 clean all
