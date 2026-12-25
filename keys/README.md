# Signing key

Put `cosign.pub` here (safe to share). **Never** commit `cosign.key`; `.gitignore` blocks it.

```bash
COSIGN_PASSWORD="" cosign generate-key-pair
mv cosign.pub keys/
gh secret set SIGNING_SECRET < cosign.key
```

Then move `cosign.key` to an offline backup. If you lose it, installed PCs will
reject every future update. If it leaks, someone else can sign updates they will accept.

For a real release, replace this with a key held in a hardware token or cloud KMS.
