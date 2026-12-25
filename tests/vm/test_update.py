"""The phase 1 exit test: update cleanly, roll back cleanly, lose nothing.

Run it with `make test-update`, which publishes a "next version" locally first.
"""
import os

import pytest

IMAGE = os.environ.get("UPDATE_IMAGE")
MARKER = "/usr/share/hearth/next-version"


@pytest.mark.skipif(not IMAGE, reason="run through 'make test-update'")
def test_update_then_roll_back(vm):
    original = vm.booted_digest()
    assert vm.ssh(f"test -e {MARKER}").returncode != 0

    # Stand-ins for a person's document and a changed setting.
    vm.run("echo holiday-photos > /var/home/document.txt")
    vm.run("echo my-setting > /etc/hearth-test-setting")

    # The test registry on this computer uses plain HTTP; allow it in this VM only.
    registry = IMAGE.split("/")[0]
    vm.run("mkdir -p /etc/containers/registries.conf.d && printf "
           f"'[[registry]]\\nlocation=\"{registry}\"\\ninsecure=true\\n' "
           "> /etc/containers/registries.conf.d/hearth-test.conf")

    vm.run(f"bootc switch {IMAGE}", timeout=1800)
    assert vm.booted_digest() == original, "the update must wait for a restart"

    vm.reboot()
    assert vm.booted_digest() != original
    vm.run(f"test -e {MARKER}")
    assert vm.run("cat /var/home/document.txt") == "holiday-photos"
    assert vm.run("cat /etc/hearth-test-setting") == "my-setting"

    vm.run("bootc rollback")
    vm.reboot()
    assert vm.booted_digest() == original
    assert vm.ssh(f"test -e {MARKER}").returncode != 0
    assert vm.run("cat /var/home/document.txt") == "holiday-photos"
