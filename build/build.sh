#!/usr/bin/env bash
# Runs inside the image build. Each step is a separate script so a failure
# names the area that broke.
set -euo pipefail

# Files under system/ mirror the final root filesystem.
cp -R --no-preserve=ownership /ctx/system/. /

for step in /ctx/build/[0-9][0-9]-*.sh; do
    echo "==> $(basename "$step")"
    bash "$step"
done
