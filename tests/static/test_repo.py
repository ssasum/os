"""Checks that need no build. They catch mistakes in seconds, not an hour later."""
import configparser
import json
import os
import re
import subprocess
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "system"
THEME = SYSTEM / "usr/share/plasma/look-and-feel/org.hearth.desktop"
UNITS = SYSTEM / "usr/lib/systemd/system"
INSTALLER = SYSTEM / "usr/libexec/hearth-install-apps"


def test_theme_id_matches_its_folder():
    meta = json.loads((THEME / "metadata.json").read_text())
    assert meta["KPlugin"]["Id"] == THEME.name


def test_firewall_allows_only_expected_services():
    zone = ET.parse(SYSTEM / "usr/lib/firewalld/zones/hearth.xml").getroot()
    assert {s.get("name") for s in zone.findall("service")} == {"dhcpv6-client", "mdns"}
    assert not zone.findall("port")
    assert zone.get("target") is None  # the default target rejects everything else


def test_units_parse_and_programs_we_ship_exist():
    for unit in UNITS.iterdir():
        parser = configparser.ConfigParser(strict=False, interpolation=None)
        parser.optionxform = str
        parser.read_string(unit.read_text())
        assert "Unit" in parser, unit.name
        for command in re.findall(r"^ExecStart=-?(\S+)", unit.read_text(), re.M):
            assert command.startswith("/"), unit.name
            if "/hearth-" in command:
                assert (SYSTEM / command.lstrip("/")).exists(), command


def test_updates_never_reboot_the_pc():
    text = (UNITS / "hearth-update.service").read_text()
    assert "--apply" not in text and "reboot" not in text.lower()


def test_sandboxing_is_not_broken_by_hardening():
    text = (SYSTEM / "usr/lib/sysctl.d/60-hearth.conf").read_text()
    active = [line for line in text.splitlines() if not line.startswith("#")]
    assert not any("userns" in line or "user_namespaces" in line for line in active)


def test_installer_never_erases_disks_unasked():
    text = tomllib.loads((ROOT / "disk/iso.toml").read_text())
    kickstart = text["customizations"]["installer"]["kickstart"]["contents"]
    assert not re.search(r"clearpart|autopart|zerombr|ignoredisk", kickstart)


def test_no_private_key_would_be_committed():
    listed = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, text=True)
    for name in listed.splitlines():
        # Cosign, OpenSSH and OpenSSL keys all start with a line like this.
        assert not re.search(rb"^-----BEGIN .*PRIVATE KEY-----", (ROOT / name).read_bytes(), re.M), name


def run_installer(tmp_path, exit_code):
    """Run the real first-boot script against a fake flatpak that logs its arguments."""
    log = tmp_path / "log"
    fake = tmp_path / "flatpak"
    fake.write_text(f'#!/bin/sh\necho "$@" >> {log}\n[ "$1" = install ] && exit {exit_code}\nexit 0\n')
    fake.chmod(0o755)
    done = tmp_path / "done"
    result = subprocess.run(
        ["bash", str(INSTALLER), str(SYSTEM / "usr/share/hearth/apps.list"), str(done)],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"},
    )
    return result.returncode, done.exists(), log.read_text()


def test_app_installer_reads_list(tmp_path):
    code, done, log = run_installer(tmp_path, 0)
    assert (code, done) == (0, True)
    apps = log.splitlines()[-1].split("flathub ")[1].split()
    assert len(apps) == 5
    assert all(re.fullmatch(r"[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+){2,}", app) for app in apps)


def test_failed_app_install_is_retried(tmp_path):
    code, done, _ = run_installer(tmp_path, 1)
    assert code != 0 and not done
