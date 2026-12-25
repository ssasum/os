#!/usr/bin/env bash
set -euo pipefail

# Nothing on a home PC should accept connections from the network by default.
firewall-offline-cmd --set-default-zone=hearth
systemctl enable firewalld.service
systemctl disable sshd.service sshd.socket 2>/dev/null || true

# Refuse to build an image with SELinux switched off.
grep -q '^SELINUX=enforcing' /etc/selinux/config

# Only accept OS updates signed with our key. Without keys/cosign.pub the image
# still builds, for local experiments, but updates are not verified.
if [[ -f /ctx/keys/cosign.pub ]]; then
    install -Dm0644 /ctx/keys/cosign.pub "/etc/pki/containers/${OS_ID}.pub"

    python3 - "$IMAGE_REF" "/etc/pki/containers/${OS_ID}.pub" <<'EOF'
import json, sys

ref, key = sys.argv[1:]
path = "/etc/containers/policy.json"
try:
    with open(path) as f:
        policy = json.load(f)
except FileNotFoundError:
    policy = {"default": [{"type": "insecureAcceptAnything"}]}
policy.setdefault("transports", {}).setdefault("docker", {})[ref] = [
    {
        "type": "sigstoreSigned",
        "keyPath": key,
        "signedIdentity": {"type": "matchRepository"},
    }
]
with open(path, "w") as f:
    json.dump(policy, f, indent=4)
EOF

    printf 'docker:\n  %s:\n    use-sigstore-attachments: true\n' "$IMAGE_REF" \
        | install -Dm0644 /dev/stdin "/etc/containers/registries.d/${OS_ID}.yaml"
else
    echo "WARNING: keys/cosign.pub is missing, so this image will not verify updates" >&2
fi
