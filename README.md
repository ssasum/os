# Hearth OS (working name) - Home edition, phase 1

A Linux desktop that feels familiar to Windows users, updates without breaking and
can always go back one version. Built on Fedora Kinoite and KDE Plasma.

**Status: prototype. Use it only in a virtual machine, not on a PC with data you need.**

## Get it running

### Option A: GitHub builds it (no Linux PC needed)

1. Create a **public** GitHub repository and push this folder to `main`.
2. In `os.env`, set `IMAGE_OWNER` to your GitHub user name in lower case.
3. Create the signing key: follow `keys/README.md`.
4. Push. The **Release** workflow builds, tests, signs and publishes the image.
5. On GitHub, open the new `hearth` package and make it public, so PCs can fetch updates.
6. Run the **Downloads** workflow to get a VM disk or installer.

The first run will stop with a clear message if step 2 or 3 is missing.

### Option B: on a Linux PC

Needs an Intel/AMD PC with virtualisation, about 60 GB free, and:

- Fedora: `sudo dnf install podman make ShellCheck python3-pytest qemu-system-x86 qemu-img edk2-ovmf swtpm`
- Ubuntu (`make disk` may be blocked by AppArmor on recent versions; use Fedora or Option A if so): `sudo apt install podman make shellcheck python3-pytest qemu-system-x86 qemu-utils ovmf swtpm`

```bash
git init            # once
make lint           # check the source files
make image          # build the OS
make test-image     # check its contents
make disk           # make a VM disk
make run            # try the desktop
make test-vm        # automated boot and security tests
make test-update    # automated update and rollback test
```

## What is in it

| Area | Choice | Where |
|---|---|---|
| Desktop | Centred taskbar, double-click to open, Windows key opens Start | `system/usr/share/plasma/` |
| Apps | Five default apps from Flathub on first boot | `system/usr/share/hearth/apps.list` |
| Updates | Downloaded daily, applied on restart, never a forced reboot | `system/usr/lib/systemd/system/` |
| Firewall | Blocks incoming traffic except DHCPv6 and printer discovery | `system/usr/lib/firewalld/` |
| Hardening | SELinux enforcing, remote login off, safer kernel settings | `build/30-security.sh` |
| Signed updates | PCs refuse any update not signed with your key | `build/30-security.sh` |

To change the OS, edit a file and push. To undo a bad update on a PC: `sudo bootc rollback`, then restart.

## Known gaps in phase 1

- **Disk encryption is a tick box in the installer**, not yet the default, and does not yet unlock with the TPM.
- **Updates have no graphical screen.** Discover may also check for system updates by itself; decide which one owns updates in phase 2.
- **A PC that fails to start does not roll back by itself.** Choose the previous version in the boot menu.
- **No SBOM, vulnerability scan or CIS scan.** These are phase 3.
- **Fedora logos and trademarks are still inside.** Remove them and review Fedora's trademark rules before giving this to the public.
- **NVIDIA graphics and some video formats** are not handled.

## Before you install on a real PC

The installer can erase a disk. Use a spare PC, back it up, and unplug other drives.
All tests in `docs/TEST-PLAN.md` marked "phase 1" must pass first.
