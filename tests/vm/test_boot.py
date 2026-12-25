"""Does a fresh machine start, look right and start secure?"""
import pytest


def test_desktop_appears(vm):
    # Either the first-run wizard or the login screen; both draw through kwin.
    vm.wait(lambda: vm.ssh("pgrep kwin_wayland").returncode == 0, 180, "the graphical screen")


def test_nothing_failed_during_startup(vm):
    vm.ssh("systemctl is-system-running --wait", timeout=240)
    assert vm.run("systemctl list-units --failed --plain --no-legend") == ""


def test_running_from_an_image(vm):
    assert vm.booted_digest().startswith("sha256:")


def test_selinux_enforcing(vm):
    assert vm.run("getenforce") == "Enforcing"


def test_secure_boot(vm):
    if not vm.secure_boot:
        pytest.skip("this computer has no Secure Boot firmware for VMs")
    assert "SecureBoot enabled" in vm.run("mokutil --sb-state")


def test_firewall_blocks_by_default(vm):
    assert vm.run("firewall-cmd --get-default-zone") == "hearth"
    # --permanent shows what we ship, without the temporary rule the tests add.
    services = vm.run("firewall-cmd --permanent --zone=hearth --list-services").split()
    assert sorted(services) == ["dhcpv6-client", "mdns"]


def test_remote_login_is_off(vm):
    assert vm.ssh("systemctl is-enabled sshd.service").stdout.strip() != "enabled"


def test_hardening_applied(vm):
    assert vm.run("sysctl -n kernel.dmesg_restrict") == "1"
    assert vm.run("sysctl -n net.ipv4.conf.all.accept_redirects") == "0"


def test_system_files_are_read_only(vm):
    assert vm.ssh("touch /usr/should-not-work").returncode != 0


def test_updates_are_scheduled(vm):
    assert vm.run("systemctl is-active hearth-update.timer") == "active"
