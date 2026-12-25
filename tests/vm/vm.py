"""Start a Hearth OS virtual machine, for people (`make run`) and for tests.

The disk under test is never modified: each VM runs on a throwaway copy.
Remote login is off in Hearth OS, so tests ask systemd to switch it on for this
VM only, through QEMU. Nothing test-related is baked into the OS image.
"""
import base64
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# (firmware, settings, supports Secure Boot) - first match wins.
FIRMWARE = [
    ("/usr/share/OVMF/OVMF_CODE_4M.ms.fd", "/usr/share/OVMF/OVMF_VARS_4M.ms.fd", True),
    ("/usr/share/edk2/ovmf/OVMF_CODE.secboot.fd", "/usr/share/edk2/ovmf/OVMF_VARS.secboot.fd", True),
    ("/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_VARS_4M.fd", False),
    ("/usr/share/edk2/ovmf/OVMF_CODE.fd", "/usr/share/edk2/ovmf/OVMF_VARS.fd", False),
]


def find_firmware():
    for code, settings, secure in FIRMWARE:
        if Path(code).exists() and Path(settings).exists():
            return code, settings, secure
    raise SystemExit("UEFI firmware not found: install 'ovmf' (Ubuntu) or 'edk2-ovmf' (Fedora)")


def credential(name, text):
    encoded = base64.b64encode(text.encode()).decode()
    return ["-smbios", f"type=11,value=io.systemd.credential.binary:{name}={encoded}"]


def test_access_unit(public_key):
    return f"""[Unit]
Description=Allow the test runner to log in
ConditionPathExists=!/etc/initrd-release
After=firewalld.service systemd-tmpfiles-setup.service

[Service]
Type=oneshot
ExecStart=/usr/bin/mkdir -p -m 0700 /root/.ssh
ExecStart=/usr/bin/sh -c 'echo "{public_key}" > /root/.ssh/authorized_keys'
ExecStart=/usr/bin/chmod 0600 /root/.ssh/authorized_keys
ExecStart=-/usr/sbin/restorecon -R /root/.ssh
ExecStart=/usr/bin/firewall-cmd --add-service=ssh
ExecStart=/usr/bin/systemctl start --no-block sshd.service
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class VM:
    def __init__(self, disk, window=False, test_access=True):
        self.dir = Path(tempfile.mkdtemp(prefix="hearth-vm-"))
        self.console = self.dir / "console.log"
        self.key = self.dir / "key"
        self.port = free_port()
        self.tpm = None
        code, settings, self.secure_boot = find_firmware()
        shutil.copy(settings, self.dir / "settings.fd")
        overlay = self.dir / "disk.qcow2"
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2",
                        "-b", str(Path(disk).resolve()), str(overlay)], check=True)

        self.command = [
            "qemu-system-x86_64", "-machine", "q35,accel=kvm,smm=on", "-cpu", "host",
            "-smp", "4", "-m", "4096",
            "-global", "driver=cfi.pflash01,property=secure,value=on",
            "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,unit=1,file={self.dir / 'settings.fd'}",
            "-drive", f"if=virtio,format=qcow2,file={overlay}",
            "-nic", f"user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:{self.port}-:22",
            "-device", "virtio-vga", "-device", "qemu-xhci", "-device", "usb-tablet",
            "-serial", f"file:{self.console}",
            "-display", "gtk" if window else "none",
        ]
        if shutil.which("swtpm"):
            self.command += ["-chardev", f"socket,id=tpm,path={self.dir / 'tpm.sock'}",
                             "-tpmdev", "emulator,id=tpm0,chardev=tpm", "-device", "tpm-crb,tpmdev=tpm0"]
        if test_access:
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)], check=True)
            public_key = self.key.with_suffix(".pub").read_text().strip()
            self.command += credential("systemd.extra-unit.hearth-test.service", test_access_unit(public_key))
            self.command += credential("systemd.unit-dropin.multi-user.target",
                                       "[Unit]\nWants=hearth-test.service\n")

    def __enter__(self):
        if shutil.which("swtpm"):
            self.tpm = subprocess.Popen(["swtpm", "socket", "--tpm2", "--tpmstate", f"dir={self.dir}",
                                         "--ctrl", f"type=unixio,path={self.dir / 'tpm.sock'}"])
            self.wait(lambda: (self.dir / "tpm.sock").exists(), 10, "virtual TPM")
        self.process = subprocess.Popen(self.command)
        return self

    def __exit__(self, *_):
        for process in (self.process, self.tpm):
            if process and process.poll() is None:
                process.terminate()
                process.wait(timeout=30)
        shutil.rmtree(self.dir, ignore_errors=True)

    def ssh(self, command, timeout=60):
        return subprocess.run(
            ["ssh", "-q", "-i", str(self.key), "-p", str(self.port),
             "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
             "-o", "ConnectTimeout=5", "-o", "BatchMode=yes", "root@127.0.0.1", command],
            capture_output=True, text=True, timeout=timeout)

    def run(self, command, timeout=60):
        """Run a command that must succeed, and return what it printed."""
        result = self.ssh(command, timeout)
        assert result.returncode == 0, f"{command}\n{result.stdout}{result.stderr}"
        return result.stdout.strip()

    def wait(self, condition, seconds, what):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            try:
                if condition():
                    return
            except subprocess.TimeoutExpired:
                pass
            time.sleep(2)
        tail = self.console.read_text(errors="replace")[-3000:] if self.console.exists() else ""
        raise AssertionError(f"Timed out waiting for {what}. End of console log:\n{tail}")

    def wait_for_login(self, seconds=300):
        self.wait(lambda: self.ssh("true").returncode == 0, seconds, "the VM to start")

    def reboot(self):
        before = self.run("cat /proc/sys/kernel/random/boot_id")
        self.ssh("systemctl reboot")

        def restarted():
            now = self.ssh("cat /proc/sys/kernel/random/boot_id")
            return now.returncode == 0 and now.stdout.strip() != before

        self.wait(restarted, 300, "the VM to restart")

    def booted_digest(self):
        status = json.loads(self.run("bootc status --json"))
        return status["status"]["booted"]["image"]["imageDigest"]


if __name__ == "__main__":
    with VM(sys.argv[1], window=True, test_access=False) as machine:
        machine.process.wait()
